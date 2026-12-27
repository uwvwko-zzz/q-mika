"""Mika - offline, transparent WebM desktop companion."""

from pathlib import Path
import hashlib
import random
import subprocess
import sys
import time
import math
import traceback

import json
import zipfile

ROOT = (
    Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
)


def report(kind, value, tb):
    (ROOT / "error.log").write_text(
        "".join(traceback.format_exception(kind, value, tb)), encoding="utf8"
    )
    if sys.platform == "win32" and "--check" not in sys.argv:
        import ctypes

        ctypes.windll.user32.MessageBoxW(
            None, str(value) + "\n详细信息见 small/error.log", "Mika", 16
        )
    else:
        sys.__excepthook__(kind, value, tb)
    sys.exit(1)


sys.excepthook = report
from PyQt5 import QtCore as C, QtGui as G, QtWidgets as W
from controls import Preferences, fullscreen
import wardrobe

EVENT_BANK = ROOT / "Mika-v12.dat"
if not EVENT_BANK.exists():
    EVENT_BANK = ROOT / "Mika.dat"

Q = C.Qt
LABELS = {
    "idle": "待机眨眼",
    "wave": "挥手问好",
    "jump": "开心连跳",
    "star": "抱抱星星",
    "sleep": "打哈欠",
}
GROUPS = {"基础": list(LABELS)}
for title, keys, titles in [
    (
        "移动",
        "walkL walkR runL runR flyL flyR sit",
        "左走 右走 左跑 右跑 左飞 右飞 坐在任务栏",
    ),
    (
        "表情",
        "left right stretch hair stare pat shy angry",
        "向左歪头 向右歪头 伸懒腰 整理头发 发呆 摸头 害羞 生气",
    ),
    (
        "工作与生活",
        "type read think win tea cake game moon",
        "敲键盘 看书 思考 完成任务 喝奶茶 吃蛋糕 玩掌机 召唤月亮",
    ),
    ("物理动作", "grab fall land", "被拎起 自由落体 着陆"),
]:
    GROUPS[title] = keys.split()
    LABELS.update(zip(GROUPS[title], titles.split(), strict=True))
for title, keys, titles in [
    (
        "互动",
        "climb perch peek chase petting dizzy bubbles",
        "爬窗口 窗边踢腿 边缘探头 追鼠标 连续摸头 眼冒金星 吹泡泡",
    ),
    (
        "星月魔法",
        "swing meteor portal blink spark wish orbit oops catch",
        "月亮秋千 流星雨 魔法阵 星光瞬移 星尘 许愿 月亮环绕 魔法失败 捕星",
    ),
    (
        "组合演出",
        "nap morning night bashful grumpy snack study coding victory rest gaming hello surprise dance",
        "坐着打盹 早安 晚安 害羞问候 气鼓鼓 下午茶 灵感 编程成功 欢呼 工间休息 游戏过关 热情招呼 惊喜 星光舞",
    ),
]:
    GROUPS[title] = keys.split()
    LABELS.update(zip(GROUPS[title], titles.split(), strict=True))
SIDE = 256
FPS = 24

from functools import lru_cache


@lru_cache(1)
def archive():
    return zipfile.ZipFile(EVENT_BANK)


@lru_cache(48)
def picture(key):
    img = G.QImage.fromData(archive().read(key))
    if img.isNull():
        raise IOError(key)
    return img.convertToFormat(G.QImage.Format_ARGB32_Premultiplied)


class Sequence:
    def __init__(self, key):
        self.ids = json.loads(archive().read(key + ".json"))

    def __len__(self):
        return len(self.ids)

    def __getitem__(self, i):
        return picture(self.ids[i])


