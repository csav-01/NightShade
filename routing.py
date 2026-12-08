"""Read back other desktop sources to detect observable shared gamma routing."""
import ctypes as c
import logging
from monitors import enumerate_monitors

def watch_other_displays(user,gdi,Ramp,selected):
    watchers=[]
    for name,*_ in enumerate_monitors(user):
        if name.casefold()==selected.casefold(): continue
        dc=gdi.CreateDCW(None,name,None,None)
        if not dc:
            logging.warning('Cannot verify other source %s',name); continue
        before=Ramp()
        if gdi.GetDeviceGammaRamp(dc,c.byref(before)):
            watchers.append((name,dc,before))
        else:
            logging.warning('Cannot read other source %s',name); gdi.DeleteDC(dc)
    return watchers

def changed_displays(gdi,Ramp,watchers):
    changed=[]
    for name,dc,before in watchers:
        after=Ramp()
        if not gdi.GetDeviceGammaRamp(dc,c.byref(after)):
            logging.warning('Other source readback unavailable: %s',name); continue
        delta=max(abs(after[ch][i]-before[ch][i]) for ch in range(3) for i in range(256))
        logging.info('Other source %s gamma delta=%d',name,delta)
        if delta>128: changed.append(name)
    return changed

def close_watch(gdi,watchers):
    for _,dc,_ in watchers: gdi.DeleteDC(dc)
