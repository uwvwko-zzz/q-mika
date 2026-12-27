# -*- coding: utf-8 -*-
"""Export a Bilibili-ready 1080p showcase of all Mika clips + cover image + music-box BGM."""
from pathlib import Path
import math
import subprocess
import wave

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from imageio_ffmpeg import get_ffmpeg_exe

ROOT = Path(__file__).resolve().parent.parent
MEDIA = ROOT / 'media' / 'bilibili'
MEDIA.mkdir(parents=True, exist_ok=True)
FF = get_ffmpeg_exe()
W, H, FPS = 1920, 1080, 30
SRC_FPS = 24
S = 576

FONT_REG = 'C:/Windows/Fonts/msyh.ttc'
FONT_BOLD = 'C:/Windows/Fonts/msyhbd.ttc'

def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)

# group title, [(key, chinese label, seconds)], stage style
GROUPS = [
    ('基础互动', [
        ('idle', '待机眨眼', 3.4), ('wave', '挥手问好', 3.2), ('jump', '开心连跳', 3.6),
        ('star', '抱抱星星', 4.2), ('sleep', '打哈欠', 4.6),
    ]),
    ('移动与坐姿', [
        ('walkL', '向左走', 3.0), ('walkR', '向右走', 3.0), ('runL', '向左跑', 2.6),
        ('runR', '向右跑', 2.6), ('flyL', '向左飞', 3.0), ('flyR', '向右飞', 3.0), ('sit', '坐在任务栏', 3.4),
    ]),
    ('表情小动作', [
        ('left', '向左歪头', 2.8), ('right', '向右歪头', 2.8), ('stretch', '伸懒腰', 2.8),
        ('hair', '整理头发', 2.8), ('stare', '发呆', 2.8), ('pat', '摸摸头', 2.8),
        ('shy', '害羞', 2.8), ('angry', '生气', 2.8),
    ]),
    ('工作与生活', [
        ('type', '敲键盘', 2.9), ('read', '看书', 2.9), ('think', '思考', 2.9), ('win', '完成任务', 2.9),
        ('tea', '喝奶茶', 2.9), ('cake', '吃蛋糕', 2.9), ('game', '玩掌机', 2.9), ('moon', '召唤月亮', 3.2),
    ]),
    ('物理互动', [
        ('grab', '被拎起摇晃', 3.0), ('drop', '自由落体 · 着陆', 3.2),
    ]),
]

ALL_LABELS = {}
for _, items in GROUPS:
    for k, label, _ in items:
        ALL_LABELS[k] = label

_cache = {}
def decode(key):
    if key in _cache:
        return _cache[key]
    path = ROOT / 'clips' / f'{key}.webm'
    cmd = [FF, '-v', 'error', '-nostdin', '-c:v', 'libvpx-vp9', '-i', str(path),
           '-f', 'rawvideo', '-pix_fmt', 'rgba', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    frames = []
    size = S * S * 4
    while True:
        buf = p.stdout.read(size)
        if len(buf) != size:
            break
        arr = np.frombuffer(buf, np.uint8).reshape(S, S, 4).copy()
        if arr[:, :, 3].max() == 0:
            continue
        # skip fully duplicate consecutive frames to save RAM
        if not frames or not np.array_equal(arr, frames[-1]):
            frames.append(arr)
    p.wait()
    _cache[key] = frames
    return frames

# ---------- background & static UI ----------

def make_bg():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    t = y / H
    top = np.array([34, 26, 62], np.float32)
    bot = np.array([88, 64, 128], np.float32)
    bg = (1 - t[:, :, None]) * top + t[:, :, None] * bot
    # soft radial glow behind the character stage
    d = np.sqrt(((x - 560) / 560) ** 2 + ((y - 560) / 480) ** 2)
    glow = np.clip(1 - d, 0, 1) ** 1.6
    bg += glow[:, :, None] * np.array([78, 52, 96], np.float32)
    bg = np.clip(bg, 0, 255).astype(np.uint8)
    im = Image.fromarray(bg)
    dr = ImageDraw.Draw(im, 'RGBA')
    # stars (deterministic)
    rng = np.random.default_rng(42)
    for _ in range(110):
        sx, sy = int(rng.integers(0, W)), int(rng.integers(0, H))
        r = int(rng.choice([1, 1, 2, 2, 3]))
        a = int(rng.integers(40, 150))
        dr.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(255, 236, 190, a))
    # stage circle & floor shadow
    dr.ellipse((120, 840, 1000, 990), fill=(24, 14, 44, 90))
    dr.ellipse((185, 870, 935, 968), outline=(255, 220, 245, 70), width=3)
    # right playlist card
    dr.rounded_rectangle((1130, 138, 1870, 1000), radius=28, fill=(30, 22, 56, 165),
                         outline=(255, 226, 250, 60), width=2)
    return im.convert('RGB')