def decode(key, raw=False):
    if not raw and EVENT_BANK.exists():
        return Sequence(key)
    from imageio_ffmpeg import get_ffmpeg_exe

    path = ROOT / "clips" / (key + ".webm")
    cmd = [
        get_ffmpeg_exe(),
        "-v",
        "error",
        "-nostdin",
        "-c:v",
        "libvpx-vp9",
        "-i",
        str(path),
        "-vf",
        f"scale={SIDE}:{SIDE}:flags=area",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgra",
        "-",
    ]
    with subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ) as p:
        frames = []
        unique = {}
        while buf := p.stdout.read(SIDE * SIDE * 4):
            if len(buf) != SIDE * SIDE * 4:
                raise IOError("帧不完整 " + str(path))
            h = hashlib.blake2s(buf, digest_size=12).digest()
            if h not in unique:
                img = G.QImage(buf, SIDE, SIDE, SIDE * 4, G.QImage.Format_ARGB32)
                if img.pixelColor(0, 0).alpha() > 10:
                    raise IOError("未解码透明通道 " + str(path))
                unique[h] = img.convertToFormat(G.QImage.Format_ARGB32_Premultiplied)
            frames.append(unique[h])
        if p.wait() or not frames:
            raise IOError("无法读取 " + str(path))
    return frames


class Loader(C.QThread):
    loaded = C.pyqtSignal(str, object)
    failed = C.pyqtSignal(str)

    def run(self):
        try:
            for key in dict.fromkeys(
                [
                    "wave",
                    "idle",
                    "star",
                    "jump",
                    "sleep",
                    "grab",
                    "fall",
                    "land",
                    *LABELS,
                ]
            ):
                if self.isInterruptionRequested():
                    return
                self.loaded.emit(key, decode(key))
        except Exception as exc:
            self.failed.emit(str(exc))


def ledge(area, size, hwnd=None):
    if sys.platform != "win32":
        return None
    import ctypes as ct
    from ctypes import wintypes as w

    api = ct.windll.user32
    found = []

    @ct.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def inspect(h, _):
        r = w.RECT()
        h = w.HWND(h)
        if (
            api.IsWindowVisible(h)
            and not api.IsIconic(h)
            and not api.GetWindowLongW(h, -20) & 128
            and api.GetWindowRect(h, ct.byref(r))
            and r.right - r.left > size
            and r.bottom - r.top > 100
            and area.top() + size * 0.68 <= r.top < area.bottom() - size * 0.17
            and area.left() < r.left + size * 0.48 < area.right() - size * 0.45
        ):
            found.append((h.value, r.left, r.top))
            return False
        return True

    if hwnd:
        inspect(hwnd, 0)
    else:
        api.EnumWindows(inspect, 0)
    return found[0] if found else None


