"""Exercise real animation decoding and the widget without opening a desktop window."""

import os, sys, time, tempfile
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pet import Pet, Q, C, G, W
from PyQt5.QtTest import QTest
from unittest.mock import patch

app = W.QApplication([])
with tempfile.TemporaryDirectory() as temp:
    p = Pet()
    p.cfg = C.QSettings(temp + "/test.ini", C.QSettings.IniFormat)
    p.loader.wait(20000)
    app.processEvents()
    assert len(p.data) == 61 and p.isVisible()
    p.gaze = time.monotonic() + 100
    p.play("idle")
    for name in ["star", "jump", "wave", "sleep"]:
        QTest.mouseClick(p, Q.LeftButton, pos=p.rect().center())
        assert p.current == name
        p.start = time.monotonic() - 0.7
        p.tick()
        shot = p.grab().toImage()
        assert (
            shot.pixelColor(0, 0).alpha() == 0
            and shot.pixelColor(shot.rect().center()).alpha() > 240
        )
        p.start -= 10
        p.tick()
        assert p.current == "idle"
    p.move(50, 50)
    QTest.mousePress(p, Q.LeftButton, pos=p.rect().center())
    delta = C.QPoint(23, 31)
    pos = p.rect().center() + delta
    p.mouseMoveEvent(
        G.QMouseEvent(
            C.QEvent.MouseMove,
            pos,
            p.mapToGlobal(pos),
            Q.NoButton,
            Q.LeftButton,
            Q.NoModifier,
        )
    )
    p.motion -= 0.2
    QTest.mouseRelease(p, Q.LeftButton, pos=p.rect().center())
    assert p.pos() == C.QPoint(50, 50) + delta
    assert p.current == "fall"
    for _ in range(36):
        p.last -= 0.045
        p.tick()
        if p.current == "land":
            break
    assert p.current == "land" and p.y() == p.floor()
    p.move(p.area().left() - int(p.width() * 0.16), p.floor())
    p.play("walkL")
    p.last -= 0.04
    p.tick()
    assert p.current == "walkR"
    p.play("flyR")
    for _ in range(14):
        p.last -= 0.04
        p.tick()
    assert p.y() < p.floor() - 40
    p.until = 0
    p.tick()
    assert p.current == "fall"
    p.play("idle")
    old = p.width()
    wheel = G.QWheelEvent(
        C.QPointF(60, 60),
        C.QPointF(110, 110),
        C.QPoint(),
        C.QPoint(0, -120),
        Q.NoButton,
        Q.NoModifier,
        Q.NoScrollPhase,
        False,
    )
    p.wheelEvent(wheel)
    assert p.width() == max(old - 20, 160)
    p.due = 0
    p.auto = True
    p.start -= 10
    p.tick()
    assert p.current != "idle"
    head = C.QPoint(p.width() // 2, p.height() // 3)
    for _ in range(2):
        QTest.mouseClick(p, Q.LeftButton, pos=head)
    assert p.current == "petting"
    for _ in range(5):
        QTest.mouseClick(p, Q.LeftButton, pos=p.rect().center())
    assert p.current == "grumpy"
    p.play("climb")
    p.host = None
    for _ in range(180):
        p.last -= 0.045
        p.tick()
        if p.current == "perch":
            break
    assert p.current == "perch"
    p.until = 0
    p.tick()
    assert p.current == "fall"
    p.play("blink")
    p.start -= 1.2
    p.tick()
    assert p.shifted
    p.play("peek")
    p.start -= 1
    p.tick()
    assert p.x() < 0 or p.geometry().right() > p.area().right()
    p.home()
    QTest.mousePress(p, Q.LeftButton, pos=p.rect().center())
    p.dragging = True
    p.throw = (-960, -540)
    QTest.mouseRelease(p, Q.LeftButton, pos=p.rect().center())
    assert p.toss
    for _ in range(48):
        p.last -= 0.045
        p.tick()
        if p.current == "dizzy":
            break
    assert p.current == "dizzy"
    p.open_settings()
    dialog=p.preferences
    dialog.sliders['size'].setValue(320)
    dialog.sliders['interval'].setValue(50)
    dialog.flags['eco'].setChecked(True)
    dialog.flags['full'].setChecked(True)
    with patch('pet.fullscreen',return_value=False):
        dialog.commit()
        assert p.width()==320 and p.cfg.value('interval',type=int)==50
        assert p.eco and p.timer.interval()==66
        p.toggle_visibility()
        assert not p.isVisible() and not p.timer.isActive()
        p.toggle_visibility()
        assert p.isVisible() and p.timer.isActive()
    with patch('pet.fullscreen',return_value=True):
        p.refresh_visibility()
        assert not p.timer.isActive() and not p.isVisible()
    with patch('pet.fullscreen',return_value=False):
        p.refresh_visibility()
        assert p.isVisible() and p.timer.isActive()
    p.open_settings()
    dialog.load(True)
    dialog.reject()
    assert p.width()==320 and p.interval==50
    p.close()
    print(
        "Click, transparent painting, return to idle, move, resize and auto-play passed."
    )