BG_PIL = make_bg()

def to_np(pil_im):
    return np.asarray(pil_im, dtype=np.uint8)

def text_rgba(text, fnt, fill, stroke=0, stroke_fill=(0, 0, 0, 0)):
    pad = stroke + 6
    tmp = Image.new('RGBA', (10, 10))
    box = ImageDraw.Draw(tmp).textbbox((0, 0), text, font=fnt, stroke_width=stroke)
    w, h = box[2] - box[0] + pad * 2, box[3] - box[1] + pad * 2
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - box[0], pad - box[1]), text, font=fnt, fill=fill,
                            stroke_width=stroke, stroke_fill=stroke_fill)
    return np.asarray(im, dtype=np.uint8)

def paste_rgba(dst, src, x, y):
    dh, dw = dst.shape[:2]
    sh, sw = src.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(dw, x + sw), min(dh, y + sh)
    if x1 <= x0 or y1 <= y0:
        return
    sub_s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    a = sub_s[:, :, 3:4].astype(np.float32) / 255.0
    dst[y0:y1, x0:x1] = (dst[y0:y1, x0:x1] * (1 - a) + sub_s[:, :, :3] * a).astype(np.uint8)

def draw_centered(dst, src, cx, cy):
    paste_rgba(dst, src, int(cx - src.shape[1] / 2), int(cy - src.shape[0] / 2))

# pre-render playlist panels per (group_idx, active_pos)
PLIST_CACHE = {}

def playlist_panel(gi, active_key):
    ck = (gi, active_key)
    if ck in PLIST_CACHE:
        return PLIST_CACHE[ck]
    title, items = GROUPS[gi]
    pw, ph = 740, 862
    im = Image.new('RGBA', (pw, ph), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.text((36, 26), title, font=font(38, True), fill=(255, 228, 248, 255))
    total_in_group = len(items)
    done = sum(1 for kk, _, _ in items if kk == active_key)
    dr.text((pw - 36, 36), f'{done} / {total_in_group}', font=font(28), fill=(205, 186, 235, 255), anchor='ra')
    dr.line((36, 92, pw - 36, 92), fill=(255, 226, 250, 50), width=2)
    n = len(items)
    row_h = min(88, int((ph - 120) / max(n, 1)))
    start_y = 112 + (ph - 120 - row_h * n) // 2
    for i, (k, label, _) in enumerate(items):
        y = start_y + i * row_h
        if k == active_key:
            dr.rounded_rectangle((24, y + 4, pw - 24, y + row_h - 4), radius=16,
                                 fill=(196, 152, 255, 72), outline=(255, 214, 248, 150), width=2)
            dr.polygon([(48, y + row_h / 2 - 10), (48, y + row_h / 2 + 10), (65, y + row_h / 2)],
                       fill=(255, 224, 130, 255))
            dr.text((76, y + row_h / 2), label, font=font(33, True), fill=(255, 255, 255, 255), anchor='lm')
            dr.text((pw - 50, y + row_h / 2), k if k != 'drop' else 'fall+land',
                    font=font(23), fill=(236, 208, 255, 255), anchor='rm')
        else:
            past = False
            keys_order = [kk for kk, _, _ in items]
            if active_key in keys_order and k in keys_order:
                past = keys_order.index(k) < keys_order.index(active_key)
            col = (255, 214, 248, 180) if past else (214, 200, 236, 200)
            if past:
                yy = y + row_h / 2
                dr.line([(44, yy), (51, yy + 7), (63, yy - 8)], fill=(255, 224, 130, 235), width=3)
            else:
                yy = y + row_h / 2
                dr.ellipse((51, yy - 3, 57, yy + 3), fill=(200, 184, 228, 160))
            dr.text((80, y + row_h / 2), label, font=font(31), fill=col, anchor='lm')
    arr = np.asarray(im, dtype=np.uint8)
    PLIST_CACHE[ck] = arr
    return arr

TOP_TITLE = text_rgba('Mika · 星月桌宠', font(48, True), (255, 238, 250, 255))
TOP_SUB = text_rgba('动作全展示  |  31 个透明动画片段', font(26), (220, 202, 245, 255))
FOOTER_NOTE = text_rgba('离线 Python/PyQt5 桌宠 · 透明序列帧动画', font(22), (218, 202, 242, 230))

def make_clean_bg():
    # background without the right playlist panel outline (for cover / intro)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    t = y / H
    bg = (1 - t[:, :, None]) * np.array([34, 26, 62], np.float32) + t[:, :, None] * np.array([88, 64, 128], np.float32)
    d = np.sqrt(((x - 520) / 560) ** 2 + ((y - 560) / 480) ** 2)
    bg += (np.clip(1 - d, 0, 1) ** 1.6)[:, :, None] * np.array([78, 52, 96], np.float32)
    im = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(im, 'RGBA')
    rng = np.random.default_rng(42)
    for _ in range(110):
        sx, sy = int(rng.integers(0, W)), int(rng.integers(0, H))
        r = int(rng.choice([1, 1, 2, 2, 3]))
        dr.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(255, 236, 190, int(rng.integers(40, 150))))
    dr.ellipse((100, 840, 1020, 990), fill=(24, 14, 44, 90))
    dr.ellipse((175, 870, 945, 968), outline=(255, 220, 245, 70), width=3)
    return im.convert('RGB')