class Pet(W.QWidget):
    def __init__(self):
        super().__init__(
            None,
            Q.Tool
            | Q.FramelessWindowHint
            | Q.WindowStaysOnTopHint
            | Q.WindowDoesNotAcceptFocus,
        )
        self.setWindowTitle("Mika")
        self.setAttribute(Q.WA_TranslucentBackground)
        self.setAttribute(Q.WA_ShowWithoutActivating)
        self.setCursor(Q.OpenHandCursor)
        self.setContextMenuPolicy(Q.CustomContextMenu)
        self.customContextMenuRequested.connect(self.menu)
        self.data = {}
        self.current = None
        self.press = None
        self.dragging = False
        self.pending = None
        self.clicks = 0
        self.cfg = C.QSettings(str(ROOT / "settings.ini"), C.QSettings.IniFormat)
        self.skin_root = ROOT
        self.skin = self.cfg.value("skin", "classic", type=str)
        try:
            self.atlas = wardrobe.load(ROOT, self.skin)
        except ValueError:
            self.skin, self.atlas = "classic", None
        self.bounce = self.cfg.value("bounce", True, type=bool)
        self.angular_speed = 0
        self.chase_side = 1
        self.auto = self.cfg.value("random", True, type=bool)
        self.roam = self.cfg.value("roam", True, type=bool)
        self.full = self.cfg.value("full", True, type=bool)
        self.eco = self.cfg.value("eco", False, type=bool)
        self.interval = min(120, max(8, self.cfg.value("interval", 21, type=int)))
        self.preferences = None
        self.hidden_by_user = False
        self.paused_at = None
        self.tray = None
        self.last = time.monotonic()
        self.gaze = self.last
        self.velocity = 0
        self.angle = 0
        self.lasttap = self.motion = 0
        self.streak = 0
        self.throw = (0, 0)
        self.host = None
        self.head = False
        self.menu_open = False
        size = max(160, min(500, self.cfg.value("size", 300, type=int)))
        self.setFixedSize(size, size)
        self.home()
        pt = self.cfg.value("position")
        if isinstance(pt, C.QPoint) and W.QApplication.screenAt(
            pt + self.rect().center()
        ):
            self.move(pt)
        self.timer = C.QTimer(self)
        self.timer.setTimerType(Q.PreciseTimer)
        self.timer.timeout.connect(self.tick)
        self.timer.start(100)
        self.loader = Loader(self)
        self.loader.loaded.connect(self.accept_clip)
        self.loader.failed.connect(self.failure)
        self.loader.start()

    def install_tray(self):
        if W.QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = W.QSystemTrayIcon(W.QApplication.windowIcon(), self)
            self.tray.setToolTip("Mika · 星月桌宠")
            self.tray_menu = W.QMenu()
            self.toggle_action = self.tray_menu.addAction(
                "隐藏桌宠", self.toggle_visibility
            )
            self.tray_menu.addAction("桌宠设置", self.open_settings)
            self.tray_menu.addAction("回到右下角", self.restore)
            self.tray_menu.addSeparator()
            self.tray_menu.addAction("退出 Mika", self.close)
            self.tray.setContextMenu(self.tray_menu)
            self.tray.activated.connect(self.tray_clicked)
            self.tray.show()
        self.monitor = C.QTimer(self)
        self.monitor.timeout.connect(self.refresh_visibility)
        self.monitor.start(1200)

    def tray_clicked(self, reason):
        if reason == W.QSystemTrayIcon.DoubleClick:
            self.open_settings()

    def toggle_visibility(self):
        self.hidden_by_user = not self.hidden_by_user
        self.refresh_visibility()

    def restore(self):
        self.hidden_by_user = False
        self.home()
        self.refresh_visibility()
        self.save()

    def refresh_visibility(self):
        if self.menu_open or self.press is not None or not self.current:
            return
        if self.tray:
            self.toggle_action.setText(
                "显示桌宠" if self.hidden_by_user else "隐藏桌宠"
            )
        pause = self.hidden_by_user or (self.full and fullscreen())
        if pause:
            if self.paused_at is None:
                self.paused_at = time.monotonic()
            self.timer.stop()
            self.hide()
        elif self.paused_at is not None:
            now = time.monotonic()
            elapsed = now - self.paused_at
            self.start += elapsed
            self.due += elapsed
            self.until += elapsed
            self.last = now
            self.paused_at = None
            self.show()
            self.timer.start()

    def open_settings(self):
        if self.preferences is None:
            self.preferences = Preferences(self)
        panel = self.preferences
        if not panel.isVisible():
            panel.load()
        panel.showNormal()
        panel.raise_()
        panel.activateWindow()

    def reschedule(self):
        self.due = time.monotonic() + self.interval * random.uniform(2 / 3, 4 / 3)

    def failure(self, s):
        W.QMessageBox.critical(self, "Mika", s)
        self.close()
        W.QApplication.quit()

    def home(self):
        screen = W.QApplication.primaryScreen().availableGeometry()
        self.move(
            screen.right() - self.width(), screen.bottom() - int(self.height() * 0.85)
        )
        if self.current:
            self.play("idle")

    def accept_clip(self, key, frames):
        self.data[key] = frames
        if self.current is None or key == self.pending:
            self.play(key)
            if self.paused_at is None:
                self.show()

    def play(self, key):
        if key not in self.data:
            self.pending = key
            return
        self.pending = None
        self.current = key
        self.timer.setInterval(
            (36 if self.eco else 20)
            if key.startswith(("walk", "run", "fly"))
            or key in ("grab", "fall", "climb", "peek", "chase")
            else (66 if self.eco else 1000 // FPS)
        )
        self.vx = 0
        self.rebounds = 0
        self.angular_speed = 0
        self.toss = False
        self.shifted = False
        if key in ("climb", "perch"):
            self.host = ledge(self.area(), self.width())
            if key == "climb":
                self.move(
                    (self.host[1] if self.host else self.area().left())
                    - round(0.32 * self.width()),
                    self.floor(),
                )
        if key == "peek":
            self.from_left = self.geometry().center().x() < self.area().center().x()
        self.start = time.monotonic()
        if self.paused_at is not None:
            self.paused_at = self.start
        self.px, self.py = self.x(), self.y()
        self.velocity = 0
        self.angle = 0
        self.until = self.start + (random.uniform(4, 7) if key != "sit" else 12)
        if key == "fall" and self.y() >= self.floor() - 3:
            self.py = max(self.area().top(), self.y() - self.height())
        self.frame = 0
        if key not in ("left", "right"):
            self.reschedule()
        self.update()

    def wear(self, key):
        try:
            atlas = wardrobe.load(ROOT, key)
        except ValueError as exc:
            W.QMessageBox.warning(self, "无法换装", str(exc))
            return False
        self.skin, self.atlas = key, atlas
        self.update()
        return True

    def area(self):
        screen = (
            W.QApplication.screenAt(self.geometry().center())
            or W.QApplication.primaryScreen()
        )
        return screen.availableGeometry()

    def floor(self):
        return self.area().bottom() - round(self.height() * 0.85)

    def fall(self):
        self.play("fall")
        self.py = self.y()

    # Motion helpers return True when playback changed or the frame should stay fixed.
    def follow_ledge(self, k, now, dt) -> bool:
        a = self.area()
        s = self.width()
        if self.host:
            self.host = ledge(a, s, self.host[0])
            if not self.host:
                self.fall()
                return True
        _, x, y = self.host or (0, a.left(), a.top() + int(s * 0.8))
        target = y - round(s * 0.71)
        if k == "climb":
            self.py = max(target, self.py - dt * s * 0.77)
            self.move(x - round(0.32 * s), round(self.py))
            if self.py <= target:
                host = self.host
                self.play("perch")
                self.host = host
                return True
        else:
            self.move(x, target)
            if now > self.until:
                self.fall()
                return True
        return False

    def step_fall(self, dt) -> bool:
        self.velocity += dt * 1900
        self.py += dt * self.velocity
        rect = self.area()
        floor = rect.bottom() - round(self.height() * 0.85)
        pad = int(self.width() * 0.18)
        self.px += dt * self.vx
        self.vx *= math.exp(-0.42 * dt)
        left, right = rect.left() - pad, rect.right() - self.width() + pad
        if not left <= self.px <= right:
            self.vx *= -0.58
            self.px = max(left, min(right, self.px))
        if self.py < rect.top():
            self.py = rect.top()
            self.velocity = abs(self.velocity) * 0.35
        self.move(round(self.px), min(round(self.py), floor))
        self.angle += (max(-17, min(17, self.vx * 0.018)) - self.angle) * min(
            1, dt * 10
        )
        self.frame = int((time.monotonic() - self.start) * FPS) % len(self.data["fall"])
        self.update()
        if self.py >= floor:
            if self.bounce and self.velocity > 430 and self.rebounds < 2:
                self.rebounds += 1
                self.py = floor
                self.velocity = -min(480, self.velocity * (0.39 if self.toss else 0.27))
                self.vx *= 0.67
                return True
            self.play("dizzy" if self.toss else "land")
            self.save()
        return True

    def step_roam(self, k, moving, now, dt) -> bool:
        floor = self.floor()
        flying = k.startswith("fly")
        if now > self.until:
            if flying:
                self.fall()
            else:
                self.play("idle")
            self.save()
            return True
        if not flying and self.y() < floor - 2:
            self.velocity += dt * 1900
            self.move(self.x(), min(floor, round(self.y() + self.velocity * dt)))
            return True
        if moving:
            rect = self.area()
            speed = 1.15 if k.startswith("run") else 0.69 if flying else 0.38
            self.px += dt * speed * self.width() * (1 if k.endswith("R") else -1)
            pad = round(0.16 * self.width())
            lo, hi = rect.left() - pad, rect.right() - self.width() + pad
            if self.px < lo or self.px > hi:
                self.current = k[:-1] + ("R" if self.px < lo else "L")
                self.px = max(lo, min(hi, self.px))
            if flying:
                target = max(
                    rect.top(),
                    floor
                    - self.height() * (0.82 + 0.23 * math.sin(3 * (now - self.start))),
                )
                self.py += (target - self.py) * min(1, dt * 4)
            else:
                self.py = floor
            self.move(round(self.px), round(self.py))
        else:
            self.move(self.x(), floor)
        return False

    def step_idle(self, now) -> bool:
        if (
            now >= self.due
            and len(self.data) == len(LABELS)
            and (self.auto or self.roam)
        ):
            if self.roam and (not self.auto or random.random() < 0.5):
                self.play(
                    random.choice(GROUPS["移动"] + ["climb", "peek", "blink", "chase"])
                )
            else:
                pool = (
                    GROUPS["工作与生活"]
                    + GROUPS["表情"]
                    + GROUPS["组合演出"]
                    + [
                        "wave",
                        "star",
                        "jump",
                        "bubbles",
                        "swing",
                        "meteor",
                        "portal",
                        "orbit",
                    ]
                )
                hour = time.localtime().tm_hour
                pool += (
                    ["sleep"] * 14
                    if hour >= 22 or hour < 7
                    else (
                        ["tea", "cake"] * 5
                        if hour in (8, 12, 18)
                        else ["type", "read", "think"] * 3
                    )
                )
                self.play(random.choice(pool))
            return True
        delta = G.QCursor.pos() - self.geometry().center()
        if (
            now > self.gaze
            and 25 < abs(delta.x()) < self.width() * 0.8
            and abs(delta.y()) < self.height() * 0.55
            and "right" in self.data
        ):
            self.gaze = now + 7
            self.play("left" if delta.x() < 0 else "right")
            return True
        return False

    def tick(self):
        now = time.monotonic()
        dt = min(0.05, now - self.last)
        self.last = now
        if not self.current or self.menu_open:
            return
        k = self.current
        moving = k.startswith(("walk", "run", "fly"))
        loop = moving or k in ("sit", "fall", "climb", "perch", "chase", "peek")
        if self.dragging and self.press is not None:
            if k != "grab":
                self.play("grab")
                return
            if self.angle or self.angular_speed:
                self.angular_speed += (-135 * self.angle - 12 * self.angular_speed) * dt
                self.angle = max(-19, min(19, self.angle + self.angular_speed * dt))
                if abs(self.angle) < 0.1 and abs(self.angular_speed) < 0.5:
                    self.angle = 0
                    self.angular_speed = 0
                self.update()
            loop = True
        elif self.press is not None:
            return
        elif k in ("climb", "perch"):
            if self.follow_ledge(k, now, dt):
                return
        elif k == "peek":
            a = self.area()
            s = self.width()
            p = min(1, (now - self.start) * 2, max(0, self.until - now) * 2)
            offset = round(s * (0.18 + 0.27 * p))
            self.move(
                a.left() - offset if self.from_left else a.right() - s + offset,
                self.floor(),
            )
            if now > self.until:
                self.play("idle")
                return
        elif k == "chase":
            d = G.QCursor.pos() - self.geometry().center()
            if abs(d.x()) > 10:
                self.chase_side = 1 if d.x() > 0 else -1
            if now > self.until or d.manhattanLength() < self.width() * 0.26:
                self.play("catch")
                return
            a = self.area()
            speed = min(1, dt * 450 / max(1, d.manhattanLength()))
            self.move(
                max(
                    a.left(),
                    min(a.right() - self.width(), self.x() + round(d.x() * speed)),
                ),
                max(a.top(), min(self.floor(), self.y() + round(d.y() * speed))),
            )
        elif k == "fall":
            if self.step_fall(dt):
                return
        elif moving or k == "sit":
            if self.step_roam(k, moving, now, dt):
                return
        elif k == "idle":
            if self.step_idle(now):
                return
        i = int((now - self.start) * FPS)
        if k == "blink" and i >= 26 and not self.shifted:
            self.shifted = True
            a = self.area()
            self.move(
                random.randint(a.left(), max(a.left(), a.right() - self.width())),
                self.floor(),
            )
        frames = self.data[self.current]
        if loop:
            i %= len(frames)
        if i >= len(frames):
            if "idle" in self.data:
                due = self.due
                if k == "catch" and self.y() < self.floor() - 2:
                    self.fall()
                    return
                self.play("idle")
                self.due = due
            return
        if k == "idle" and isinstance(frames, Sequence) and self.atlas is None:
            # Poll for cursor movement at least every 100 ms, but wake for each blink.
            end = i + 1
            while (
                end < len(frames) and end < i + 4 and frames.ids[end] == frames.ids[i]
            ):
                end += 1
            delay = max(1, min(100, math.ceil(1000 * (end / FPS - (now - self.start)))))
            if self.eco:
                delay = max(80, delay)
            if delay != self.timer.interval():
                self.timer.setInterval(delay)
        if i != self.frame:
            redraw = (
                frames.ids[i] != frames.ids[self.frame]
                if isinstance(frames, Sequence)
                else frames[i] is not frames[self.frame]
            )
            self.frame = i
            if (
                redraw
                or self.atlas is not None
                or k in ("land", "dizzy", "petting", "pat")
            ):
                self.update()

    def paintEvent(self, event):
        if not self.current:
            return
        painter = G.QPainter(self)
        painter.setRenderHint(G.QPainter.SmoothPixmapTransform)
        painter.setCompositionMode(G.QPainter.CompositionMode_Source)
        if self.angle:
            anchor = self.rect().center()
            painter.translate(anchor)
            painter.rotate(self.angle)
            painter.translate(-anchor)
        painter.setRenderHint(G.QPainter.Antialiasing)
        painter.scale(self.width() / 256, self.height() / 256)
        painter.setCompositionMode(G.QPainter.CompositionMode_SourceOver)
        if self.atlas is not None:
            wardrobe.draw(
                painter,
                self.atlas,
                self.current,
                self.frame,
                len(self.data[self.current]),
                self.chase_side,
            )
        else:
            painter.drawImage(
                C.QRect(0, 0, 256, 256), self.data[self.current][self.frame]
            )
        if self.current in ("land", "dizzy") and self.frame < 10:
            u = self.frame / 10
            for sign in (-1, 1):
                for j in range(3):
                    wardrobe.star(
                        painter,
                        128 + sign * (25 + (45 + j * 16) * u),
                        215 - (32 + j * 11) * 4 * u * (1 - u),
                        6 * (1 - u),
                        u * 3 + j,
                    )
        if self.current in ("petting", "pat"):
            painter.setPen(Q.NoPen)
            heart = G.QPainterPath(C.QPointF(0, 6))
            heart.cubicTo(-16, -4, -6, -12, 0, -5)
            heart.cubicTo(6, -12, 16, -4, 0, 6)
            for i in range(3):
                u = self.frame / len(self.data[self.current]) * 1.5 - i * 0.24
                if not 0 < u < 1:
                    continue
                painter.save()
                painter.setOpacity(math.sin(math.pi * u))
                painter.translate(56 + i * 69 + math.sin(u * 5) * 10, 88 - 72 * u)
                painter.fillPath(heart, G.QColor("#ff77a2"))
                painter.restore()
        painter.end()

    def mousePressEvent(self, e):
        if e.button() == Q.LeftButton:
            self.press = e.globalPos()
            self.motion = time.monotonic()
            self.throw = (0, 0)
            self.offset = self.press - self.pos()
            self.dragging = False
            self.setCursor(Q.ClosedHandCursor)

    def mouseMoveEvent(self, e):
        if self.press is None:
            return
        if (e.globalPos() - self.press).manhattanLength() > 4:
            self.dragging = True
        if self.dragging:
            if self.current != "grab":
                self.play("grab")
            dest = e.globalPos() - self.offset
            now = time.monotonic()
            dt = max(0.016, now - self.motion)
            self.motion = now
            self.throw = tuple(
                max(-1300, min(1300, v / dt))
                for v in (dest.x() - self.x(), dest.y() - self.y())
            )
            self.angular_speed = max(
                -240, min(240, self.angular_speed + (dest.x() - self.x()) * 3.4)
            )
            self.move(dest)

    def mouseReleaseEvent(self, e):
        if e.button() != Q.LeftButton or self.press is None:
            return
        self.press = None
        self.setCursor(Q.OpenHandCursor)
        if not self.dragging:
            now = time.monotonic()
            head = e.pos().y() < self.height() * 0.42
            self.streak = (
                self.streak + 1
                if now - self.lasttap < 0.85 and self.head == head
                else 1
            )
            self.lasttap, self.head = now, head
            if head:
                self.play("petting" if self.streak >= 2 else "pat")
            elif self.streak >= 5:
                self.play("grumpy")
            else:
                self.play(("star", "jump", "wave", "sleep")[self.clicks % 4])
            self.clicks += 1
        elif not W.QApplication.screenAt(self.geometry().center()):
            self.home()
        if self.dragging:
            self.fall()
            vx, vy = self.throw
            if time.monotonic() - self.motion < 0.12 and math.hypot(vx, vy) > 560:
                self.toss = True
                self.vx = vx
                self.velocity = min(-350, vy)
        self.dragging = False
        self.save()

    def wheelEvent(self, e):
        if not e.angleDelta().y():
            return
        old = self.width()
        new = min(500, max(160, old + (20 if e.angleDelta().y() > 0 else -20)))
        self.set_size(new)

    def set_size(self, new):
        old = self.width()
        self.setFixedSize(new, new)
        self.move(self.pos() + C.QPoint((old - new) // 2, round((old - new) * 0.85)))
        self.px, self.py = self.x(), self.y()
        self.save()

    def save(self):
        self.cfg.setValue("position", self.pos())
        self.cfg.setValue("size", self.width())
        self.cfg.setValue("random", self.auto)
        self.cfg.setValue("roam", self.roam)
        self.cfg.setValue("skin", self.skin)
        self.cfg.setValue("bounce", self.bounce)
        for key in ("full", "eco", "interval"):
            self.cfg.setValue(key, getattr(self, key))
        self.cfg.sync()

    def menu(self, pt):
        menu = W.QMenu(self)
        menu.setStyleSheet(
            "QMenu{background:#fffaff;color:#372b55;padding:5px;border:1px solid #cebfe8;}"
            "QMenu::item{padding:6px 24px;} QMenu::item:selected{background:#e8dbff;border-radius:4px;}"
        )
        actions = {}
        settings = menu.addAction("桌宠设置…")
        wardrobe_menu = menu.addMenu("换装")
        choices = {}
        for code, name in wardrobe.available(ROOT).items():
            choice = wardrobe_menu.addAction(name)
            choice.setCheckable(True)
            choice.setChecked(self.skin == code)
            choices[choice] = code
        hide = menu.addAction("隐藏到托盘") if self.tray else None
        menu.addSeparator()
        for title, keys in GROUPS.items():
            sub = menu.addMenu(title)
            for k in keys:
                item = sub.addAction(LABELS[k])
                item.setEnabled(len(self.data) == len(LABELS))
                actions[item] = k
        menu.addSeparator()
        auto = menu.addAction("随机小动作")
        auto.setCheckable(True)
        auto.setChecked(self.auto)
        roam = menu.addAction("自动漫游")
        roam.setCheckable(True)
        roam.setChecked(self.roam)
        home = menu.addAction("回到右下角")
        quit_action = menu.addAction("退出 Mika")
        self.menu_open = True
        self.timer.stop()
        selected = menu.exec_(self.mapToGlobal(pt))
        self.menu_open = False
        self.timer.start()
        if selected in choices:
            if self.wear(choices[selected]):
                self.play("wave")
        elif selected in actions:
            self.play(actions[selected])
        elif selected == settings:
            self.open_settings()
        elif hide and selected == hide:
            self.toggle_visibility()
        elif selected == auto:
            self.auto = auto.isChecked()
        elif selected == roam:
            self.roam = roam.isChecked()
        elif selected == home:
            self.home()
        elif selected == quit_action:
            self.close()
        self.save()
        menu.deleteLater()

    def closeEvent(self, event):
        if self.tray:
            self.tray.hide()
        if self.preferences:
            self.preferences.close()
        self.loader.requestInterruption()
        self.loader.wait()
        event.accept()
        W.QApplication.quit()


def main():
    W.QApplication.setAttribute(Q.AA_EnableHighDpiScaling)
    app = W.QApplication(sys.argv)
    app.setWindowIcon(G.QIcon(str(ROOT / "Mika.ico")))
    if "--check" in sys.argv:
        for key in ("kitty", "snow"):
            assert wardrobe.load(ROOT, key) is not None
        for key in LABELS:
            assert (key[:-1] if key.endswith(("R", "L")) else key) in wardrobe.TRACKS
        for k in LABELS:
            frames = decode(k)
            if isinstance(frames, Sequence):
                for item in dict.fromkeys(frames.ids):
                    picture(item)
            assert frames[0].pixelColor(128, 128).alpha() > 240
            print(k, len(frames))
        return
    lock = C.QLockFile(str(ROOT / "Mika.lock"))
    if not lock.tryLock(50):
        return
    pet = Pet()
    app.setQuitOnLastWindowClosed(False)
    pet.install_tray()
    try:
        app.exec_()
    finally:
        lock.unlock()


if __name__ == "__main__":
    main()
