"""Standalone display controls for shadows, haze, and bright highlights."""
import atexit
import sys

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFormLayout, QLabel, QPushButton, QSlider, QVBoxLayout, QWidget,
)

from main import CONFIG, Display, displays
from shadow_tone import display_tone


class ShadowDisplay(Display):
    @staticmethod
    def tone_curve(level, gamma, brightness, contrast, shadow, mode, tint, channel, controls):
        return display_tone(level, *controls)


class ShadowControls(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Shadow Controls")
        self.resize(580, 300)
        self.display = ShadowDisplay()
        atexit.register(self.display.restore)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(90)
        self.timer.timeout.connect(self.apply_curve)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)
        self.monitor = QComboBox()
        for label, name in displays():
            self.monitor.addItem(label, name)
            if label.endswith("Primary"):
                self.monitor.setCurrentIndex(self.monitor.count() - 1)
        form.addRow("Display", self.monitor)

        self.controls = []
        for title, initial, tip in [
            ("Shadow lift", 45, "Brighten dark detail below the midtones."),
            ("Reduce haze", 30, "Deepen low midtones where the image looks washed out."),
            ("Reduce lamp glare", 0, "Reduce the brightest tones, including bright HUD elements."),
        ]:
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setAccessibleName(title)
            slider.setToolTip(tip)
            slider.setRange(0, 100)
            slider.setValue(initial)
            slider.valueChanged.connect(self.schedule)
            self.controls.append(slider)
            form.addRow(title, slider)

        self.toggle = QPushButton("Enable")
        self.toggle.setEnabled(self.monitor.count() > 0)
        self.toggle.clicked.connect(self.toggle_curve)
        layout.addWidget(self.toggle)
        self.status = QLabel("Standby" if self.monitor.count() else "No displays detected.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

    def schedule(self):
        if self.display.dirty:
            self.timer.start()

    def apply_curve(self):
        values = tuple(slider.value() / 100 for slider in self.controls)
        applied = self.display.apply(1, 0, 1, 0, "", controls=values)
        if applied:
            self.status.setText(self.display.detail)
        else:
            reason = self.display.detail
            restored = self.restore()
            self.status.setText(reason + (" • Original display restored." if restored else " • Restore failed."))

    def toggle_curve(self):
        if self.display.dirty:
            if self.restore():
                self.status.setText("Original display restored.")
            return
        try:
            self.display.open(self.monitor.currentData())
        except RuntimeError as error:
            self.status.setText(str(error))
            return
        self.monitor.setEnabled(False)
        self.toggle.setText("Restore original display")
        self.apply_curve()

    def restore(self):
        self.timer.stop()
        if not self.display.restore():
            self.status.setText("Restore failed. Click Restore original display to retry.")
            return False
        self.monitor.setEnabled(True)
        self.toggle.setText("Enable")
        return True

    def closeEvent(self, event):
        event.setAccepted(self.restore())


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    # Share the existing display-engine lock if the NightSight settings directory exists.
    from PySide6.QtCore import QLockFile
    from PySide6.QtWidgets import QMessageBox
    lock = QLockFile(str(CONFIG.parent / "instance.lock"))
    lock.setStaleLockTime(0)
    if CONFIG.parent.exists() and not lock.tryLock(0):
        QMessageBox.warning(None, "Shadow Controls", "Close NightSight or the other Shadow Controls window before continuing.")
        sys.exit(1)
    window = ShadowControls()
    app.aboutToQuit.connect(window.restore)
    window.show()
    sys.exit(app.exec())