CLEAN_BG = make_clean_bg()

def make_frame_base(with_header=True):
    arr = np.array(to_np(BG_PIL), copy=True)
    if with_header:
        paste_rgba(arr, TOP_TITLE, 70, 34)
        paste_rgba(arr, TOP_SUB, 72, 98)
        paste_rgba(arr, FOOTER_NOTE, 70, 1016)
    return arr

BASE_FRAME = make_frame_base()

# ---------- character compositing ----------

ROT_CACHE = {}

def get_rot_frame(key, idx, angle):
    q = round(angle * 2) / 2
    ck = (key, idx, q)
    if ck in ROT_CACHE:
        return ROT_CACHE[ck]
    arr = decode(key)[idx]
    im = Image.fromarray(arr, 'RGBA').rotate(q, resample=Image.BICUBIC, center=(288, 455))
    out = np.asarray(im, dtype=np.uint8)
    ROT_CACHE[ck] = out
    return out

def blend_char(bg, arr, cx, feet_y, scale=1.0):
    if scale != 1.0:
        nw, nh = int(S * scale), int(S * scale)
        arr = np.asarray(Image.fromarray(arr, 'RGBA').resize((nw, nh), Image.Resampling.LANCZOS))
    else:
        nw, nh = S, S
    # character feet inside source frame are around y=490
    x0 = int(cx - nw / 2)
    y0 = int(feet_y - 490 * scale)
    # draw soft shadow proportional to height above floor
    lift = max(0, (feet_y - 930))
    sh_alpha = max(0, int(95 - lift * 0.14))
    if sh_alpha > 0 and 40 < cx < 1100:
        tmp = Image.new('RGBA', (10, 10))
        shadow = Image.new('RGBA', (360, 90), (0, 0, 0, 0))
        ImageDraw.Draw(shadow).ellipse((20, 25, 340, 65), fill=(12, 6, 28, sh_alpha))
        shadow = shadow.resize((max(80, int(360 - lift * 0.1)), 90))
        paste_rgba(bg, np.asarray(shadow), int(cx - shadow.width / 2), 886)
    sub = bg[max(0, y0):min(H, y0 + nh), max(0, x0):min(W, x0 + nw)]
    if sub.size == 0:
        return
    sy0, sy1 = max(0, y0) - y0, min(H, y0 + nh) - y0
    sx0, sx1 = max(0, x0) - x0, min(W, x0 + nw) - x0
    f = arr[sy0:sy1, sx0:sx1]
    a = f[:, :, 3:4].astype(np.float32) / 255.0
    sub[:] = (sub * (1 - a) + f[:, :, :3] * a).astype(np.uint8)

