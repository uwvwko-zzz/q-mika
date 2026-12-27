"""Mika desktop preferences and Windows foreground-window detection."""

import ctypes
from ctypes import wintypes
import sys
from PyQt5 import QtCore as C, QtGui as G, QtWidgets as W
import wardrobe


def fullscreen():
    if sys.platform != "win32":
        return False
    user = ctypes.windll.user32
    user.GetForegroundWindow.restype = wintypes.HWND
    hwnd = wintypes.HWND(user.GetForegroundWindow())
    if not hwnd or user.IsIconic(hwnd):
        return False
    name = ctypes.create_unicode_buffer(128)
    user.GetClassNameW(hwnd, name, 128)
    if name.value in ("WorkerW", "Progman", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"):
        return False

    class Info(ctypes.Structure):
        _fields_ = [
            ("size", wintypes.DWORD),
            ("screen", wintypes.RECT),
            ("work", wintypes.RECT),
            ("flags", wintypes.DWORD),
        ]

    user.MonitorFromWindow.restype = wintypes.HANDLE
    monitor = wintypes.HANDLE(user.MonitorFromWindow(hwnd, 2))
    info = Info(ctypes.sizeof(Info))
    bounds = wintypes.RECT()
    if not user.GetMonitorInfoW(monitor, ctypes.byref(info)) or not user.GetWindowRect(
        hwnd, ctypes.byref(bounds)
    ):
        return False
    s = info.screen
    return (
        bounds.left <= s.left
        and bounds.top <= s.top
        and bounds.right >= s.right
        and bounds.bottom >= s.bottom
    )


class Preferences(W.QDialog):
    def __init__(self, pet):
        super().__init__(
            None, C.Qt.Window | C.Qt.WindowStaysOnTopHint | C.Qt.WindowCloseButtonHint
        )
        self.pet = pet
        self.setWindowTitle("Mika  ·  桌宠设置")
        self.setFixedWidth(448)
        self.setStyleSheet(
            """
            QDialog {background:#faf8ff}
            QWidget {color:#362d50;font:10pt 'Microsoft YaHei UI'}
            QLabel#title {font-size:20pt;font-weight:700;color:#492d79}
            QLabel#hint {color:#736589;font-size:9pt}
            QFrame#card {background:white;border:1px solid #e7def8;border-radius:16px}
            QSlider::groove:horizontal {height:6px;border-radius:3px;background:#ece5f9}
            QSlider::sub-page:horizontal {background:#9675e6;border-radius:3px}
            QSlider::handle:horizontal {width:16px;margin:-5px 0;background:#7045c8;border-radius:8px}
            QCheckBox {spacing:10px;padding:5px 0}
            QCheckBox::indicator {width:16px;height:16px;border-radius:6px;border:2px solid #d1c6e7;background:white}
            QCheckBox::indicator:checked {background:#7448ce;border:2px solid #e4d6ff}
            QPushButton {padding:9px 17px;border:0;border-radius:10px;background:#efe9fb;color:#56378a}
            QPushButton:hover {background:#e1d6ff}
            QPushButton#done {background:#7045c8;color:white;font-weight:600}
            QPushButton#done:hover {background:#5832ac}
        """
        )
        outer = W.QVBoxLayout(self)
        outer.setContentsMargins(24, 12, 24, 16)
        outer.setSpacing(10)
        header = W.QHBoxLayout()
        avatar = W.QLabel()
        avatar.setPixmap(W.QApplication.windowIcon().pixmap(72, 72))
        header.addWidget(avatar)
        title = W.QVBoxLayout()
        title.addWidget(W.QLabel("Mika", objectName="title"))
        title.addWidget(W.QLabel("星月桌宠   /   v1.3.0", objectName="hint"))
        header.addLayout(title)
        header.addStretch()
        outer.addLayout(header)
        self.tabs = W.QTabWidget()
        self.tabs.setStyleSheet(
            """
          QTabWidget::pane{border:0}
          QTabBar::tab{background:#eee8fc;color:#635484;padding:7px 24px;margin:0 5px 6px 0;border-radius:9px}
          QTabBar::tab:selected{background:#7045c8;color:white}
          QComboBox{padding:7px;background:white;border:1px solid #cbbbe5;border-radius:8px}
        """
        )
        outer.addWidget(self.tabs)
        card = W.QFrame(objectName="card")
        self.tabs.addTab(card, "常规设置")
        closet = W.QFrame(objectName="card")
        self.tabs.addTab(closet, "换装")
        column = W.QVBoxLayout(closet)
        column.setContentsMargins(16, 10, 16, 12)
        self.sample = W.QLabel(alignment=C.Qt.AlignCenter)
        self.sample.setMinimumHeight(200)
        column.addWidget(self.sample, 1)
        self.skins = W.QComboBox()
        self.skins.setAccessibleName("选择服装")
        self.skins.currentIndexChanged.connect(self.preview_skin)
        column.addWidget(self.skins)
        folder = W.QPushButton("打开皮肤文件夹")
        folder.clicked.connect(self.show_folder)
        column.addWidget(folder)
        column.addWidget(
            W.QLabel("放入 8 × 4 透明 PNG 图集后重开设置。", objectName="hint")
        )
        box = W.QVBoxLayout(card)
        box.setContentsMargins(20, 18, 20, 18)
        box.setSpacing(6)
        self.sliders = {}
        for key, label, low, high, unit in [
            ("size", "桌宠大小", 160, 500, " px"),
            ("interval", "活动间隔", 8, 120, " 秒"),
        ]:
            row = W.QHBoxLayout()
            row.addWidget(W.QLabel(label))
            row.addStretch()
            readout = W.QLabel()
            row.addWidget(readout)
            box.addLayout(row)
            slider = W.QSlider(C.Qt.Horizontal)
            slider.setRange(low, high)
            slider.setAccessibleName(label)
            slider.valueChanged.connect(
                lambda val, r=readout, u=unit: r.setText(str(val) + u)
            )
            box.addWidget(slider)
            self.sliders[key] = slider
        self.flags = {}
        for key, label in [
            ("auto", "随机小动作"),
            ("roam", "自动漫游"),
            ("full", "全屏时隐藏并暂停"),
            ("eco", "省电模式 · 降低刷新频率"),
            ("bounce", "落地回弹"),
        ]:
            self.flags[key] = W.QCheckBox(label)
            box.addWidget(self.flags[key])
        hint = W.QLabel(objectName="hint")

        def explain(index):
            hint.setText(
                "实际活动间隔会有少量随机变化。"
                if index == 0
                else "点击保存设置后换装，取消可保留原服装。"
            )

        self.tabs.currentChanged.connect(explain)
        explain(0)
        outer.addWidget(hint)
        row = W.QHBoxLayout()
        reset = W.QPushButton("恢复默认")
        reset.clicked.connect(lambda: self.load(True))
        row.addWidget(reset)
        row.addStretch()
        cancel = W.QPushButton("取消")
        cancel.clicked.connect(self.reject)
        row.addWidget(cancel)
        apply = W.QPushButton("保存设置", objectName="done")
        apply.clicked.connect(self.commit)
        apply.setDefault(True)
        row.addWidget(apply)
        outer.addLayout(row)

    def show_folder(self):
        folder = self.pet.skin_root / "skins"
        folder.mkdir(exist_ok=True)
        G.QDesktopServices.openUrl(C.QUrl.fromLocalFile(str(folder)))

    def preview_skin(self):
        key = self.skins.currentData()
        if not key:
            return
        try:
            atlas = wardrobe.load(self.pet.skin_root, key)
            image = (
                atlas.copy(0, 0, 256, 256)
                if atlas is not None
                else self.pet.data["idle"][0]
            )
            self.sample.setPixmap(
                G.QPixmap.fromImage(image).scaled(
                    228, 228, C.Qt.KeepAspectRatio, C.Qt.SmoothTransformation
                )
            )
        except (KeyError, ValueError):
            self.sample.setText("暂时无法预览这套服装")

    def load(self, defaults=False):
        self.skins.blockSignals(True)
        self.skins.clear()
        for key, name in wardrobe.available(self.pet.skin_root).items():
            self.skins.addItem(name, key)
        self.skins.setCurrentIndex(
            0 if defaults else max(0, self.skins.findData(self.pet.skin))
        )
        self.skins.blockSignals(False)
        self.preview_skin()
        self.sliders["size"].setValue(300 if defaults else self.pet.width())
        self.sliders["interval"].setValue(21 if defaults else self.pet.interval)
        for key, flag in self.flags.items():
            flag.setChecked(
                key in ("auto", "roam", "full", "bounce")
                if defaults
                else getattr(self.pet, key)
            )

    def commit(self):
        pet = self.pet
        if not pet.wear(self.skins.currentData()):
            return
        pet.interval = self.sliders["interval"].value()
        for key, flag in self.flags.items():
            setattr(pet, key, flag.isChecked())
        pet.set_size(self.sliders["size"].value())
        pet.play("idle")
        pet.reschedule()
        pet.refresh_visibility()
        self.accept()
