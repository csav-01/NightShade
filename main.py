import logging, sys, ctypes as c, json, atexit, shutil, time, os, base64
from PySide6.QtCore import QLockFile, QByteArray
from dashboard import Sidebar, card, heading, stylesheet
from premium import PremiumMixin, CurveWidget, curve_adjust
from PySide6.QtWidgets import QSpinBox, QGroupBox, QToolButton, QScrollArea, QFrame
from ctypes import wintypes as w
from pathlib import Path
from PySide6.QtGui import QImage,QPixmap,QKeySequence,QIcon
from PySide6.QtCore import Qt, QTimer, QAbstractNativeEventFilter
from PySide6.QtWidgets import (QApplication,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QSlider,QComboBox,QPushButton,QSystemTrayIcon,QMenu,QStyle,QMessageBox,QInputDialog,QLineEdit,QCheckBox,QDialog,QKeySequenceEdit,QDialogButtonBox,QFormLayout,QFileDialog,QSizePolicy)

from hotkeys import key_label
from ll_sight import MODE as LL_SIGHT, shadow_gain
from shadow_tone import display_tone
from layout_utils import scroll_layout, WheelSlider, WheelCombo, wrapped_label

gdi=c.WinDLL('gdi32',use_last_error=True); user=c.WinDLL('user32',use_last_error=True)
Ramp=(c.c_ushort*256)*3
gdi.CreateDCW.argtypes=[w.LPCWSTR,w.LPCWSTR,w.LPCWSTR,c.c_void_p]; gdi.CreateDCW.restype=w.HDC
for fn in (gdi.GetDeviceGammaRamp,gdi.SetDeviceGammaRamp):
    fn.argtypes=[w.HDC,c.c_void_p]; fn.restype=w.BOOL
gdi.DeleteDC.argtypes=[w.HDC]; gdi.DeleteDC.restype=w.BOOL
user.RegisterHotKey.argtypes=[w.HWND,c.c_int,w.UINT,w.UINT]; user.RegisterHotKey.restype=w.BOOL
user.UnregisterHotKey.argtypes=[w.HWND,c.c_int]
CONFIG=Path.home()/ 'AppData/Local/NightSight/settings.json'
CONFIG=CONFIG.with_name("settings_v110.json")
if '--portable' in sys.argv or (Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent/'portable.flag').exists():
    CONFIG=Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent/'data'/'settings_v110.json'
def initialize_storage():
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=CONFIG.parent / "diagnostics.log", level=logging.INFO,
                        format="%(asctime)s %(message)s")

class Device(c.Structure):
    _fields_=[('cb',w.DWORD),('DeviceName',w.WCHAR*32),('DeviceString',w.WCHAR*128),('StateFlags',w.DWORD),('DeviceID',w.WCHAR*128),('DeviceKey',w.WCHAR*128)]
user.EnumDisplayDevicesW.argtypes=[w.LPCWSTR,w.DWORD,c.POINTER(Device),w.DWORD]
user.EnumDisplayDevicesW.restype=w.BOOL
ADAPTERS={}
def displays():
    from monitors import enumerate_monitors
    result=[]; ADAPTERS.clear()
    for name,x,y,width,height,primary in enumerate_monitors(user):
        m=Device(); m.cb=c.sizeof(m)
        friendly=m.DeviceString if user.EnumDisplayDevicesW(name,0,c.byref(m),0) else 'Monitor'
        label=f'{name} | {friendly} | {width}x{height} @ ({x}, {y})'+(' | Primary' if primary else '')
        ADAPTERS[name]=('GDI desktop source',label)
        logging.info('Desktop monitor: %s',label)
        result.append((label,name))
    return result
DEFAULTS={'Gamma':150,'Brightness':0,'Contrast':100,'Shadows':30,'Green intensity':15,'Shadow recovery':65,'Black protection':85,'Midtone protection':75,'Highlight protection':90,'Contrast recovery':20}
EXTRA=list(DEFAULTS)[5:]
NEW={'Master intensity':100,'Clarity intensity':100,'Color protection':0}
NEW.update({'Curve shadows':50,'Curve midtones':50,'Curve highlights':50,'Vision 3 strength':0})
DEFAULTS.update(NEW)
def clarity(x,controls):
    recovery,black,mid,high,contrast=[controls.get(k,DEFAULTS[k])/100 for k in EXTRA]
    # Smooth toe, selective lift, and contrast recovery. No additive black offset.
    toe=0.025+0.16*black
    t=min(1,x/toe); gate=t*t*(3-2*t)
    lift=0.95*recovery*x*(1-x)**(2+4*mid)*gate*(1-high*x)
    return max(0,min(1,x+lift-0.12*contrast*x*(1-x)*(1-2*x)))
def tone(x,gamma,brightness,contrast,shadow,mode,tint,ch,controls=None):
    ll_shadows = (controls or {}).get("ll_shadow_values")
    if ll_shadows is not None and controls.get("ll_shadow_only"):
        return display_tone(x, *ll_shadows)
    if mode=='Clear Vision':
        y=x+(clarity(x,controls or {})-x)*(controls or {}).get('Clarity intensity',100)/100
    else:
        y=x**(1/gamma); y+=shadow*y*(1-y)**2
        y=(y-.5)*contrast+.5+brightness*y*(1-y)
        if (controls or {}).get('clarity_layer',False):
            y=max(0,min(1,y)); y+=(clarity(y,controls)-y)*controls.get('Clarity intensity',100)/100
    y=curve_adjust(max(0,min(1,y)), controls or {})
    if mode == 'Green tint' and ll_shadows is not None:
        y = display_tone(y, *ll_shadows)
        ll_shadows = None
    gain=1-tint/100 if mode=='Green tint' and ch!=1 else 1
    if mode == LL_SIGHT:
        gain = shadow_gain(y, ch, (controls or {}).get("ll_cool_tint", 100) / 100)
    gain=1+(gain-1)*(1-(controls or {}).get("Color protection",0)/100)
    result = x + (max(0,min(1,y))*gain - x) * (controls or {}).get("Master intensity",100)/100
    return display_tone(result, *ll_shadows) if ll_shadows is not None else result

def atomic_json(path,data):
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(data,indent=2),encoding='utf-8'); tmp.replace(path)

def validate_profile(data):
    if not isinstance(data,dict): raise ValueError('Expected settings object')
    if data.get('mode') not in ('Custom','Gamma boost','Shadow boost','Green tint','Clear Vision',LL_SIGHT): raise ValueError('Invalid mode')
    limits={'Gamma':(100,250),'Brightness':(0,50),'Contrast':(80,120),'Shadows':(0,100),'Green intensity':(0,40),**{k:(0,100) for k in EXTRA+list(NEW)}}
    result={'mode':data['mode'],'clarity_layer':data.get('clarity_layer',False)}
    if type(result['clarity_layer']) is not bool: raise ValueError('Invalid clarity toggle')
    for k,(lo,hi) in limits.items():
        v=data.get(k,DEFAULTS[k])
        if type(v) is not int or not lo<=v<=hi: raise ValueError('Invalid '+k)
        result[k]=v
    return result