# ---------- audio: original gentle music-box melody ----------

def synthesize_bgm(seconds, path):
    sr = 48000
    total = int(seconds * sr)
    mix = np.zeros((total, 2), np.float32)
    # simple original melody in F major pentatonic-ish: (time_beats, midi_note, dur_beats, vel)
    # chord loop: F -> Dm -> Bb -> C (4 beats each), 12 beats per bar
    chords = [
        ([53, 60, 65], 0), ([50, 57, 62], 0), ([46, 53, 58], 0), ([48, 55, 60], 0),
    ]
    melody = [69, 72, 74, 72, 69, 65, 69, 67, 65, 67, 69, 72, 70, 69, 67, 65]
    bpm = 96
    beat = 60.0 / bpm
    loop_beats = 16
    loop_sec = loop_beats * beat
    bar = 0
    t_cur = 0.0
    note_idx = 0
    rng = np.random.default_rng(7)
    while t_cur < seconds - 1.0:
        # chord pad (soft)
        root_ch = chords[bar % 4][0]
        for cn in root_ch:
            f = 440.0 * 2 ** ((cn - 69) / 12)
            i0 = int(t_cur * sr)
            n = min(total - i0, int(loop_sec * 0.5 * 4 * sr))
            if n <= 0: continue
            tt = np.arange(n) / sr
            env = np.minimum(1, tt / 0.6) * np.minimum(1, (n / sr - tt) / 0.8) * 0.035
            tone = np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(2 * np.pi * f * 2 * tt)
            pan = 0.4 if cn < 55 else 0.6
            mix[i0:i0 + n, 0] += tone * env * pan
            mix[i0:i0 + n, 1] += tone * env * (1 - pan)
        # 4 melody notes per chord bar (2 beats each)
        for step in range(4):
            nt = t_cur + step * 2 * beat
            m = melody[note_idx % len(melody)]
            note_idx += 1
            f = 440.0 * 2 ** ((m - 69) / 12)
            i0 = int(nt * sr)
            n = min(total - i0, int(2.2 * sr))
            if n <= 0: continue
            tt = np.arange(n) / sr
            env = np.exp(-tt * 2.6) * (1 - np.exp(-tt * 120))
            # celesta/music-box partials
            tone = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 3 * tt) * np.exp(-tt * 5)
                    + 0.15 * np.sin(2 * np.pi * f * 2 * tt)) * env * 0.13
            pan = 0.35 + 0.3 * rng.random()
            mix[i0:i0 + n, 0] += tone * pan
            mix[i0:i0 + n, 1] += tone * (1 - pan)
        t_cur += loop_sec * 0.5  # advance 4 beats? use full loop
        bar += 1
    # proper non-overlap loop progression fix: rebuild cleanly below

