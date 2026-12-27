"""Outfit atlas player. Coordinates are in a 256 px square, feet at y=218."""

from pathlib import Path
from math import sin, cos, pi
from PyQt5 import QtCore as C, QtGui as G

NAMES = {"classic": "星月礼服", "kitty": "猫耳睡衣", "snow": "冬季斗篷"}
TRACKS = {
    "idle": [0],
    "wave": [0, 3, 13, 3, 13, 3, 0],
    "jump": [0, 10, 14, 10, 0],
    "star": [0, 12, 24, 24, 13, 0],
    "sleep": [0, 1, 2, 30, 15, 15, 15, 2, 1, 0],
    "walk": [4, 5, 4, 5],
    "run": [6, 5, 6, 5],
    "fly": [7],
    "sit": [11],
    "left": [0, 1, 0],
    "right": [0, 1, 0],
    "stretch": [0, 1, 30, 30, 13, 0],
    "hair": [0, 12, 31, 12, 0],
    "stare": [0, 1, 1, 0],
    "pat": [0, 2, 13, 13, 0],
    "shy": [0, 12, 31, 12, 0],
    "angry": [0, 28, 28, 0],
    "type": [0, 16, 16, 16, 16, 0],
    "read": [0, 17, 17, 17, 0],
    "think": [0, 1, 18, 18, 0],
    "win": [0, 19, 14, 19, 0],
    "tea": [0, 20, 20, 13, 0],
    "cake": [0, 21, 21, 13, 0],
    "game": [0, 22, 22, 28, 22, 0],
    "moon": [0, 23, 23, 23, 0],
    "grab": [8],
    "fall": [9],
    "land": [10, 10, 0],
    "climb": [4, 5, 6, 5],
    "perch": [11],
    "peek": [0, 1, 0],
    "chase": [6, 5, 4, 5],
    "petting": [0, 13, 12, 31, 12, 13, 0],
    "dizzy": [29, 29, 10, 1, 0],
    "bubbles": [0, 25, 25, 25, 0],
    "swing": [27],
    "meteor": [0, 26, 26, 26, 13, 0],
    "portal": [0, 30, 26, 30, 0],
    "blink": [0, 26, 26, 26, 0],
    "spark": [0, 26, 24, 13, 0],
    "wish": [0, 2, 24, 13, 0],
    "orbit": [0, 26, 23, 27, 23, 0],
    "oops": [0, 26, 9, 29, 10, 0],
    "catch": [0, 8, 24, 13, 0],
    "nap": [11, 1, 15, 15, 11],
    "morning": [15, 2, 1, 30, 3, 0],
    "night": [23, 2, 15, 15, 0],
    "bashful": [3, 12, 31, 12, 0],
    "grumpy": [0, 28, 10, 14, 28, 0],
    "snack": [0, 20, 21, 13, 0],
    "study": [0, 17, 18, 17, 19, 0],
    "coding": [0, 16, 18, 16, 19, 0],
    "victory": [19, 10, 14, 10, 19, 13, 0],
    "rest": [16, 1, 30, 20, 0],
    "gaming": [22, 28, 22, 19, 13, 0],
    "hello": [0, 3, 13, 3, 12, 0],
    "surprise": [0, 8, 24, 13, 0],
    "dance": [0, 3, 30, 3, 30, 14, 0],
}


def available(root):
    items = {"classic": NAMES["classic"]}
    for path in sorted((root / "skins").glob("*.png")):
        if path.stem != "classic" and path.stat().st_size < 32 * 1024 * 1024:
            reader = G.QImageReader(str(path), b"png")
            if reader.size() == C.QSize(2048, 1024):
                items[path.stem] = NAMES.get(path.stem, path.stem)
    return items


def load(root, key):
    if key == "classic":
        return None
    if key not in available(root):
        raise ValueError("未找到有效的皮肤文件")
    image = G.QImage(str(root / "skins" / (key + ".png")), "PNG")
    if image.isNull() or not image.hasAlphaChannel():
        raise ValueError("请使用带透明通道的 2048 × 1024 PNG")
    return image.convertToFormat(G.QImage.Format_ARGB32_Premultiplied)