class Display:
    tone_curve = staticmethod(tone)
    def __init__(self): self.dc=None; self.original=None; self.dirty=False; self.detail=""; self.accepted=None; self.readback=False
    def open(self,name):
        if not self.restore(): raise RuntimeError('Could not restore previous monitor')
        if self.dc: gdi.DeleteDC(self.dc)
        self.dc=gdi.CreateDCW(None,name,None,None); self.original=None; self.name=name
        if self.dc:
            logging.info("Explicit display DC: %s handle=%s",name,self.dc)
        logging.info('Opening %s (%s)',name,ADAPTERS.get(name))
        if not self.dc: raise RuntimeError('Cannot open monitor')
        ramp=Ramp()
        if not gdi.GetDeviceGammaRamp(self.dc,c.byref(ramp)): raise RuntimeError('Gamma ramps unavailable on this monitor')
        self.original=ramp
    def refresh_dc(self):
        dc=gdi.CreateDCW(None,self.name,None,None)
        if not dc: return False
        if self.dc: gdi.DeleteDC(self.dc)
        self.dc=dc; return True
    def restore(self):
        if not self.dirty: return True
        if not self.refresh_dc(): return False
        if not gdi.SetDeviceGammaRamp(self.dc, c.byref(self.original)):
            logging.warning("Driver rejected restoration on %s", self.name)
            return False
        actual = Ramp()
        if not gdi.GetDeviceGammaRamp(self.dc, c.byref(actual)):
            logging.warning("Cannot verify display restoration on %s", self.name)
            return False
        delta = max(abs(actual[ch][i] - self.original[ch][i])
                    for ch in range(3) for i in range(256))
        if delta > 128:
            logging.warning("Restored ramp differs from original on %s by %d", self.name, delta)
            return False
        self.dirty = False
        self.accepted = None
        self.readback = False
        return True
    def apply(self,gamma,brightness,contrast,shadow,mode,tint=15,controls=None):
        from routing import watch_other_displays, changed_displays, close_watch
        if not self.refresh_dc(): self.detail="Cannot reopen selected display"; return False
        watchers=watch_other_displays(user,gdi,Ramp,self.name)
        try:
            ok=self._apply(gamma,brightness,contrast,shadow,mode,tint,controls)
            changed=changed_displays(gdi,Ramp,watchers)
            if changed:
                self.restore()
                for name,dc,before in watchers:
                    if name in changed: gdi.SetDeviceGammaRamp(dc,c.byref(before))
                self.detail="Unsafe gamma routing: other display changed: "+", ".join(changed)
                logging.error(self.detail); return False
            return ok
        finally: close_watch(gdi,watchers)
    def _apply(self,gamma,brightness,contrast,shadow,mode,tint=15,controls=None):
        if self.original is None: return False
        for strength in (1.0,0.5,0.25,0.125,0.0625):
            ramp=Ramp(); gains=(1-tint/100,1,1-tint/100) if mode=='Green tint' else (1,1,1)
            for ch in range(3):
                last=0
                for i in range(256):
                    x=i/255; y=self.tone_curve(x,gamma,brightness,contrast,shadow,mode,tint,ch,controls); y=x+(y-x)*strength
                    pos=y*255; j=int(pos); k=min(255,j+1)
                    v=round(self.original[ch][j]*(1-(pos-j))+self.original[ch][k]*(pos-j))
                    v=max(last,min(65535,v)); ramp[ch][i]=v; last=v
            self.dirty=True
            if gdi.SetDeviceGammaRamp(self.dc,c.byref(ramp)):
                actual=Ramp(); self.readback=bool(gdi.GetDeviceGammaRamp(self.dc,c.byref(actual))); self.accepted=actual if self.readback else ramp
                if self.readback:
                    requested_delta=max(abs(ramp[ch][i]-self.original[ch][i]) for ch in range(3) for i in range(256))
                    actual_delta=max(abs(actual[ch][i]-self.original[ch][i]) for ch in range(3) for i in range(256))
                    if requested_delta>512 and actual_delta<128:
                        logging.warning('Driver reported success but ramp remained effectively unchanged at %s',strength)
                        continue
                logging.info("Gamma accepted strength %s",strength); self.detail=f'Windows accepted {strength:.0%} of requested adjustment'; return True
        logging.warning('Gamma rejected at all strengths'); self.detail='All adjustment strengths rejected by Windows/driver'; return False
    def probe(self):
        if self.original is None: return 'No readable gamma ramp'
        if not self.restore(): return 'Restore failed; test cancelled'
        self.dirty=True
        ok=bool(gdi.SetDeviceGammaRamp(self.dc,c.byref(self.original)))
        if ok: self.dirty=False; self.accepted=None; self.readback=False
        return 'Original ramp accepted' if ok else 'Original ramp rejected; legacy API may be blocked'
class Hotkeys(QAbstractNativeEventFilter):
    def __init__(self,window): super().__init__(); self.window=window
    def nativeEventFilter(self,eventType,message):
        if bytes(eventType) in (b'windows_generic_MSG',b'windows_dispatcher_MSG'):
            msg=w.MSG.from_address(int(message))
            if msg.message==0x312:
                if msg.wParam in (1,2):
                    QTimer.singleShot(0,lambda i=int(msg.wParam):self.window.hotkey_hit(i)); return True,0
        return False,0