def build_bgm(seconds, path):
    sr = 48000
    total = int(seconds * sr)
    mix = np.zeros((total, 2), np.float32)
    bpm = 92
    beat = 60.0 / bpm
    chords = [(53, 60, 65), (50, 57, 62), (46, 53, 58), (48, 55, 60)]
    melody = [69, 72, 74, 72, 69, 65, 69, 67, 65, 67, 69, 72, 70, 69, 67, 65]
    bar_len = 4 * beat
    bar = 0
    rng = np.random.default_rng(11)
    def add_note(start_s, freq, amp, dur, decay, pan):
        i0 = int(start_s * sr)
        n = min(total - i0, int(dur * sr))
        if i0 < 0 or n <= 0:
            return
        tt = np.arange(n) / sr
        env = np.exp(-tt * decay) * np.minimum(1, tt / 0.006)
        tone = (np.sin(2 * np.pi * freq * tt)
                + 0.22 * np.sin(2 * np.pi * freq * 2 * tt) * np.exp(-tt * decay * 1.6)
                + 0.18 * np.sin(2 * np.pi * freq * 3 * tt) * np.exp(-tt * decay * 3.2)) * env * amp
        mix[i0:i0 + n, 0] += tone * pan
        mix[i0:i0 + n, 1] += tone * (1 - pan)
    while bar * bar_len < seconds - 0.5:
        t0 = bar * bar_len
        # warm pad chord
        for cn in chords[bar % 4]:
            f = 440.0 * 2 ** ((cn - 69) / 12)
            i0 = int(t0 * sr)
            n = min(total - i0, int(bar_len * sr))
            tt = np.arange(n) / sr
            env = np.minimum(1, tt / 0.5) * np.minimum(1, (bar_len - tt) / 0.5)
            tone = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 2 * tt)) * env * 0.028
            mix[i0:i0 + n, 0] += tone * 0.5
            mix[i0:i0 + n, 1] += tone * 0.5
        # 8 eighth-note music-box arpeggio/melody notes
        for e in range(8):
            idx = (bar * 8 + e) % len(melody)
            m = melody[idx]
            if e in (2, 5) and bar % 2 == 1:
                continue
            add_note(t0 + e * beat * 0.5, 440.0 * 2 ** ((m - 69) / 12), 0.11, 1.6, 3.0, 0.3 + 0.4 * rng.random())
        # soft bass root on beat 1 and 3
        add_note(t0, 440.0 * 2 ** ((chords[bar % 4][0] - 12 - 69) / 12), 0.07, 1.4, 3.5, 0.5)
        bar += 1
    # soft sparkle chime at every section boundary (approx every 20s not exact; gentle chime every 8 bars)
    for b in range(0, bar, 8):
        for off, note in [(0.0, 81), (0.18, 86), (0.36, 89)]:
            add_note(b * bar_len + off, 440.0 * 2 ** ((note - 69) / 12), 0.06, 2.0, 2.5, 0.6)
    # fade in / out
    fade = int(1.5 * sr)
    mix[:fade] *= np.linspace(0, 1, fade)[:, None]
    mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
    pcm = (np.clip(mix, -0.95, 0.95) * 32767).astype(np.int16)
    with wave.open(str(path), 'wb') as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

# ---------- timeline ----------

INTRO_T = 3.2
OUTRO_T = 3.2

def build_timeline():
    segs = [('intro', INTRO_T)]
    total_unique = sum(len(g[1]) for g in GROUPS[:-1]) + 2  # drop counts as 1 slot representing fall+land
    # count: basic 5 + move 7 + face 8 + life 8 + physics 2 = 30 entries in playlist; label says 31 clips (incl. fall & land)
    for gi, (_, items) in enumerate(GROUPS):
        for k, label, dur in items:
            segs.append(('play', gi, k, dur))
    segs.append(('outro', OUTRO_T))
    return segs

