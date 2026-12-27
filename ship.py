from pathlib import Path
import shutil, zipfile, hashlib

root = Path(__file__).resolve().parent
app = root / "dist/Mika"
out = root / "release" / "v1.3.1"
out.mkdir(exist_ok=True)
site = root / ".pack/Lib/site-packages"
notices = app / "notices"
notices.mkdir(exist_ok=True)
import sys

for filename in ["LICENSE_PYTHON.txt", "LICENSE.txt"]:
    license_path = Path(sys.base_prefix) / filename
    if license_path.exists():
        shutil.copyfile(license_path, notices / "Python.txt")
        break
for glob, name in [
    ("PyQt5_Qt5-*.dist-info/LICENSE", "Qt"),
    ("pyqt5_sip-*.dist-info/licenses/LICENSE", "SIP"),
    ("pyqt5-*.dist-info/METADATA", "PyQt5"),
    ("pyinstaller-*.dist-info/licenses/COPYING.txt", "PyInstaller"),
]:
    shutil.copyfile(next(site.glob(glob)), notices / (name + ".txt"))
shutil.copyfile(root / "Portable.md", app / "README.md")
src = app / "source"
src.mkdir(exist_ok=True)
for name in [
    "pet.py",
    "controls.py",
    "wardrobe.py",
    "freeze_frames.py",
    "package.ps1",
    "ship.py",
    "Portable.md",
    "README.md",
    "Mika.ico",
]:
    shutil.copyfile(root / name, src / name)
for pattern in [
    "clips/*.webm",
    "tools/*.py",
    "media/v1.3/*.png",
    "media/archive/*.png",
    "source/*.png",
    "skins/kitty.png",
    "skins/snow.png",
]:
    for path in root.glob(pattern):
        dst = src / path.relative_to(root)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dst)
for folder, title in [(app, "Mika-Windows-x64"), (src, "Mika-Source")]:
    file = out / (title + ".zip")
    with zipfile.ZipFile(file, "w", zipfile.ZIP_DEFLATED, compresslevel=3) as z:
        for path in sorted(folder.rglob("*")):
            if folder == app and src in path.parents:
                continue
            if path.is_file() and path.suffix not in [".ini", ".log", ".lock", ".pyc"]:
                z.write(path, Path("Mika") / path.relative_to(folder))
    print(file.name, file.stat().st_size)
    with (out / "SHA256SUMS.txt").open("a" if folder == src else "w") as f, file.open(
        "rb"
    ) as stream:
        f.write(
            hashlib.file_digest(stream, "sha256").hexdigest() + "  " + file.name + "\n"
        )
