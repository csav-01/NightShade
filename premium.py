import ctypes as c, os, sys, time
from pathlib import Path
from PySide6.QtCore import Qt,QTimer,QPropertyAnimation
from PySide6.QtGui import QPainter,QColor,QPen,QPainterPath
from PySide6.QtWidgets import QWidget,QLabel,QPushButton,QInputDialog,QMessageBox,QColorDialog,QGraphicsOpacityEffect,QDialog,QVBoxLayout,QDialogButtonBox

def curve_adjust(x, v):
    # Piecewise linear monotone curve, fixed endpoints, neutral defaults.
    points=[0]+[max(0,min(1,base+(v.get(k,50)-50)/250)) for base,k in zip((.25,.5,.75),('Curve shadows','Curve midtones','Curve highlights'))]+[1]
    i=min(3,int(x*4)); t=x*4-i
    y=points[i]*(1-t)+points[i+1]*t
    y+=v.get('Vision 3 strength',0)/100*.35*y*(1-y)**3
    return max(0,min(1,y))

class CurveWidget(QWidget):
    def __init__(self,owner):
        super().__init__(); self.owner=owner; self.setMinimumHeight(150)
    def paintEvent(self,event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.fillRect(self.rect(),QColor('#14141b'))
        w,h=self.width()-20,self.height()-20
        p.setPen(QPen(QColor('#383843'),1))
        for i in range(5):
            p.drawLine(10,int(10+h*i/4),10+w,int(10+h*i/4)); p.drawLine(int(10+w*i/4),10,int(10+w*i/4),10+h)
        from __main__ import tone
        v=self.owner.values(); path=QPainterPath()
        for i in range(101):
            x=i/100; y=tone(x,v['Gamma']/100,v['Brightness']/100,v['Contrast']/100,v['Shadows']/100,v['mode'],v['Green intensity'],1,v)
            (path.moveTo if i==0 else path.lineTo)(10+w*x,10+h*(1-y))
        p.setPen(QPen(QColor(self.owner.prefs.get('accent','#a78bfa')),2)); p.drawPath(path)

class PremiumMixin:
    def init_premium(self):
        from dashboard import card, heading
        frame,layout=card(); layout.addWidget(heading('Tone response')); self.curve_widget=CurveWidget(self); layout.addWidget(self.curve_widget); self.pages['Enhancement'].insertWidget(2,frame)
        def button(page,label,fn):
            b=QPushButton(label); b.clicked.connect(fn); self.pages[page].insertWidget(0,b)
        button('Settings','Accent color',self.pick_accent); button('Settings','Compact / expanded',self.compact)
        button('Settings','Portable mode instructions',lambda:QMessageBox.information(self,'Portable mode','Close NightSight and launch with --portable, or create portable.flag beside main.py or NightSight.exe. Import a settings backup to migrate.'))
        button('Displays','Calibration wizard',self.calibrate)
        button('Configurations','Application profile rule',self.app_rule)
        button('Configurations','Profile shortcut',self.profile_shortcut)
        button('Hotkeys','Temporary boost shortcut (timed)',self.boost_shortcut)
        self.diag=QLabel(); self.diag.setWordWrap(True); self.pages['Diagnostics'].addWidget(self.diag); self.pages['Diagnostics'].addStretch()
        self.tabs.currentChanged.connect(self.animate_page)
        self.tray_menu.addAction('Compact controls',self.show_compact); self.tray_menu.addAction('Temporary boost (10 sec)',self.boost)
        self.tray.activated.connect(lambda reason:self.showNormal() if reason==self.tray.ActivationReason.DoubleClick else None)
        self.boost_timer=QTimer(self); self.boost_timer.setSingleShot(True); self.boost_timer.timeout.connect(self.end_boost); self.boost_snapshot=None
        self.last_app=None; self.last_cpu=time.process_time(); self.last_wall=time.monotonic()
        self.premium_timer=QTimer(self); self.premium_timer.timeout.connect(self.premium_tick); self.premium_timer.start(1000)
        self.register_keys()
    def pick_accent(self):
        color=QColorDialog.getColor(QColor(self.prefs.get('accent','#a78bfa')),self)
        if color.isValid(): self.prefs['accent']=color.name(); self.apply_theme(self.theme.currentText()); self.persist(); self.curve_widget.update()
    def compact(self):
        self.resize(480,520) if self.width()>600 else self.resize(980,820)
    def show_compact(self): self.showNormal(); self.resize(480,520)
    def animate_page(self,index):
        page=self.tabs.widget(index); effect=QGraphicsOpacityEffect(page); page.setGraphicsEffect(effect); self.anim=QPropertyAnimation(effect,b'opacity',self); self.anim.setDuration(150); self.anim.setStartValue(.55); self.anim.setEndValue(1.0); self.anim.start()
    def calibrate(self):
        d=QDialog(self); d.setWindowTitle('Display calibration'); l=QVBoxLayout(d); l.addWidget(QLabel('Adjust your monitor OSD until adjacent patches are distinguishable.\nRestore NightSight first for a neutral baseline.'))
        for levels in ((0,4,8,16,24,32),(220,230,240,248,252,255)):
            from PySide6.QtWidgets import QHBoxLayout
            row=QHBoxLayout(); l.addLayout(row)
            for n in levels:
                a=QLabel(str(n)); a.setAlignment(Qt.AlignmentFlag.AlignCenter); a.setMinimumSize(45,65); a.setStyleSheet(f'background:rgb({n},{n},{n});color:{"white" if n<100 else "black"}'); row.addWidget(a)
        b=QPushButton('Restore all displays'); b.clicked.connect(self.restore_all); l.addWidget(b); b=QPushButton('Done'); b.clicked.connect(d.accept); l.addWidget(b); d.exec()
    def app_rule(self):
        n=self.profile.currentText()
        if n not in self.profiles: return
        value,ok=QInputDialog.getText(self,'Application rule','Executable filename (e.g. notepad.exe). Empty removes rule:',text=self.meta.get(n,{}).get('application',''))
        if ok: self.meta.setdefault(n,{})['application']=value.strip().lower(); self.persist()
    def profile_shortcut(self):
        n=self.profile.currentText()
        if n not in self.profiles:return
        self.all_bindings()
        identifier = next((i for i, name in self.profile_ids.items() if name == n), None)
        self.edit_shortcut(self.meta.setdefault(n, {}), 'shortcut', identifier)

    def boost_shortcut(self):
        self.edit_shortcut(self.prefs, 'boost_shortcut', 3)

    def edit_shortcut(self, store, key, identifier):
        from hotkeys import Recorder, parse_key
        from PySide6.QtWidgets import QDialogButtonBox, QHBoxLayout

        self.recording_keys = True
        try:
            self.hotkeys.stop()
            dialog = QDialog(self)
            dialog.setWindowTitle("Record shortcut")
            layout = QVBoxLayout(dialog)
            layout.addWidget(QLabel("Click the field, then press a key or Mouse 2–5. Double-click to record Mouse 1."))
            row = QHBoxLayout()
            editor = Recorder(store.get(key, ""))
            editor.setAccessibleName("Shortcut")
            row.addWidget(editor, 1)
            clear = QPushButton("Clear")
            clear.clicked.connect(lambda: editor.set_binding(""))
            row.addWidget(clear)
            layout.addLayout(row)
            error = QLabel()
            layout.addWidget(error)

            def accept():
                if editor.binding:
                    try:
                        existing = {parse_key(binding) for i, binding in self.all_bindings() if i != identifier}
                        if parse_key(editor.binding) in existing:
                            error.setText("That shortcut is already assigned.")
                            return
                    except (ValueError, KeyError):
                        error.setText("Choose a supported shortcut.")
                        return
                dialog.accept()

            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
            buttons.accepted.connect(accept)
            buttons.rejected.connect(dialog.reject)
            layout.addWidget(buttons)
            if dialog.exec():
                previous = store.get(key)
                store[key] = editor.binding
                if not self.persist():
                    if previous is None:
                        store.pop(key, None)
                    else:
                        store[key] = previous
        finally:
            self.recording_keys = False
            self.retry_hotkeys()

    def all_bindings(self):
        result=list(enumerate(self.keys,1)); self.profile_ids={}
        for index, setting in ((3, 'boost_shortcut'), (4, 'next_configuration_shortcut'),
                               (5, 'previous_configuration_shortcut')):
            if self.prefs.get(setting):
                result.append((index, self.prefs[setting]))
        for i,n in enumerate(sorted(self.profiles),10):
            k=self.meta.get(n,{}).get('shortcut')
            if k: result.append((i,k)); self.profile_ids[i]=n
        return result
    def extra_hotkey(self,i):
        if i==3 and hasattr(self,'boost_timer'): self.boost()
        elif i in self.profile_ids: self.quick_load(self.profile_ids[i])
    def boost(self):
        if not self.active or self.boost_snapshot is not None:return
        self.boost_snapshot=(self.current,self.extra['Vision 3 strength']); self.extra_widgets['Vision 3 strength'].setValue(100); self.boost_timer.start(10000)
    def end_boost(self):
        if self.boost_snapshot is None:return
        n,v=self.boost_snapshot; self.boost_snapshot=None
        if self.current==n:self.extra_widgets['Vision 3 strength'].setValue(v)
        elif n in self.monitor_settings:self.monitor_settings[n]['Vision 3 strength']=v
    def foreground_exe(self):
        from ctypes import wintypes as w
        u=c.WinDLL('user32'); k=c.WinDLL('kernel32'); u.GetForegroundWindow.restype=w.HWND; pid=w.DWORD(); u.GetWindowThreadProcessId.argtypes=[w.HWND,c.POINTER(w.DWORD)]; u.GetWindowThreadProcessId(u.GetForegroundWindow(),c.byref(pid)); k.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD]; k.OpenProcess.restype=w.HANDLE; handle=k.OpenProcess(0x1000,False,pid.value)
        if not handle:return ''
        try:
            buf=c.create_unicode_buffer(32768); size=w.DWORD(len(buf)); k.QueryFullProcessImageNameW.argtypes=[w.HANDLE,w.DWORD,w.LPWSTR,c.POINTER(w.DWORD)]; return Path(buf.value).name.lower() if k.QueryFullProcessImageNameW(handle,0,buf,c.byref(size)) else ''
        finally: k.CloseHandle.argtypes=[w.HANDLE]; k.CloseHandle(handle)
    def premium_tick(self):
        now=time.monotonic(); cpu=time.process_time(); pct=100*(cpu-self.last_cpu)/max(.001,now-self.last_wall); self.last_cpu=cpu; self.last_wall=now
        self.diag.setText(f'Process CPU (one core basis): {pct:.1f}%\nBackend: {self.backend_name}\nActive displays: {sum(d.dirty for d in self.engines.values())}\nShortcut events: {self.last_hits}\nSettings: {"Portable" if "--portable" in sys.argv else "Default or marker-selected"}')
        if not any(m.get('application') for m in self.meta.values()):return
        exe=self.foreground_exe()
        if exe==self.last_app:return
        self.last_app=exe
        for n,m in self.meta.items():
            if exe and m.get('application')==exe and n in self.profiles and n!=self.loaded_profile:
                self.quick_load(n); break