def render():
    segs = build_timeline()
    total_s = sum(s[-1] for s in segs)
    wav_path = MEDIA/'bilibili_bgm.wav'
    build_bgm(total_s, wav_path)

    out_mp4 = MEDIA/'Mika-B站展示-1080p.mp4'
    cmd = [FF, '-y', '-loglevel', 'error',
           '-f', 'rawvideo', '-s', f'{W}x{H}', '-pix_fmt', 'rgb24', '-r', str(FPS), '-i', '-',
           '-i', str(wav_path),
           '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-maxrate', '12M', '-bufsize', '24M', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', str(out_mp4)]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    # title overlays for intro/outro
    big_title = text_rgba('Mika · 星月桌宠', font(96, True), (255, 240, 252, 255), stroke=2, stroke_fill=(80, 40, 110, 180))
    sub1 = text_rgba('31 个动作片段全展示 · 透明序列帧桌宠', font(38), (246, 224, 255, 255))
    sub2 = text_rgba('待机 / 移动 / 表情 / 日常 / 物理互动', font(28), (210, 192, 240, 255))
    end_title = text_rgba('感谢观看 · 欢迎三连', font(84, True), (255, 240, 252, 255), stroke=2, stroke_fill=(80, 40, 110, 180))
    end_sub = text_rgba('Mika · 离线桌宠 | 支持摸头、拖拽、随机小动作与桌面漫游', font(32), (238, 218, 252, 255))

    t_global = 0.0
    frame_no = 0

    # helper to get frame index of a clip
    def cf(key, t_local):
        frames = decode(key)
        # loop but keep tiny idle-like continuity via modulo
        return frames[int(t_local * SRC_FPS) % len(frames)]

    def emit(arr):
        nonlocal frame_no
        enc.stdin.write(arr.tobytes())
        frame_no += 1

    for seg in segs:
        kind = seg[0]
        dur = seg[-1]
        n_frames = int(round(dur * FPS))
        if kind == 'intro':
            for f in ('wave', 'star', 'jump'):
                decode(f)
            for i in range(n_frames):
                t = i / FPS
                arr = np.array(to_np(CLEAN_BG), copy=True)
                ov = Image.new('RGBA', (740, 862), (0, 0, 0, 0))
                d = ImageDraw.Draw(ov)
                d.rounded_rectangle((0, 0, 740, 862), radius=28, fill=(30, 22, 56, 195), outline=(255, 226, 250, 90), width=2)
                lines = [('基础互动', '待机眨眼 · 挥手 · 连跳 · 抱星 · 打哈欠'),
                         ('移动与坐姿', '左右走 / 跑 / 飞 · 坐任务栏'),
                         ('表情小动作', '歪头 · 伸懒腰 · 害羞 · 生气 等'),
                         ('工作与生活', '敲键盘 · 奶茶 · 蛋糕 · 掌机 · 月亮'),
                         ('物理互动', '拎起摇晃 · 自由落体 · 着陆')]
                yy = 40
                for gt, desc in lines:
                    d.text((36, yy), gt, font=font(32, True), fill=(255, 228, 248, 255))
                    d.text((36, yy + 48), desc, font=font(23), fill=(210, 196, 234, 255))
                    yy += 160
                paste_rgba(arr, np.asarray(ov), 1130, 110)
                key = ['wave', 'star', 'jump'][min(2, int(t / (dur / 3)))]
                blend_char(arr, cf(key, t), 545, 965, 1.15)
                draw_centered(arr, big_title, 560, 165)
                draw_centered(arr, sub1, 560, 285)
                draw_centered(arr, sub2, 560, 345)
                emit(arr)
        elif kind == 'outro':
            decode('moon')
            for i in range(n_frames):
                t = i / FPS
                arr = np.array(to_np(CLEAN_BG), copy=True)
                ov = Image.new('RGBA', (740, 862), (0, 0, 0, 0))
                d = ImageDraw.Draw(ov)
                d.rounded_rectangle((0, 0, 740, 862), radius=28, fill=(30, 22, 56, 195), outline=(255, 226, 250, 90), width=2)
                d.text((370, 150), '制作方式', font=font(38, True), fill=(255, 228, 248, 255), anchor='mm')
                for j, line in enumerate(['AI 绘制八格动作图', '切格抽帧 + 绿幕透明通道', '透明 VP9 WebM 序列帧',
                                          'PyQt5 桌面实时合成与交互', '', '共 31 个动作片段']):
                    d.text((370, 260 + j * 72), line, font=font(29, j == 5), fill=(220, 204, 242, 255), anchor='mm')
                paste_rgba(arr, np.asarray(ov), 1130, 110)
                blend_char(arr, cf('moon', t), 545, 965, 1.15)
                draw_centered(arr, end_title, 560, 175)
                draw_centered(arr, end_sub, 560, 290)
                emit(arr)
        else:
            _, gi, key, _ = seg
            group_items = GROUPS[gi][1]
            # preload group
            for kk, _, _ in group_items:
                decode('fall' if kk == 'drop' else kk)
                if kk == 'drop':
                    decode('land')
            for i in range(n_frames):
                t = i / FPS
                arr = make_frame_base()
                label_txt = None
                cx, feet_y = 545, 955
                if key == 'grab':
                    fl = decode('grab')
                    idx = int(t * SRC_FPS) % len(fl)
                    rot = get_rot_frame('grab', idx, 10 * math.sin(t * 5.5))
                    blend_char(arr, rot, cx, feet_y, 1.18)
                elif key == 'drop':
                    if t < 1.45:
                        fall_fr = decode('fall')
                        fr = fall_fr[int(t * SRC_FPS) % len(fall_fr)]
                        prog = t / 1.45
                        feet_y_cur = 520 + (feet_y - 520) * (prog ** 1.8)
                        blend_char(arr, fr, cx, feet_y_cur, 1.18)
                    elif t < 1.95:
                        land = decode('land')
                        idx = min(len(land) - 1, int((t - 1.45) * SRC_FPS))
                        blend_char(arr, land[idx], cx, feet_y, 1.18)
                    else:
                        blend_char(arr, cf('idle', t - 1.95), cx, feet_y, 1.18)
                elif key.startswith('fly'):
                    blend_char(arr, cf(key, t), cx, 900 + 45 * math.sin(t * 3.2), 1.18)
                else:
                    blend_char(arr, cf(key, t), cx, feet_y, 1.18)

                paste_rgba(arr, playlist_panel(gi, key), 1130, 138)

                # current action banner above stage (no overlap with header or footer)
                cur_label = dict((k, l) for _, items in GROUPS for k, l, _ in items)[key]
                ban = text_rgba(cur_label, font(42, True), (255, 242, 252, 255), stroke=1, stroke_fill=(60, 30, 90, 220))
                bx = 560 - ban.shape[1] // 2
                import cv2 as _cv
                tri_cy = 175
                tri_x = bx - 28
                _cv.fillPoly(arr, [_cv.array([[tri_x, tri_cy - 13], [tri_x, tri_cy + 13], [tri_x + 20, tri_cy]], dtype=_cv.int32) if False else
                                   __import__('numpy').array([[tri_x, tri_cy - 13], [tri_x, tri_cy + 13], [tri_x + 20, tri_cy]], dtype='int32')], (255, 224, 130))
                paste_rgba(arr, ban, bx, tri_cy - ban.shape[0] // 2)

                # bottom progress bar
                import cv2 as _cv
                _cv.rectangle(arr, (0, H - 6), (int(W * (t_global + t) / total_s), H), (255, 205, 240), -1)
                emit(arr)
        t_global += dur
        print(f'finished segment {seg[:3]} ({t_global:.1f}s / {total_s:.1f}s)', flush=True)

    enc.stdin.close()
    ret = enc.wait()
    assert ret == 0, f'ffmpeg exit {ret}'
    try:
        wav_path.unlink()
    except OSError:
        pass
    print('saved:', out_mp4)
    make_cover()

def make_cover():
    arr = np.array(to_np(CLEAN_BG), copy=True)
    # widen stage shadow not needed; place three poses cleanly left of x=1180
    for k, cx, fy, sc in [('wave', 265, 965, 0.98), ('star', 600, 970, 1.12), ('moon', 935, 965, 0.98)]:
        frames = decode(k)
        blend_char(arr, frames[len(frames) // 2], cx, fy, sc)
    im = Image.fromarray(arr)
    dr = ImageDraw.Draw(im)
    dr.rounded_rectangle((1220, 110, 1870, 970), radius=36, fill=(32, 24, 60), outline=(255, 222, 248), width=3)
    # top-left badge
    dr.rounded_rectangle((60, 50, 490, 125), radius=18, fill=(32, 24, 60), outline=(255, 222, 248), width=2)
    dr.text((275, 87), 'B站 · 动作全展示', font=font(30, True), fill=(255, 232, 250), anchor='mm')
    def ctext(text, y, f, col):
        d = ImageDraw.Draw(im)
        box = d.textbbox((0, 0), text, font=f)
        d.text((1550 - (box[2] - box[0]) / 2, y), text, font=f, fill=col)
    ctext('Mika', 205, font(110, True), (255, 232, 250))
    ctext('星月桌宠', 350, font(92, True), (255, 220, 245))
    ctext('31 个动作全展示', 505, font(50, True), (255, 218, 128))
    ctext('透明序列帧 · 离线桌宠', 605, font(32), (224, 206, 246))
    ctext('摸头 / 拖拽 / 漫游 / 日常小动作', 665, font(28), (205, 186, 232))
    im.save(MEDIA/'Bilibili-cover.png')
    print('saved cover:', MEDIA/'Bilibili-cover.png')

if __name__ == '__main__':
    render()
