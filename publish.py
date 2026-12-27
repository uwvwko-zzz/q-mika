"""把 release/vX.Y.Z 里的发布文件上传到 GitHub Releases 并正式发布。

用法:
    python publish.py                     # 用 ship.py 里的版本号发布
    python publish.py --build             # 先跑 package.ps1 和 ship.py 再发布
    python publish.py --commit "说明"      # 自动提交当前改动
    python publish.py --notes "更新内容"    # 新建 Release 时写入说明
    python publish.py --title "标题"       # 新建 Release 时的标题
    python publish.py --draft             # 只上传资产，保持草稿状态

需要已安装 git 并能访问 GitHub（token 从 GITHUB_TOKEN / GH_TOKEN 环境变量或
git 凭据管理器读取）。发布文件由 package.ps1 和 ship.py 生成。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
API = "https://api.github.com"
ASSETS = ["Mika-Windows-x64.zip", "Mika-Source.zip", "SHA256SUMS.txt"]
JSON_HEADERS = {"Content-Type": "application/json"}


def say(message: str) -> None:
    print(message, flush=True)


def run(cmd: list[str]) -> None:
    say("> " + " ".join(map(str, cmd)))
    subprocess.run(cmd, cwd=ROOT, check=True)


def git(*args: str, capture: bool = False) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=True,
        text=True,
        capture_output=capture,
    )
    return proc.stdout if capture else ""


def detect_version() -> str:
    text = (ROOT / "ship.py").read_text(encoding="utf-8")
    match = re.search(r'release"\s*/\s*"v([^"]+)"', text)
    if not match:
        raise SystemExit("无法从 ship.py 读取版本号，请用 --version 指定")
    return match.group(1)


def github_token() -> str:
    for key in ("GITHUB_TOKEN", "GH_TOKEN"):
        value = os.environ.get(key)
        if value:
            return value
    proc = subprocess.run(
        ["git", "credential", "fill"],
        input="protocol=https\nhost=github.com\n\n",
        capture_output=True,
        text=True,
        timeout=60,
    )
    for line in proc.stdout.splitlines():
        if line.startswith("password="):
            return line[len("password=") :]
    raise SystemExit("未找到 GitHub 凭据，请登录 git 或设置 GITHUB_TOKEN")


def repo_slug() -> str:
    url = git("remote", "get-url", "origin", capture=True).strip()
    match = re.search(r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?$", url)
    if not match:
        raise SystemExit(f"无法从 origin 解析 GitHub 仓库: {url}")
    return f"{match.group(1)}/{match.group(2)}"


def request(
    method: str,
    url: str,
    token: str,
    data: bytes | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = 120,
):
    merged = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "mika-publish",
    }
    if headers:
        merged.update(headers)
    req = urllib.request.Request(url, data=data, headers=merged, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
            return json.loads(body) if body else None
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", "replace")
        raise SystemExit(f"GitHub API {method} {url} 失败: {err.code}\n{detail}")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build(version: str) -> None:
    python = ROOT / ".pack" / "Scripts" / "python.exe"
    if not python.exists():
        python = Path(sys.executable)
    run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ROOT / "package.ps1"),
        ]
    )
    run([str(python), str(ROOT / "ship.py")])


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="发布 Mika 到 GitHub Releases")
    parser.add_argument("--version", help="版本号，例如 1.3.2（默认读取 ship.py）")
    parser.add_argument("--build", action="store_true", help="先运行 package.ps1 和 ship.py")
    parser.add_argument("--commit", metavar="MSG", help="提交当前所有改动")
    parser.add_argument("--title", help="Release 标题（默认 Mika v版本号）")
    parser.add_argument("--notes", help="Release 更新说明")
    parser.add_argument("--notes-file", help="从文件读取更新说明")
    parser.add_argument("--draft", action="store_true", help="只上传资产，保持草稿")
    args = parser.parse_args()

    version = args.version or detect_version()
    tag = f"v{version}"
    out = ROOT / "release" / tag

    controls = (ROOT / "controls.py").read_text(encoding="utf-8")
    if f"v{version}" not in controls:
        say(f"提示: controls.py 里没有出现 v{version}，请确认界面版本号已更新。")

    if args.build:
        build(version)

    missing = [name for name in ASSETS if not (out / name).is_file()]
    if missing:
        raise SystemExit(
            f"缺少发布文件 {', '.join(missing)}（目录 {out}）。"
            "请先运行 package.ps1 和 ship.py，或加 --build。"
        )

    if args.commit:
        git("add", "-A")
        git("commit", "-m", args.commit)
    dirty = git("status", "--porcelain", capture=True).strip()
    if dirty:
        raise SystemExit("工作区还有未提交的改动，先提交或用 --commit 提交后再发布。")

    slug = repo_slug()
    token = github_token()

    git("push", "origin", "HEAD")
    head = git("rev-parse", "HEAD", capture=True).strip()
    if git("tag", "-l", tag, capture=True).strip():
        tagged = git("rev-list", "-n", "1", tag, capture=True).strip()
        if tagged != head:
            raise SystemExit(f"标签 {tag} 已指向 {tagged[:7]}，当前 HEAD 是 {head[:7]}")
    else:
        git("tag", "-a", tag, "-m", f"Mika {tag}")
    git("push", "origin", f"refs/tags/{tag}")

    notes = args.notes
    if args.notes_file:
        notes = Path(args.notes_file).read_text(encoding="utf-8")
    title = args.title or f"Mika {tag}"

    releases = request("GET", f"{API}/repos/{slug}/releases?per_page=100", token)
    release = next((r for r in releases if r["tag_name"] == tag), None)
    if release is None:
        if not notes:
            raise SystemExit("新建 Release 需要 --notes 或 --notes-file 提供更新说明。")
        release = request(
            "POST",
            f"{API}/repos/{slug}/releases",
            token,
            data=json.dumps(
                {
                    "tag_name": tag,
                    "target_commitish": head,
                    "name": title,
                    "body": notes,
                    "draft": True,
                    "prerelease": False,
                }
            ).encode(),
            headers=JSON_HEADERS,
        )
        say(f"已创建草稿 Release: {release['html_url']}")
    elif release.get("draft") and (args.title or notes):
        payload: dict[str, str] = {}
        if args.title:
            payload["name"] = title
        if notes:
            payload["body"] = notes
        release = request(
            "PATCH",
            f"{API}/repos/{slug}/releases/{release['id']}",
            token,
            data=json.dumps(payload).encode(),
            headers=JSON_HEADERS,
        )

    existing = {asset["name"]: asset for asset in release.get("assets", [])}
    for name in ASSETS:
        path = out / name
        digest = sha256(path)
        asset = existing.get(name)
        remote_digest = (asset or {}).get("digest")
        if asset and (
            remote_digest == f"sha256:{digest}"
            or (not remote_digest and asset.get("size") == path.stat().st_size)
        ):
            say(f"已存在，跳过: {name}")
            continue
        if asset:
            request(
                "DELETE",
                f"{API}/repos/{slug}/releases/assets/{asset['id']}",
                token,
            )
        say(f"上传 {name} ({path.stat().st_size / 1048576:.1f} MiB) ...")
        url = (
            f"https://uploads.github.com/repos/{slug}/releases/{release['id']}"
            f"/assets?name={urllib.parse.quote(name)}"
        )
        request(
            "POST",
            url,
            token,
            data=path.read_bytes(),
            headers={"Content-Type": "application/octet-stream"},
            timeout=1800,
        )

    if release.get("draft") and not args.draft:
        release = request(
            "PATCH",
            f"{API}/repos/{slug}/releases/{release['id']}",
            token,
            data=json.dumps({"draft": False}).encode(),
            headers=JSON_HEADERS,
        )
        say(f"已发布: {release['html_url']}")
    else:
        say(f"Release 地址: {release['html_url']}")


if __name__ == "__main__":
    main()