class Window(PremiumMixin, QWidget):
    def __init__(self):
        super().__init__(); self.setWindowTitle('NightSight 1.1.1'); self.resize(560,760); self.display=Display(); atexit.register(self.display.restore); self.active=False; self.engines={}; self.profiles={}; self.monitor_settings={}; self.current=None; self.loading=False; self.keys=["Home","Ctrl+Alt+F9"]; self.loaded_profile=None; self.resume_monitors=set(); self.history=[]; self.future=[]; self.replaying=False; self.ready=False; self.prefs={}; self.meta={}; self.testing=False; self.last_hits=0
        self.setStyleSheet('QWidget{background:#101217;color:#e8edf5;font-size:14px} QPushButton,QComboBox{background:#222936;border:1px solid #394557;border-radius:6px;padding:9px} QPushButton:hover{background:#34465c} QSlider::groove:horizontal{height:6px;background:#303947;border-radius:3px} QSlider::handle:horizontal{background:#a78bfa;width:16px;margin:-5px 0;border-radius:8px}')
        outer=QVBoxLayout(self); outer.setContentsMargins(18,18,18,18); outer.setSpacing(12)
        self.resize(980,820); self.setMinimumSize(420,360)
        self.setWindowIcon(QIcon(str(Path(__file__).with_name('NightSight.ico'))))
        header=QHBoxLayout(); logo=QLabel(); logo.setPixmap(self.windowIcon().pixmap(44,44)); header.addWidget(logo); brand=QVBoxLayout(); brand.addWidget(heading('NIGHTSIGHT')); subtitle=QLabel('OWL EYE EDITION  /  1.1.1'); subtitle.setObjectName('muted'); brand.addWidget(subtitle); header.addLayout(brand); header.addStretch(); compact=QPushButton('Compact / expanded'); compact.clicked.connect(self.compact); header.addWidget(compact); outer.addLayout(header)
        self.monitor=WheelCombo(); [self.monitor.addItem(label,name) for label,name in displays()]; outer.addWidget(self.monitor)
        self.tabs=Sidebar(); outer.addWidget(self.tabs,1); self.pages={}; self.anchors={}
        for name in ('Enhancement','Configurations','Displays','Hotkeys','Settings','Diagnostics','About'):
            area=QScrollArea(); area.setWidgetResizable(True); area.setFrameShape(QFrame.Shape.NoFrame)
            page=QWidget(); layout=QVBoxLayout(page); layout.setContentsMargins(4,4,10,4); layout.setSpacing(10); area.setWidget(page); self.tabs.addTab(area,name); self.pages[name]=layout
            if name!='Enhancement': layout.addWidget(heading(name))
        l=self.pages['Enhancement']; l.addWidget(heading('Enhancement')); self.mode=WheelCombo(); self.mode.addItems(['Custom','Gamma boost','Shadow boost','Green tint','Clear Vision',LL_SIGHT]); l.addWidget(self.mode)
        identify=QPushButton('Identify selected display'); identify.clicked.connect(self.identify_display); self.pages['Displays'].addWidget(identify)
        refresh=QPushButton('Refresh displays'); refresh.clicked.connect(self.refresh_displays); self.pages['Displays'].addWidget(refresh)
        self.topology=tuple(self.monitor.itemData(i) for i in range(self.monitor.count()))
        adjustments,l=card(); self.pages['Enhancement'].addWidget(adjustments); l.addWidget(heading('Display adjustments')); self.sliders={}; self.extra_widgets={}
        for name,lo,hi,default in [('Gamma',100,250,150),('Brightness',0,50,0),('Contrast',80,120,100),('Shadows',0,100,30),('Green intensity',0,40,15)]:
            s=WheelSlider(Qt.Orientation.Horizontal); s.setRange(lo,hi); s.setValue(default); self.numeric(l,s,default,name); self.sliders[name]=s; s.valueChanged.connect(self.schedule)
        self.layer=QCheckBox('Combine with Clear Vision 3.0'); l.addWidget(self.layer); self.layer.toggled.connect(self.schedule)
        self.clarity_button=QPushButton('Clear Vision 3.0 controls'); self.clarity_button.clicked.connect(self.clarity_settings); l.addWidget(self.clarity_button)
        self.extra={k:DEFAULTS[k] for k in EXTRA+list(NEW)}
        advanced=QGroupBox('Advanced tone controls'); advanced.setCheckable(True); advanced.setChecked(False); body=QWidget(); advanced_layout=QVBoxLayout(body); group_layout=QVBoxLayout(advanced); group_layout.addWidget(body); body.hide(); advanced.toggled.connect(body.setVisible); l.addWidget(advanced)
        for k in NEW:
            self.add_extra_control(advanced_layout,k)
        self.preview=QLabel(); self.preview.setScaledContents(True); self.preview.setMinimumSize(1,72); self.preview.setMaximumHeight(72); l.addWidget(self.preview)
        self.preview_label=QLabel('Requested preview'); l.addWidget(self.preview_label)
        self.level=WheelCombo(); self.level.addItems(['Custom','Low','Medium','High']); l.addWidget(self.level); self.level.currentTextChanged.connect(self.level_changed)
        l.addStretch(); l=self.pages['Configurations']; config_heading=QLabel('Configurations'); l.addWidget(config_heading); self.anchors['Configurations']=config_heading
        self.profile=WheelCombo(); l.addWidget(self.profile)
        self.profile_status=wrapped_label('No configuration loaded'); l.addWidget(self.profile_status)
        for actions in [[('New',self.new_profile),('Save',self.save_profile),('Save As',self.save_as)], [('Load',self.load_profile),('Rename',self.rename_profile),('Delete',self.delete_profile)], [('Import',self.import_profile),('Export',self.export_profile),('Reset',self.reset_values)]]:
            row=QHBoxLayout()
            for label,fn in actions:
                b=QPushButton(label); b.clicked.connect(fn); row.addWidget(b)
            l.addLayout(row)
        l.addStretch()
        l=self.pages['Settings']; tools=QGroupBox('Advanced tools'); tools.setCheckable(True); tools.setChecked(False); tool_body=QWidget(); tool_layout=QVBoxLayout(tool_body); self.add_tools(tool_layout); tool_outer=QVBoxLayout(tools); tool_outer.addWidget(tool_body); tool_body.hide(); tools.toggled.connect(tool_body.setVisible); l.addWidget(tools); l.addStretch()
        for name,actions in [('Displays',[('Test display compatibility',self.probe),('Hardware / grayscale',self.hardware)]),('Hotkeys',[('Record shortcuts',self.hotkey_settings),('Test hotkeys',self.test_hotkeys)]),('Settings',[('Minimize to tray',self.hide)])]:
            for label,fn in actions:
                b=QPushButton(label); b.clicked.connect(fn); self.pages[name].addWidget(b)
        self.pages['Hotkeys'].addWidget(self.test_label)
        self.pages['Enhancement'].insertWidget(0,self.clip_label)
        self.pages['About'].addWidget(wrapped_label('NightSight 1.1.1 | Windows display enhancement. Uses native GDI gamma ramps and Win32 hotkeys. AMD, NVIDIA and Intel support depends on driver behavior. SDR recommended. No game injection.'))
        self.pages['About'].addStretch()
        self.status=wrapped_label('Disabled'); outer.addWidget(self.status); self.engine_status=QLabel('Engine inactive'); self.engine_status.setObjectName('muted'); self.shortcut_status=QLabel(''); self.shortcut_status.setObjectName('muted'); statusrow=QHBoxLayout(); statusrow.addWidget(self.engine_status); statusrow.addStretch(); statusrow.addWidget(self.shortcut_status); outer.addLayout(statusrow)
        row=QHBoxLayout(); self.button=QPushButton('Enable selected'); self.button.setObjectName('primary'); self.button.clicked.connect(self.toggle); row.addWidget(self.button); reset=QPushButton('Restore display'); reset.clicked.connect(self.reset); row.addWidget(reset); outer.addLayout(row)
        self.timer=QTimer(self); self.timer.setSingleShot(True); self.timer.timeout.connect(self.apply)
        self.mode.currentTextChanged.connect(self.preset); self.monitor.currentIndexChanged.connect(self.change_monitor)
        self.tray=QSystemTrayIcon(self.windowIcon(),self); menu=QMenu(); menu.addAction('Show',self.showNormal); menu.addAction('Toggle',self.toggle_all); menu.addAction('Restore all',self.restore_all); menu.addAction('Exit',self.close); self.tray.setContextMenu(menu); self.tray.show()
        from native_hotkeys import NativeHotkeys
        from polling_hotkeys import PollingHotkeys
        self.backends={"Standard":NativeHotkeys,"Key-state polling":PollingHotkeys}
        self.backend_name="Standard"
        self.hotkeys=NativeHotkeys(); self.recording_keys=False; self.recovery_attempts=0; self.hotkey_timer=QTimer(self); self.hotkey_timer.timeout.connect(self.poll_hotkeys); self.hotkey_timer.start(25); self.key_label=wrapped_label(''); self.pages['Hotkeys'].addWidget(self.key_label); self.health_label=wrapped_label(''); self.pages['Hotkeys'].addWidget(self.health_label); retry=QPushButton('Retry shortcut registration'); retry.clicked.connect(self.retry_hotkeys); self.pages['Hotkeys'].addWidget(retry); self.pages['Hotkeys'].addStretch(); self.pages['Displays'].addStretch()
        try:
            data=json.loads((CONFIG if CONFIG.exists() else next((CONFIG.with_name(n) for n in ('settings_v102.json','settings_v101.json','settings_v100.json','settings_v095.json','settings_v094.json','settings_v093.json','settings_v092.json','settings_v091.json','settings_v09.json','settings_v08.json','settings_v07.json','settings_v06.json','settings_v05.json') if CONFIG.with_name(n).exists()),CONFIG)).read_text()); self.profiles={n:validate_profile(v) for n,v in data.get('profiles',{}).items()}; self.monitor_settings=data.get('monitors',{}); self.keys=data.get('keys',self.keys); self.loaded_profile=data.get('selected_profile'); self.prefs=data.get('prefs',{}); self.meta=data.get('meta',{}); self.keys=self.keys if len(self.keys)==2 else ["Home","Ctrl+Alt+F9"]
        except (OSError,ValueError,TypeError): pass
        self.backend_combo=QComboBox(); self.backend_combo.addItems(list(self.backends)); self.backend_combo.setCurrentText(self.prefs.get("hotkey_backend","Standard")); self.pages["Hotkeys"].insertWidget(0,self.backend_combo); self.pages["Hotkeys"].insertWidget(0,QLabel("Hotkey backend")); self.backend_combo.currentTextChanged.connect(self.change_backend)
        self.change_backend(self.backend_combo.currentText(), save=False)
        self.refresh_profiles(self.loaded_profile); self.register_keys(); self.change_monitor(); self.update_preview()
        self.ready=True; self.clip_label.setText(self.clipping()); self.history=[self.values()]; self.autosave.setChecked(self.prefs.get('autosave',False)); self.theme.setCurrentText(self.prefs.get('theme','True black')); self.apply_theme(self.theme.currentText())
        if self.prefs.get('geometry'): self.restoreGeometry(QByteArray.fromBase64(self.prefs['geometry'].encode()))
        if not self.prefs.get("dashboard_seen"): self.resize(980,820); self.prefs["dashboard_seen"]=True
        self.save_timer=QTimer(self); self.save_timer.setSingleShot(True); self.save_timer.timeout.connect(self.auto_save)
        self.tray_menu=menu; menu.aboutToShow.connect(self.quick_menu)
        self.topology_timer=QTimer(self); self.topology_timer.timeout.connect(self.check_topology); self.topology_timer.start(3000)
        self.tray_timer=QTimer(self); self.tray_timer.timeout.connect(self.update_tray); self.tray_timer.start(500)
        self.health_timer=QTimer(self); self.health_timer.timeout.connect(self.check_hotkey_health); self.health_timer.start(2000)
        self.init_premium()
        self.dashboard_timer=QTimer(self); self.dashboard_timer.timeout.connect(self.update_dashboard); self.dashboard_timer.start(500); self.update_dashboard()
    def update_dashboard(self):
        count=sum(d.dirty for d in self.engines.values()); self.engine_status.setText(f"ENGINE: {count} active" if count else "ENGINE: inactive"); self.shortcut_status.setText(f"{key_label(self.keys[0])}  |  {self.backend_name}"); self.tabs.set_compact(self.width()<680)
    def change_backend(self, name, save=True):
        if name not in self.backends: return
        if name != self.backend_name:
            try: self.hotkeys.stop()
            except RuntimeError as exc:
                QMessageBox.warning(self,'Hotkey backend',str(exc))
                self.backend_combo.blockSignals(True); self.backend_combo.setCurrentText(self.backend_name); self.backend_combo.blockSignals(False)
                return
            self.hotkeys=self.backends[name](); self.backend_name=name
        self.prefs['hotkey_backend']=name
        if save:
            self.retry_hotkeys(); self.persist()
    def retry_hotkeys(self):
        self.recovery_attempts=0; self.register_keys()
    def check_hotkey_health(self):
        if self.recording_keys or not self.ready: return
        alive=self.hotkeys.alive if hasattr(self.hotkeys, "alive") else bool(self.hotkeys.thread and self.hotkeys.thread.is_alive())
        if not alive and self.recovery_attempts<3:
            self.recovery_attempts+=1; logging.warning('Restarting stopped shortcut worker (%s/3)',self.recovery_attempts); self.register_keys()
            alive=self.hotkeys.alive if hasattr(self.hotkeys, "alive") else bool(self.hotkeys.thread and self.hotkeys.thread.is_alive())
        try: privilege='Administrator' if c.WinDLL('shell32').IsUserAnAdmin() else 'Standard user'
        except Exception: privilege='Unknown privilege'
        last=time.strftime('%H:%M:%S',time.localtime(self.hotkeys.last_event)) if self.hotkeys.last_event else 'None'
        self.health_label.setText(f'{privilege} | {self.backend_name} | Worker: {"running" if alive else "stopped"} | Last shortcut event: {last} | Recovery attempts: {self.recovery_attempts}/3')
    def update_tray(self):
        count=sum(d.dirty for d in self.engines.values()); self.tray.setToolTip(f'NightSight 1.1.1 | {count} active display(s)')
    def check_topology(self):
        from monitors import enumerate_monitors
        try:
            names=tuple(r[0] for r in enumerate_monitors(user))
            if names!=self.topology: self.refresh_displays()
        except Exception: logging.exception('Display topology check failed')
    def refresh_displays(self):
        self.timer.stop(); self.save_timer.stop()
        old=self.current
        if old: self.monitor_settings[old]=self.values()
        if not self.restore_all():
            self.status.setText('Display topology changed; restoration failed. Reconnect display and retry.'); return
        try: items=displays()
        except Exception as e: self.status.setText(str(e)); return
        for d in self.engines.values():
            if d.dc: gdi.DeleteDC(d.dc); d.dc=None
        self.engines.clear(); self.resume_monitors.clear(); self.current=None; self.display=Display(); self.active=False
        self.monitor.blockSignals(True)
        try:
            self.monitor.clear()
            for label,name in items: self.monitor.addItem(label,name)
            idx=self.monitor.findData(old)
            if idx>=0: self.monitor.setCurrentIndex(idx)
        finally: self.monitor.blockSignals(False)
        self.topology=tuple(name for _,name in items); self.change_monitor(); self.status.setText('Displays refreshed; effects disabled. Select a display to enable.')

    def poll_hotkeys(self):
        import queue
        while True:
            try: i=self.hotkeys.events.get_nowait()
            except queue.Empty: break
            self.hotkey_hit(i)
    def numeric(self,l,s,default,name):
        row=QHBoxLayout(); label=QLabel(name); label.setMinimumWidth(100); row.addWidget(label); row.addWidget(s,1); n=QSpinBox(); n.setRange(s.minimum(),s.maximum()); n.setValue(s.value()); n.setFixedWidth(70); n.wheelEvent=lambda event:event.ignore(); n.valueChanged.connect(s.setValue); s.valueChanged.connect(n.setValue); row.addWidget(n); b=QToolButton(); b.setText('↺'); b.setToolTip('Reset '+name); b.setAccessibleName('Reset '+name); b.clicked.connect(lambda:s.setValue(default)); row.addWidget(b); l.addLayout(row); s.setToolTip(name+' adjustment; reset restores default.'); s.numeric_input=n
    def add_extra_control(self,l,k):
        s=WheelSlider(Qt.Orientation.Horizontal); s.setRange(0,100); s.setValue(NEW[k]); self.extra_widgets[k]=s; self.numeric(l,s,NEW[k],k); s.valueChanged.connect(lambda v,k=k:self.extra_change(k,v))
    def extra_change(self,k,v):
        self.extra[k]=v; self.schedule()
    def add_tools(self,l):
        self.clip_label=wrapped_label(''); l.addWidget(self.clip_label); self.anchors['Tools']=self.clip_label
        self.test_label=wrapped_label('Hotkey test idle'); l.addWidget(self.test_label)
        self.autosave=QCheckBox('Autosave loaded configuration'); l.addWidget(self.autosave); self.autosave.toggled.connect(lambda v:self.prefs.update(autosave=v))
        self.theme=WheelCombo(); self.theme.addItems(['Dark','True black','Light']); l.addWidget(self.theme); self.theme.currentTextChanged.connect(self.apply_theme)
        for actions in [[('Undo',self.undo),('Redo',self.redo),('A/B toggle',self.toggle_all)],[('Favorite',self.favorite),('Description',self.description)],[('Backup settings',self.backup),('Recover backup',self.recover)],[('Test hotkeys',self.test_hotkeys),('Open diagnostics',self.logs)],[('Launch with Windows',self.startup)]]:
            row=QHBoxLayout()
            for name,fn in actions:
                b=QPushButton(name); b.clicked.connect(fn); row.addWidget(b)
            l.addLayout(row)
    def apply_theme(self,name):
        self.prefs['theme']=name
        accent=self.prefs.get('accent','#a78bfa')
        if not __import__('re').fullmatch(r'#[0-9a-fA-F]{6}',accent): accent='#a78bfa'
        bg,fg,button={'Dark':('#101217','#e8edf5','#222936'),'True black':('#000000','#eeeeee','#14141b'),'Light':('#eeeeee','#202020','#ffffff')}[name]
        self.setStyleSheet(stylesheet(bg,fg,button,accent))
    def auto_save(self):
        if self.autosave.isChecked() and self.loaded_profile in self.profiles and self.profiles[self.loaded_profile]!=self.values(): self.store_profile(self.loaded_profile,self.values())
    def undo(self):
        if len(self.history)>1:
            self.future.append(self.history.pop()); self.replaying=True; self.load_values(self.history[-1]); self.replaying=False
    def redo(self):
        if self.future:
            v=self.future.pop(); self.history.append(v); self.replaying=True; self.load_values(v); self.replaying=False
    def favorite(self):
        n=self.profile.currentText()
        if n in self.profiles:
            m=self.meta.setdefault(n,{}); m['favorite']=not m.get('favorite',False); self.persist(); self.refresh_profiles(n)
    def description(self):
        n=self.profile.currentText()
        if n in self.profiles:
            m=self.meta.setdefault(n,{}); v,ok=QInputDialog.getMultiLineText(self,'Description',n,m.get('description',''))
            if ok: m['description']=v; self.persist()
    def quick_menu(self):
        if hasattr(self,'quick'): self.tray_menu.removeAction(self.quick.menuAction()); self.quick.deleteLater()
        self.quick=self.tray_menu.addMenu('Configurations')
        for n in self.profile_names():
            self.quick.addAction(n,lambda n=n:self.quick_load(n))
    def quick_load(self,n):
        self.profile.setCurrentText(n); self.load_profile()
    def select_configuration_output(self):
        pass

    def cycle_configuration(self, direction):
        names = self.profile_names()
        if not names:
            self.status.setText("No saved configurations to switch to.")
            return
        if not self.current or self.current != self.monitor.currentData() or self.display.original is None:
            self.status.setText("Select a compatible display before switching configurations.")
            return
        if self.loaded_profile in names:
            index = (names.index(self.loaded_profile) + direction) % len(names)
        else:
            index = 0 if direction > 0 else -1
        name = names[index]
        if getattr(self, "boost_snapshot", None):
            self.boost_timer.stop()
            self.end_boost()
        self.select_configuration_output()
        self.loaded_profile = name
        self.profile.setCurrentText(name)
        self.load_values(self.profiles[name])
        self.timer.stop()
        self.resume_monitors.clear()
        self.active = True
        self.apply()
        self.status.setText(f"{name} • {self.status.text()}")
        self.persist()

    def backup(self):
        path,_=QFileDialog.getSaveFileName(self,'Full settings backup',str(Path.home()/'NightSight-backup.json'),'JSON (*.json)')
        if path and self.persist(): shutil.copy2(CONFIG,path)
    def recover(self):
        path,_=QFileDialog.getOpenFileName(self,'Recover settings',str(CONFIG.parent),'Settings (*.json *.bak)')
        if not path or not self.confirm('Replace saved settings and restart NightSight?'): return
        try:
            d=json.loads(Path(path).read_text()); d['profiles']={n:validate_profile(v) for n,v in d['profiles'].items()}; d['monitors']={n:validate_profile(v) for n,v in d['monitors'].items()}
            if len(d['keys'])!=2: raise ValueError('Invalid shortcuts')
            if not self.restore_all(): raise ValueError('Display restoration failed')
            atomic_json(CONFIG,d); self.ready=False; self.tray.hide(); QApplication.instance().quit()
        except Exception as e: QMessageBox.warning(self,'Recovery failed',str(e))
    def logs(self): os.startfile(str(CONFIG.parent/'diagnostics.log'))
    def startup(self):
        import winreg, subprocess
        try:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\Run') as k:
                if self.confirm('Enable launch with Windows? Choose No to remove startup entry.'):
                    args=[sys.executable] if getattr(sys,'frozen',False) else [sys.executable,str(Path(__file__).resolve())]; winreg.SetValueEx(k,'NightSight',0,winreg.REG_SZ,subprocess.list2cmdline(args))
                else:
                    try: winreg.DeleteValue(k,'NightSight')
                    except FileNotFoundError: pass
        except OSError as e: QMessageBox.warning(self,'Startup',str(e))
    def clipping(self):
        v=self.values(); samples=[tone(i/255,v['Gamma']/100,v['Brightness']/100,v['Contrast']/100,v['Shadows']/100,v['mode'],v['Green intensity'],1,v) for i in range(1,255)]; n=sum(x<=0 or x>=1 for x in samples); return f'Requested curve clipping: {n}/254 interior levels' 
    def values(self): return {'mode':self.mode.currentText(),**{k:s.value() for k,s in self.sliders.items()},**self.extra,'clarity_layer':self.layer.isChecked()}
    def load_values(self,data):
        self.loading=True
        try:
            self.mode.setCurrentText(data.get('mode','Custom'))
            self.layer.setChecked(bool(data.get('clarity_layer',False)))
            self.extra={k:max(0,min(100,int(data.get(k,DEFAULTS[k])))) for k in EXTRA+list(NEW)}
            for k,widget in self.extra_widgets.items(): widget.setValue(self.extra[k])
            for k,s in self.sliders.items(): s.setValue(int(data.get(k,{'Gamma':150,'Brightness':0,'Contrast':100,'Shadows':30,'Green intensity':15}[k])))
        finally: self.loading=False
        self.schedule()
    def persist(self):
        if self.current: self.monitor_settings[self.current]=self.values()
        data={'profiles':self.profiles,'monitors':self.monitor_settings,'keys':self.keys,'selected_profile':self.loaded_profile,'prefs':self.prefs,'meta':self.meta}
        self.prefs['geometry']=bytes(self.saveGeometry().toBase64()).decode()
        try:
            if CONFIG.exists(): shutil.copy2(CONFIG,CONFIG.with_suffix('.bak'))
            atomic_json(CONFIG,data)
        except OSError as e: logging.exception('Settings save failed'); QMessageBox.warning(self,'Save failed',str(e)); return False
        return True
    def profile_names(self):
        return sorted(self.profiles, key=lambda name: (not self.meta.get(name, {}).get("favorite"), name))

    def refresh_profiles(self,name=None):
        self.profile.clear(); self.profile.addItem('Select configuration'); self.profile.addItems(self.profile_names()); self.profile.setCurrentText(name if name in self.profiles else 'Select configuration'); self.update_profile_status()
    def update_profile_status(self):
        name=self.loaded_profile
        self.profile_status.setText((name+(' • Modified' if self.profiles.get(name)!=self.values() else ' • Saved')) if name in self.profiles else 'Unsaved configuration')
    def ask_name(self,title,initial=''):
        name,ok=QInputDialog.getText(self,title,'Configuration name',text=initial)
        return name.strip() if ok and name.strip() else None
    def confirm(self,text):
        return QMessageBox.question(self,'Configurations',text)==QMessageBox.StandardButton.Yes
    def allow_discard(self):
        return self.loaded_profile not in self.profiles or self.values()==self.profiles[self.loaded_profile] or self.confirm('Discard unsaved configuration changes?')
    def store_profile(self,name,data):
        old=self.profiles.copy(); previous=self.loaded_profile
        self.profiles[name]=dict(data); self.loaded_profile=name
        if not self.persist(): self.profiles=old; self.loaded_profile=previous; return
        self.refresh_profiles(name)
    def save_profile(self):
        if self.loaded_profile in self.profiles: self.store_profile(self.loaded_profile,self.values())
        else: self.save_as()
    def save_as(self):
        name=self.ask_name('Save As')
        if name and (name not in self.profiles or self.confirm('Overwrite '+name+'?')): self.store_profile(name,self.values())
    def load_profile(self):
        name=self.profile.currentText()
        if name in self.profiles and self.allow_discard():
            self.loaded_profile=name; self.load_values(self.profiles[name]); self.persist()
    def new_profile(self):
        if self.allow_discard(): self.loaded_profile=None; self.load_values({}); self.refresh_profiles(); self.persist()
    def reset_values(self):
        if self.confirm('Reset current enhancement values?'): self.load_values({})
    def rename_profile(self):
        old=self.profile.currentText()
        if old not in self.profiles: return
        name=self.ask_name('Rename',old)
        if not name or name==old: return
        if name in self.profiles: QMessageBox.warning(self,'Rename','Name already exists'); return
        self.profiles[name]=self.profiles.pop(old)
        if old in self.meta: self.meta[name]=self.meta.pop(old)
        if self.loaded_profile==old: self.loaded_profile=name
        self.persist(); self.refresh_profiles(name); self.register_keys()
    def delete_profile(self):
        name=self.profile.currentText()
        if name in self.profiles and self.confirm('Delete '+name+'?'):
            del self.profiles[name]; self.meta.pop(name,None)
            if self.loaded_profile==name: self.loaded_profile=None
            self.persist(); self.refresh_profiles(); self.register_keys()
    def export_profile(self):
        path,_=QFileDialog.getSaveFileName(self,'Export current configuration',str(Path.home()/'NightSight.json'),'JSON (*.json)')
        if path:
            try: atomic_json(Path(path),{'schema':1,'name':self.loaded_profile or 'Custom','settings':self.values()})
            except OSError as e: QMessageBox.warning(self,'Export failed',str(e))
    def import_profile(self):
        path,_=QFileDialog.getOpenFileName(self,'Import configuration','','JSON (*.json)')
        if not path: return
        try:
            data=json.loads(Path(path).read_text(encoding='utf-8')); settings=validate_profile(data['settings']); name=str(data.get('name','Imported'))
        except (OSError,ValueError,TypeError,KeyError) as e: QMessageBox.warning(self,'Import failed',str(e)); return
        if not self.allow_discard(): return
        name=self.ask_name('Import configuration',name)
        if name and (name not in self.profiles or self.confirm('Overwrite '+name+'?')):
            self.load_values(settings); self.store_profile(name,settings)
    def level_changed(self,level):
        if level!='Custom':
            g,sh={'Low':(110,10),'Medium':(125,25),'High':(160,50)}[level]
            self.sliders['Gamma'].setValue(g); self.sliders['Shadows'].setValue(sh)
            self.extra['Shadow recovery']={'Low':35,'Medium':65,'High':85}[level]; self.schedule()
    def parse_key(self,key):
        from hotkeys import parse_key
        return parse_key(key)
    def register_keys(self):
        from hotkeys import key_label
        errors=[]; seen=set(); bindings=[]; self.registered=[]
        for i,key in self.all_bindings():
            try:
                mods,vk=self.parse_key(key)
                if (mods,vk) in seen: raise ValueError('Duplicate shortcut')
                seen.add((mods,vk)); bindings.append((i,mods,vk))
            except (ValueError,KeyError) as e: errors.append(str(e))
        try:
            for i,error in self.hotkeys.start(bindings).items():
                if error: errors.append(key_label(dict(self.all_bindings())[i])+': Windows error '+str(error)+(' (shortcut already registered)' if error==1409 else ''))
                else: self.registered.append(i)
        except RuntimeError as e: errors.append(str(e))
        self.key_error='; '.join(errors); self.key_label.setText(' / '.join(map(key_label,self.keys))+' | '+str(len(self.registered))+'/'+str(len(bindings))+' '+('registered' if self.backend_name=='Standard' else 'configured')+' '+self.key_error); logging.info('Hotkeys: %s',self.key_label.text()); return not errors
    def hotkey_settings(self):
        from hotkeys import Recorder, parse_key
        self.recording_keys=True
        try:
            self.hotkeys.stop()
            dialog = QDialog(self)
            dialog.setWindowTitle('Record shortcuts')
            layout, outer = scroll_layout(dialog, 560, 480)
            edits = []
            cycle_settings = ("next_configuration_shortcut", "previous_configuration_shortcut")
            fields = (
                ("Enable / Disable", self.keys[0]),
                ("Emergency restore", self.keys[1]),
                ("Next configuration", self.prefs.get(cycle_settings[0], "")),
                ("Previous configuration", self.prefs.get(cycle_settings[1], "")),
            )
            for index, (name, key) in enumerate(fields):
                editor = Recorder(key)
                editor.setAccessibleName(name)
                layout.addWidget(QLabel(name))
                row = QHBoxLayout()
                row.addWidget(editor)
                if index >= 2:
                    clear = QPushButton("Clear")
                    clear.setAccessibleName(f"Clear {name.lower()}")
                    clear.clicked.connect(lambda checked=False, editor=editor: editor.set_binding(""))
                    row.addWidget(clear)
                layout.addLayout(row)
                edits.append(editor)
            layout.addWidget(wrapped_label(
                "Click a field, then press a key or Mouse 2–5. Double-click the field to record Mouse 1."
            ))
            error = wrapped_label('')
            layout.addWidget(error)

            def accept_shortcuts():
                try:
                    proposed = [parse_key(editor.binding) for editor in edits if editor.binding]
                    other = {parse_key(key) for identifier, key in self.all_bindings()
                             if identifier not in (1, 2, 4, 5)}
                except (KeyError, ValueError):
                    error.setText('Choose a supported shortcut.')
                    return
                if len(set(proposed)) != len(proposed) or other.intersection(proposed):
                    error.setText('That shortcut is already assigned. Choose a different shortcut.')
                    return
                dialog.accept()

            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
            outer.addWidget(buttons)
            buttons.accepted.connect(accept_shortcuts)
            buttons.rejected.connect(dialog.reject)
            if dialog.exec():
                previous = self.keys, {setting: self.prefs.get(setting) for setting in cycle_settings}
                self.keys = [editor.binding for editor in edits[:2]]
                for setting, editor in zip(cycle_settings, edits[2:]):
                    if editor.binding:
                        self.prefs[setting] = editor.binding
                    else:
                        self.prefs.pop(setting, None)
                if not self.persist():
                    self.keys, old_cycle = previous
                    for setting, value in old_cycle.items():
                        if value is None:
                            self.prefs.pop(setting, None)
                        else:
                            self.prefs[setting] = value
        finally:
            self.recording_keys = False
            self.retry_hotkeys()
    def hotkey_hit(self,i):
        self.last_hits+=1; logging.info('Shortcut received (%s): %s',self.backend_name,i)
        if self.testing:
            binding = dict(self.all_bindings()).get(i)
            self.test_label.setText(f"Received {key_label(binding)} • Total {self.last_hits}")
            return
        if i==1: self.toggle_all()
        elif i==2: self.restore_all()
        elif i==4: self.cycle_configuration(1)
        elif i==5: self.cycle_configuration(-1)
        else: self.extra_hotkey(i)
    def test_hotkeys(self):
        self.testing=True; self.last_hits=0; self.test_label.setText('Testing for 20 seconds; switch to game and press shortcuts. Effects unchanged.')
        QTimer.singleShot(20000,self.end_test)
    def end_test(self):
        self.testing=False; self.test_label.setText(f'Test ended: {self.last_hits} events received. See diagnostics.log.')
    def hardware(self):
        QMessageBox.information(self,'Display options','ASUS Shadow Boost and brightness/contrast are available through the monitor OSD. DDC/CI hardware writes are not implemented. For true grayscale use Windows Settings > Accessibility > Color filters > Grayscale. Gamma ramps cannot mix RGB channels.')
    def clarity_settings(self):
        dialog=QDialog(self); dialog.setWindowTitle('Clear Vision 3.0'); layout,outer=scroll_layout(dialog,560,650)
        layout.addWidget(wrapped_label('Standalone mode replaces the main sliders. Combined mode applies clarity after the main filter, before green tint.'))
        edits={}
        for k in EXTRA:
            label=QLabel(f'{k}: {self.extra[k]}%'); layout.addWidget(label)
            slider=WheelSlider(Qt.Orientation.Horizontal); slider.setRange(0,100); slider.setValue(self.extra[k]); layout.addWidget(slider); edits[k]=slider
            slider.valueChanged.connect(lambda v,k=k,label=label:label.setText(f'{k}: {v}%'))
        reset=QPushButton('Reset clarity defaults'); layout.addWidget(reset); reset.clicked.connect(lambda: [v.setValue(DEFAULTS[k]) for k,v in edits.items()])
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel); outer.addWidget(buttons); buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject)
        if dialog.exec():
            self.extra.update({k:v.value() for k,v in edits.items()}); self.schedule(); self.persist()
    def update_preview(self):
        if not hasattr(self,'preview'):return
        g,b,ct,sh,t=[v.value()/100 for v in self.sliders.values()]; img=QImage(480,72,QImage.Format.Format_RGB32); controls=self.values()
        for x in range(480):
            v=(x%240)/239; v=v*v
            engine=self.display
            if engine.original is not None and engine.accepted is not None and self.active:
                ramp=engine.original if x<240 else engine.accepted
                rgb=[round(ramp[ch][round(v*255)]/257) for ch in range(3)]
            else:
                rgb=[int(255*(v if x<240 else tone(v,g,b,ct,sh,self.mode.currentText(),t*100,ch,controls))) for ch in range(3)]
            color=0xff000000|(rgb[0]<<16)|(rgb[1]<<8)|rgb[2]
            for z in range(72):img.setPixel(x,z,color)
        self.preview.setPixmap(QPixmap.fromImage(img)); self.preview_label.setText(('Driver readback' if self.display.readback else 'Accepted ramp (not verified)') if self.active and self.display.accepted is not None else 'Requested preview'); self.preview.setToolTip('Original left; enhanced right. Ramp visualization, not a screen capture.')
    def probe(self):
        if self.reset(): self.status.setText(str(ADAPTERS.get(self.current,('Unknown','Unknown adapter')))+' • '+self.display.probe())
    def schedule(self,*_):
        if self.loading:return
        clear=self.mode.currentText()=='Clear Vision'
        for slider in self.sliders.values():
            slider.setEnabled(not clear)
            if hasattr(slider,'numeric_input'): slider.numeric_input.setEnabled(not clear)
        self.layer.setEnabled(not clear)
        self.clarity_button.setEnabled(clear or self.layer.isChecked())
        self.update_preview()
        if hasattr(self,'curve_widget'): self.curve_widget.update()
        if hasattr(self,'profile_status'): self.update_profile_status()
        if hasattr(self,'timer') and self.active: self.timer.start(70)
        if self.ready:
            v=self.values()
            if not self.replaying and (not self.history or self.history[-1]!=v): self.history=(self.history+[v])[-100:]; self.future=[]
            if hasattr(self,'save_timer') and self.autosave.isChecked(): self.save_timer.start(700)
            self.clip_label.setText(self.clipping())
    def preset(self,mode):
        if self.loading:return
        values={'Gamma boost':(120,0,100,0),'Shadow boost':(120,0,100,15),'Green tint':(180,0,100,30),'Clear Vision':(125,0,105,35)}.get(mode)
        if values:
            for s,v in zip(self.sliders.values(),values): s.setValue(v)
        self.schedule()
    def identify_display(self):
        from monitors import enumerate_monitors, center_native_window
        name=self.monitor.currentData()
        try:
            target=next((r for r in enumerate_monitors(user) if r[0]==name),None)
            if target is None: raise RuntimeError('Selected desktop source is no longer available')
            logging.info('Identify target: %r; Qt screens: %r',target,[(q.name(),q.geometry().getRect(),q.devicePixelRatio()) for q in QApplication.screens()])
            if getattr(self,'identify_popup',None): self.identify_popup.close()
            popup=QLabel(name); popup.setWindowFlags(Qt.WindowType.Tool|Qt.WindowType.FramelessWindowHint|Qt.WindowType.WindowStaysOnTopHint); popup.setStyleSheet('background:#182538;color:white;font-size:32px;padding:24px'); popup.adjustSize()
            self.identify_popup=popup
            popup.show()
            try: center_native_window(user,int(popup.winId()),name)
            except Exception: popup.close(); raise
            QTimer.singleShot(2500,popup.close)
        except Exception as e:
            logging.exception('Identify failed'); QMessageBox.warning(self,'Identify display',str(e))
    def change_monitor(self,*_):
        if getattr(self,"boost_snapshot",None): self.end_boost()
        if hasattr(self,'timer'): self.timer.stop()
        if hasattr(self,'save_timer'): self.save_timer.stop()
        if self.current: self.monitor_settings[self.current]=self.values()
        name=self.monitor.currentData()
        if not name:return
        self.current=name
        try:
            if name not in self.engines:
                engine=Display(); engine.open(name); self.engines[name]=engine; atexit.register(engine.restore)
            self.display=self.engines[name]; self.active=self.display.dirty; self.resume_monitors.clear(); logging.info("Selected source %s, engine %s",name,self.display.name); self.load_values(self.monitor_settings.get(name,{})); self.button.setText('Disable selected' if self.active else 'Enable selected'); self.status.setText('Monitor ready'); self.history=[self.values()]; self.future=[]
        except RuntimeError as e: self.active=False; self.display=Display(); self.status.setText(str(e)); logging.exception('Monitor open failed')
    def toggle_all(self):
        if any(d.dirty for d in self.engines.values()):
            self.resume_monitors={name for name,d in self.engines.items() if d.dirty}; self.restore_all(); return
        targets=self.resume_monitors or ({self.current} if self.current else set())
        for name in targets:
            if name==self.current: self.active=True; self.apply(); continue
            d=self.engines.get(name); v=self.monitor_settings.get(name,{})
            if d and v:
                if not self.apply_display(d, v): d.restore()
    def output_values(self, monitor, values):
        return values

    def apply_display(self, display, values):
        v = self.output_values(display.name, values)
        return display.apply(v['Gamma']/100, v['Brightness']/100, v['Contrast']/100,
                             v['Shadows']/100, v['mode'], v['Green intensity'], v)

    def toggle(self):
        if self.active: self.reset(); return
        self.active=True; self.apply()
    def apply(self):
        if not self.active: return
        if self.current != self.monitor.currentData() or getattr(self.display,"name",None)!=self.current:
            self.status.setText("Display selection mismatch; adjustment blocked"); logging.error("Display selection mismatch"); return
        if self.display.original is None: self.active=False; self.status.setText('No compatible display'); return
        if self.apply_display(self.display, self.values()): self.status.setText(self.display.detail); self.button.setText('Disable selected'); self.update_preview()
        else:
            ok=self.reset(); self.status.setText(self.display.detail + (' • restored' if ok else ' • RESTORE FAILED'))
    def reset(self):
        if getattr(self,"boost_snapshot",None): self.end_boost()
        self.timer.stop()
        self.active=False; self.button.setText('Enable selected'); ok=self.display.restore(); self.status.setText('Disabled • original display restored' if ok else 'Restore failed. Use Windows display settings or restart.'); self.update_preview(); return ok
    def restore_all(self):
        self.timer.stop()
        results=[d.restore() for d in self.engines.values()]; ok=self.reset(); return all(results) and ok
    def closeEvent(self,event):
        if not self.restore_all():
            if QMessageBox.question(self,'Restore failed','Display restoration failed. Exit anyway?')!=QMessageBox.StandardButton.Yes: event.ignore(); return
        try:
            if self.ready: self.persist()
        except OSError: logging.exception('Settings save failed')
        self.health_timer.stop()
        try: self.hotkeys.stop()
        except RuntimeError: logging.exception("Hotkey shutdown failed")
        self.tray.hide(); event.accept()
if __name__=='__main__':
    initialize_storage()
    app=QApplication(sys.argv); lock=QLockFile(str(CONFIG.parent/'instance.lock')); lock.setStaleLockTime(0)
    if not lock.tryLock(0): QMessageBox.warning(None,'NightSight','Another instance is running.'); sys.exit(1)
    window=Window(); window.show(); sys.exit(app.exec())
