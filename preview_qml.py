"""Visual smoke test, no Windows API calls or display changes."""
import sys
from pathlib import Path
from ll_sight import SCOPE_CONTROLS
from shadow_tone import SHADOW_CONTROLS, SHADOW_DEFAULTS
from PySide6.QtQuickControls2 import QQuickStyle
QQuickStyle.setStyle("Basic")
from PySide6.QtCore import QObject, Property, Signal, Slot, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
class Mock(QObject):
    changed=Signal()
    overrides={}
    @Property('QVariantMap',notify=changed)
    def state(self):
        state=dict(accent='#a78bfa',active=False,curve=[(i/100)**.7 for i in range(101)],controls=[dict(name=n,value=v,lo=l,hi=h,default=v,enabled=True,advanced=False) for n,v,l,h in [('Gamma',150,100,250),('Brightness',0,0,50),('Contrast',100,80,120),('Shadows',30,0,100),('Green intensity',15,0,40)]],mode='Custom',layer=False,monitors=['Preview display 1 • 1920 × 1080','Preview display 2 • 2560 × 1440'],monitorIds=['preview1','preview2'],keys=['Home','Ctrl+Alt+F9'],theme='True black',monitor=0,profiles=['Default'],profile=0,profileStatus='Preview only',backend='Key-state polling',status='Visual preview only',shortcut='Home | Key-state polling',clip='Requested curve clipping: 0/254',health='Preview',diagnostics='Preview',autosave=False)
        state.update(llBase=1, llMode='', llControls=[dict(name=name, value=value)
                                          for name, value in zip(SHADOW_CONTROLS, SHADOW_DEFAULTS)])
        state['llScopeControls']=[dict(name=label,value=default) for label,_,default in SCOPE_CONTROLS]
        state.update(self.overrides)
        return state
    @Slot(str,int)
    def adjust(self,k,v):
        controls=self.state['controls']
        for item in controls:
            if item['name']==k: item['value']=max(item['lo'],min(item['hi'],v))
        self.overrides['controls']=controls; self.changed.emit()
    @Slot(int,int)
    def adjust_ll(self,index,value):
        controls=self.state['llControls']
        controls[index]['value']=value
        self.overrides['llControls']=controls
        self.changed.emit()
    @Slot(int,int)
    def adjust_scope(self,index,value):
        controls=self.state['llScopeControls']
        controls[index]['value']=value
        self.overrides['llScopeControls']=controls
        self.changed.emit()
    @Slot(str,str)
    def select(self,k,v):
        if k=='monitor': v=self.state['monitorIds'].index(v)
        elif k in ('profile','ll_base'):
            v=int(v)
            if k=='ll_base': k='llBase'
        elif k in ('layer','autosave'): v=v=='true'
        self.overrides[k]=v; self.changed.emit()
    @Slot(str)
    def action(self,n):
        if n=='toggle': self.overrides['active']=not self.state['active']
        elif n in ('ll_sight', 'll_shadows', 'll_mix_enhancement', 'll_mix_scope'):
            mode = {'ll_sight': 'scope', 'll_shadows': 'shadows',
                    'll_mix_enhancement': 'enhancement_shadows', 'll_mix_scope': 'scope_shadows'}[n]
            self.overrides.update(llMode=mode, active=True)
        elif n=='ll_disable_shadows':
            mode = self.state['llMode']
            self.overrides['llMode'] = 'scope' if mode == 'scope_shadows' else ''
            if mode == 'shadows':
                self.overrides['active'] = False
        elif n=='ll_enhancement':
            self.overrides['llMode']=''
        elif n=='restore_all': self.overrides['active']=False
        else: self.overrides['status']='Preview only: '+n+' requires the Windows application.'
        self.changed.emit()
    @Slot(result=bool)
    def shutdown(self): return True
if __name__ == "__main__":
    app=QGuiApplication(sys.argv); mock=Mock(); engine=QQmlApplicationEngine(); engine.rootContext().setContextProperty('bridge',mock); engine.load(str(Path(__file__).with_name('NightSight.qml')))
    if not engine.rootObjects(): sys.exit(1)
    if '--capture' in sys.argv:
        def capture():
            image=engine.rootObjects()[0].grabWindow(); ok=image.save('qml-preview.png'); app.exit(0 if ok else 2)
        QTimer.singleShot(1000,capture)
    sys.exit(app.exec())
