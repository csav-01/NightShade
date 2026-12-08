import sys, logging
from PySide6.QtQuickControls2 import QQuickStyle
QQuickStyle.setStyle("Basic")
from pathlib import Path
from PySide6.QtCore import Qt, QEvent, QObject, Signal, Slot, Property, QTimer, QLockFile
from PySide6.QtGui import QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication, QMessageBox, QDialog
import main as core
from hotkeys import key_label
from ll_sight import PRESET, SCOPE_CONTROLS
from shadow_tone import SHADOW_CONTROLS, SHADOW_DEFAULTS
# Existing curve widget resolves tone from the entry point.
tone = core.tone

class Controller(core.Window):
    qml_window = None

    def __init__(self):
        self.ll_modes = {}
        self.ll_bases = {}
        self.ll_shadows = {}
        self.ll_scope = {}
        super().__init__()

    def shadow_values(self, monitor):
        return self.ll_shadows.get(monitor, SHADOW_DEFAULTS)

    def scope_values(self, monitor):
        return self.ll_scope.get(monitor, {})

    def output_values(self, monitor, values):
        mode = self.ll_modes.get(monitor)
        base = {**core.DEFAULTS, **PRESET, **self.scope_values(monitor)} if mode in ("scope", "scope_shadows") else values
        if mode in ("shadows", "enhancement_shadows", "scope_shadows"):
            strengths = tuple(value / 100 for value in self.shadow_values(monitor))
            return {**base, "ll_shadow_values": strengths, "ll_shadow_only": mode == "shadows"}
        return base

    def apply_ll_mode(self, mode):
        if not self.current or self.current != self.monitor.currentData():
            return
        if mode:
            self.ll_modes[self.current] = mode
            self.active = True
        else:
            self.ll_modes.pop(self.current, None)
        if self.active:
            self.timer.stop()
            self.apply()

    def select_configuration_output(self):
        self.ll_modes.pop(self.current, None)

    def disable_ll_shadows(self):
        mode = self.ll_modes.get(self.current)
        if mode == "scope_shadows":
            self.apply_ll_mode("scope" if self.active else "")
        elif mode == "enhancement_shadows":
            self.apply_ll_mode("")
        elif mode == "shadows":
            self.ll_modes.pop(self.current, None)
            if self.active:
                self.reset()

    def showNormal(self):
        if self.qml_window is not None: self.qml_window.showNormal(); self.qml_window.raise_(); self.qml_window.requestActivate()
        else: super().showNormal()
    def hide(self):
        if self.qml_window is not None: self.qml_window.hide()
        super().hide()
    def show_compact(self):
        self.showNormal()
        if self.qml_window is not None: self.qml_window.resize(650,650)
    def close(self):
        if self.qml_window is not None: return self.qml_window.close()
        return super().close()