def star(p, x, y, r, a):
    p.setPen(C.Qt.NoPen)
    p.setBrush(G.QColor("#ffcf64"))
    p.drawPolygon(
        G.QPolygonF(
            [
                C.QPointF(
                    x + cos(a + j * pi / 4) * r * (0.32 if j % 2 else 1),
                    y + sin(a + j * pi / 4) * r * (0.32 if j % 2 else 1),
                )
                for j in range(8)
            ]
        )
    )


def draw(p, atlas, key, t, n, side=1):
    u = t / n
    phase = u * 2 * pi
    motion = key[:-1] if key.endswith(("L", "R")) else key
    poses = TRACKS[motion]
    idx = poses[min(len(poses) - 1, int(u * len(poses)))]
    x = y = angle = 0
    if motion == "idle":
        idx = 2 if t in (28, 29, 87, 88, 89) else 1 if t in (27, 30, 86, 90) else 0
        y = -1.8 * sin(phase) ** 2
    elif motion in ("walk", "run", "chase", "climb"):
        y = -abs(sin(2 * phase)) * (6 if motion == "run" else 3)
    elif motion == "fly":
        y = -5 * sin(phase)
    elif motion == "jump":
        for start, end in [(12, 28), (45, 58)]:
            if start - 4 <= t < start or end < t <= end + 3:
                idx = 10
            if start <= t <= end:
                v = (t - start) / (end - start)
                idx = 14
                y = -4 * v * (1 - v) * 42
    elif motion in ("left", "right", "peek", "wave", "hello", "shy"):
        angle = (-7 if motion in ("left", "wave") else 7) * sin(phase / 2)
    elif motion in ("swing", "orbit"):
        x = 22 * sin(phase)
        y = -11 * sin(phase) ** 2
        angle = 6 * sin(phase)
    elif motion in ("sit", "perch", "nap", "sleep", "night"):
        angle = 2 * sin(phase)
    elif motion in ("grumpy", "angry", "dizzy"):
        angle = 6 * sin(phase * 4) * (1 - u)
    elif motion == "dance":
        angle = 11 * sin(phase * 2)
    else:
        y = -3 * abs(sin(phase * 2))
    p.save()
    p.translate(128 + x, 128 + y)
    p.rotate(angle)
    if key.endswith("R") or (motion == "chase" and side > 0):
        p.scale(-1, 1)
    if not (motion == "blink" and 0.37 < u < 0.62):
        p.drawImage(
            C.QRect(-128, -128, 256, 256),
            atlas,
            C.QRect(idx % 8 * 256, idx // 8 * 256, 256, 256),
        )
    p.restore()
    if motion in (
        "star",
        "wish",
        "catch",
        "spark",
        "win",
        "victory",
        "hello",
        "orbit",
        "swing",
        "surprise",
        "petting",
        "coding",
    ):
        for i in range(6):
            a = phase + i * pi / 3
            star(p, 128 + 91 * cos(a), 125 + 86 * sin(a), 7 * sin(phase / 2), a)
    if motion in ("blink", "portal", "oops"):
        p.setBrush(C.Qt.NoBrush)
        for i in range(2):
            p.setPen(G.QPen(G.QColor("#dd99ff"), 2))
            p.drawEllipse(C.QPointF(128, 211), 72 + 12 * i, 15 + 4 * i)
        for i in range(12):
            a = phase + i * pi / 6
            star(
                p, 128 + 90 * cos(a), 204 - 150 * u + 22 * sin(a), 6 * sin(phase / 2), a
            )
    if motion == "meteor":
        for j in range(6):
            v = u * 1.6 - j * 0.12
            if 0 < v < 1:
                x, y = 202 - 179 * v, 29 + 193 * v
                p.setPen(G.QPen(G.QColor("#ffd5a1"), 2))
                p.drawLine(C.QPointF(x, y), C.QPointF(x + 20, y - 20))
                star(p, x, y, 8, v)
    if motion == "bubbles":
        for j in range(4):
            v = u * 1.5 - j * 0.16
            if 0 < v < 1:
                p.setBrush(G.QColor(161, 222, 255, 65))
                p.setPen(G.QPen(G.QColor("#c6eaff"), 1.5))
                p.drawEllipse(
                    C.QPointF(76 - 44 * v + 11 * sin(phase + j), 139 - 112 * v),
                    5 + 8 * v,
                    5 + 8 * v,
                )
