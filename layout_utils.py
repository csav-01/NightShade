from PySide6.QtWidgets import QWidget,QVBoxLayout,QScrollArea,QFrame,QApplication,QSizePolicy,QSlider,QComboBox,QLabel
from PySide6.QtCore import Qt

def scroll_layout(window, width=560, height=760):
    outer=QVBoxLayout(window); outer.setContentsMargins(0,0,0,0)
    area=QScrollArea(window); area.setWidgetResizable(True); area.setFrameShape(QFrame.Shape.NoFrame)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    content=QWidget(); layout=QVBoxLayout(content); area.setWidget(content); outer.addWidget(area)
    screen=window.parentWidget().screen() if window.parentWidget() else QApplication.primaryScreen()
    if screen:
        rect=screen.availableGeometry(); window.resize(min(width,max(200,rect.width()-40)),min(height,max(200,rect.height()-90)))
    else: window.resize(width,height)
    window.setMinimumSize(240,180)
    return layout,outer

class WheelSlider(QSlider):
    def wheelEvent(self,event): event.ignore()

class WheelCombo(QComboBox):
    def wheelEvent(self,event): event.ignore()

def wrapped_label(text):
    label=QLabel(text); label.setWordWrap(True); label.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred); return label