class Bridge(QObject):
    changed = Signal()
    def __init__(self, owner):
        super().__init__(); self.owner=owner; self.last=None
        self.timer=QTimer(self); self.timer.timeout.connect(self.refresh); self.timer.start(250)
    def snapshot(self):
        w=self.owner; v=w.values()
        controls=[]
        for k,s in {**w.sliders,**w.extra_widgets}.items():
            controls.append(dict(name=k,value=s.value(),lo=s.minimum(),hi=s.maximum(),default=core.DEFAULTS[k],enabled=s.isEnabledTo(w),advanced=k in w.extra_widgets))
        curve=[core.tone(i/100,v['Gamma']/100,v['Brightness']/100,v['Contrast']/100,v['Shadows']/100,v['mode'],v['Green intensity'],1,v) for i in range(101)]
        scope_controls = [dict(name=label, value=w.scope_values(w.current).get(key, default))
                          for label, key, default in SCOPE_CONTROLS]
        return dict(llScopeControls=scope_controls,llBase=w.ll_bases.get(w.current, 1),llMode=w.ll_modes.get(w.current, ""), llControls=[dict(name=name,value=value) for name,value in zip(SHADOW_CONTROLS,w.shadow_values(w.current))],keys=[key_label(key) for key in w.keys],nextKey=key_label(w.prefs.get('next_configuration_shortcut')),previousKey=key_label(w.prefs.get('previous_configuration_shortcut')),theme=w.theme.currentText(),monitorIds=[w.monitor.itemData(i) for i in range(w.monitor.count())],controls=controls,curve=curve,mode=v['mode'],layer=v['clarity_layer'],active=w.active,status=w.status.text(),engine=w.engine_status.text(),shortcut=w.shortcut_status.text(),clip=w.clip_label.text(),monitors=[w.monitor.itemText(i) for i in range(w.monitor.count())],monitor=w.monitor.currentIndex(),profiles=[w.profile.itemText(i) for i in range(w.profile.count())],profile=w.profile.currentIndex(),profileStatus=w.profile_status.text(),backend=w.backend_name,accent=w.prefs.get('accent','#a78bfa'),diagnostics=w.diag.text(),health=w.health_label.text(),autosave=w.autosave.isChecked(),level=w.level.currentText(),test=w.test_label.text())
    @Property('QVariantMap',notify=changed)
    def state(self): return self.last or self.snapshot()
    @Slot()
    def refresh(self):
        state=self.snapshot()
        if state!=self.last: self.last=state; self.changed.emit()
    @Slot(str,int)
    def adjust(self,k,v):
        s=self.owner.sliders.get(k)
        if s is None: s=self.owner.extra_widgets.get(k)
        if s is not None and s.isEnabledTo(self.owner): s.setValue(v)
        self.refresh()
    @Slot(int, int)
    def adjust_ll(self, index, value):
        w = self.owner
        monitor = w.current
        if not monitor or monitor != w.monitor.currentData() or not 0 <= index < len(SHADOW_CONTROLS):
            return
        settings = list(w.shadow_values(monitor))
        settings[index] = max(0, min(100, value))
        w.ll_shadows[monitor] = tuple(settings)
        if w.active and w.ll_modes.get(monitor) in ("shadows", "enhancement_shadows", "scope_shadows"):
            w.timer.start(70)
        self.refresh()

    @Slot(int, int)
    def adjust_scope(self, index, value):
        w = self.owner
        monitor = w.current
        if not monitor or monitor != w.monitor.currentData() or not 0 <= index < len(SCOPE_CONTROLS):
            return
        _, key, _ = SCOPE_CONTROLS[index]
        w.ll_scope.setdefault(monitor, {})[key] = max(0, min(100, value))
        if w.active and w.ll_modes.get(monitor) in ("scope", "scope_shadows"):
            w.timer.start(70)
        self.refresh()

    @Slot(str,str)
    def select(self,k,v):
        w=self.owner
        if k=='mode': w.mode.setCurrentText(v)
        elif k=='monitor':
            idx=w.monitor.findData(v)
            if idx>=0: w.monitor.setCurrentIndex(idx)
        elif k == 'll_base' and w.current and w.current == w.monitor.currentData():
            if v in ('0', '1', '2'):
                w.ll_bases[w.current] = int(v)
        elif k=='profile': w.profile.setCurrentIndex(int(v))
        elif k=='backend': w.backend_combo.setCurrentText(v)
        elif k=='layer': w.layer.setChecked(v=='true')
        elif k=='autosave': w.autosave.setChecked(v=='true')
        elif k=='level': w.level.setCurrentText(v)
        elif k=='theme': w.theme.setCurrentText(v)
        self.refresh()
    @Slot(str)
    def action(self,name):
        w=self.owner
        allowed={'toggle','reset','restore_all','toggle_all','undo','redo','new_profile','save_profile','save_as','load_profile','rename_profile','delete_profile','import_profile','export_profile','reset_values','favorite','description','app_rule','profile_shortcut','boost_shortcut','boost','identify_display','refresh_displays','probe','hardware','calibrate','hotkey_settings','test_hotkeys','retry_hotkeys','pick_accent','backup','recover','logs','startup','clarity_settings','hide'}
        ll_actions = {
            "ll_sight": "scope", "ll_shadows": "shadows",
            "ll_mix_enhancement": "enhancement_shadows", "ll_mix_scope": "scope_shadows",
            "ll_enhancement": "",
        }
        if name == "ll_disable_shadows":
            w.disable_ll_shadows()
            self.refresh()
            return
        if name in ll_actions:
            w.apply_ll_mode(ll_actions[name])
            self.refresh()
            return
        if name in allowed:
            try:
                # DialogFocus raises legacy dialogs when they open.
                getattr(w,name)()
            except Exception:
                logging.exception("Action failed: %s",name)
                QMessageBox.warning(None,"NightSight",f"Action failed: {name}. See diagnostics.log.")
            self.refresh()
    @Slot(result=bool)
    def shutdown(self):
        from PySide6.QtGui import QCloseEvent
        e=QCloseEvent(); self.owner.closeEvent(e); return e.isAccepted()

class DialogFocus(QObject):
    window = None

    def eventFilter(self,obj,event):
        if isinstance(obj,QDialog) and event.type()==QEvent.Type.Show:
            host = self.window
            handle = obj.windowHandle()
            if host is not None and handle is not None and obj.parentWidget() is not None:
                if not obj.parentWidget().isVisible():
                    handle.setTransientParent(host)
            QTimer.singleShot(0,lambda: self.raise_dialog(obj))
        return False
    def raise_dialog(self,obj):
        try:
            if obj.isVisible(): obj.raise_(); obj.activateWindow()
        except RuntimeError: pass

def run():
    core.initialize_storage()
    app=QApplication(sys.argv); app.setQuitOnLastWindowClosed(False); focus=DialogFocus(app); app.installEventFilter(focus)
    lock=QLockFile(str(core.CONFIG.parent/'instance.lock')); lock.setStaleLockTime(0)
    if not lock.tryLock(0): QMessageBox.warning(None,'NightSight','Another instance is running.'); return 1
    app.setWindowIcon(QIcon(str(Path(__file__).with_name("NightSight.ico")))); owner=Controller(); bridge=Bridge(owner); engine=QQmlApplicationEngine(); engine.rootContext().setContextProperty('bridge',bridge)
    engine.load(str(Path(__file__).with_name('NightSight.qml')))
    if not engine.rootObjects(): owner.close(); return 1
    owner.qml_window=engine.rootObjects()[0]
    focus.window=owner.qml_window
    app.aboutToQuit.connect(owner.restore_all)
    return app.exec()
if __name__=='__main__': sys.exit(run())
