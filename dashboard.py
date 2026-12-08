"""Presentation-only widgets; no display or keyboard API calls."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (QWidget,QFrame,QHBoxLayout,QVBoxLayout,QLabel,QPushButton,QStackedWidget,QButtonGroup,QStyle,QToolButton)

class Sidebar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.buttons=[]; self.names=[]; self.compact_mode=None
        row=QHBoxLayout(self); row.setContentsMargins(0,0,0,0); row.setSpacing(14)
        self.rail=QFrame(); self.rail.setObjectName('rail'); self.rail.setFixedWidth(180)
        self.nav=QVBoxLayout(self.rail); self.nav.setContentsMargins(10,14,10,12); self.nav.setSpacing(5)
        label=QLabel('WORKSPACE'); label.setObjectName('muted'); self.nav.addWidget(label)
        self.group=QButtonGroup(self); self.group.setExclusive(True)
        self.stack=QStackedWidget(); self.currentChanged=self.stack.currentChanged
        row.addWidget(self.rail); row.addWidget(self.stack,1)
        self.footer=QLabel('OWL EYE EDITION'); self.footer.setObjectName('muted')
        self.nav.addStretch(); self.nav.addWidget(self.footer)
        self.stack.currentChanged.connect(self.sync)
    def addTab(self,page,name):
        i=self.stack.addWidget(page); self.names.append(name)
        icons=['◉','▤','▣','⌨','⚙','▥','ⓘ']
        b=QPushButton(f'{icons[i]}   {name}'); b.setObjectName('navButton'); b.setCheckable(True); b.setToolTip(name)
        self.group.addButton(b,i); self.buttons.append(b); self.nav.insertWidget(i+1,b); b.clicked.connect(lambda checked=False,i=i:self.stack.setCurrentIndex(i)); self.sync(self.stack.currentIndex()); return i
    def sync(self,i):
        if 0<=i<len(self.buttons): self.buttons[i].setChecked(True)
    def widget(self,i): return self.stack.widget(i)
    def set_compact(self,compact):
        if self.compact_mode == compact: return
        self.compact_mode=compact
        self.rail.setFixedWidth(54 if compact else 180)
        self.footer.setVisible(not compact)
        self.nav.itemAt(0).widget().setVisible(not compact)
        for b,name in zip(self.buttons,self.names): b.setText(b.text().split()[0] if compact else f'{b.text().split()[0]}   {name}')

def card():
    frame=QFrame(); frame.setObjectName('card'); layout=QVBoxLayout(frame); layout.setContentsMargins(14,12,14,12); layout.setSpacing(10); return frame,layout

def heading(text):
    label=QLabel(text); label.setObjectName('sectionTitle'); return label

def stylesheet(bg,fg,panel,accent):
    border='#30303b' if bg!='#eeeeee' else '#c7c7d0'
    muted='#a0a0b1' if bg!='#eeeeee' else '#56566a'
    return f'''QWidget {{background:{bg};color:{fg};font-size:13px;font-family:"Segoe UI";}}
    QFrame#rail,QFrame#card {{background:{panel};border:1px solid {border};border-radius:12px;}}
    QFrame#rail QLabel,QFrame#card QLabel {{background:transparent;}}
    QLabel#muted {{color:{muted};font-size:11px;font-weight:600;}}
    QLabel#sectionTitle {{font-size:19px;font-weight:650;}}
    QPushButton,QToolButton,QComboBox,QSpinBox,QLineEdit {{background:{panel};border:1px solid {border};border-radius:7px;padding:6px 9px;}}
    QPushButton:hover,QToolButton:hover,QComboBox:hover,QSpinBox:hover {{border-color:{accent};}}
    QPushButton:disabled,QToolButton:disabled,QSpinBox:disabled {{color:{muted};}}
    QPushButton#navButton {{text-align:left;border:1px solid transparent;padding:11px 8px;font-weight:600;}}
    QPushButton#navButton:checked {{background:{bg};border-left:3px solid {accent};color:{accent};}}
    QPushButton#primary {{background:{accent};color:#101018;font-weight:700;}}
    QSlider::groove:horizontal {{height:5px;background:{border};border-radius:2px;}}
    QSlider::sub-page:horizontal {{background:{accent};border-radius:2px;}}
    QSlider::handle:horizontal {{background:{accent};width:14px;margin:-5px 0;border-radius:7px;}}
    QScrollArea {{border:0;}} QScrollBar:vertical {{background:{bg};width:9px;}} QScrollBar::handle:vertical {{background:{border};min-height:24px;border-radius:4px;}} QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {{height:0;}}
    QGroupBox {{border:1px solid {border};border-radius:8px;margin-top:12px;padding-top:10px;}} QGroupBox::title {{subcontrol-origin:margin;left:10px;}}
    '''
