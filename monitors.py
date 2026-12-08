"""Enumerate desktop monitor handles and their GDI source names."""
import ctypes as c
from ctypes import wintypes as w
import logging
class Info(c.Structure):
    _fields_=[('size',w.DWORD),('monitor',w.RECT),('work',w.RECT),('flags',w.DWORD),('device',w.WCHAR*32)]

def enumerate_monitors(user):
    result=[]; seen=set()
    callback_type=c.WINFUNCTYPE(w.BOOL,w.HANDLE,w.HDC,c.POINTER(w.RECT),w.LPARAM)
    user.GetMonitorInfoW.argtypes=[w.HANDLE,c.POINTER(Info)]; user.GetMonitorInfoW.restype=w.BOOL
    user.EnumDisplayMonitors.argtypes=[w.HDC,c.POINTER(w.RECT),callback_type,w.LPARAM]; user.EnumDisplayMonitors.restype=w.BOOL
    @callback_type
    def callback(handle,dc,rect,data):
        info=Info(); info.size=c.sizeof(info)
        if user.GetMonitorInfoW(handle,c.byref(info)):
            name=info.device
            if name and name.casefold() not in seen:
                seen.add(name.casefold()); r=info.monitor
                result.append((name,r.left,r.top,r.right-r.left,r.bottom-r.top,bool(info.flags&1)))
            else: logging.warning('Duplicate desktop source: %s',name)
        return True
    if not user.EnumDisplayMonitors(None,None,callback,0): raise RuntimeError('Desktop monitor enumeration failed')
    return sorted(result,key=lambda r:r[0])

def center_native_window(user, hwnd, name):
    """Use native coordinates throughout, avoiding Qt friendly-name matching."""
    dpi=user.SetThreadDpiAwarenessContext
    dpi.argtypes=[c.c_void_p]; dpi.restype=c.c_void_p
    old=dpi(c.c_void_p(-4))  # Per-monitor aware v2
    if not old: raise RuntimeError('Could not enter per-monitor DPI context')
    try:
        target=next((r for r in enumerate_monitors(user) if r[0]==name),None)
        if target is None: raise RuntimeError('Display disconnected')
        _,x,y,width,height,_=target
        rect=w.RECT(); user.GetWindowRect.argtypes=[w.HWND,c.POINTER(w.RECT)]; user.GetWindowRect.restype=w.BOOL
        if not user.GetWindowRect(hwnd,c.byref(rect)): raise RuntimeError('Could not read identification window bounds')
        ww=rect.right-rect.left; hh=rect.bottom-rect.top
        user.SetWindowPos.argtypes=[w.HWND,w.HWND,c.c_int,c.c_int,c.c_int,c.c_int,w.UINT]; user.SetWindowPos.restype=w.BOOL
        if not user.SetWindowPos(hwnd,None,x+(width-ww)//2,y+(height-hh)//2,0,0,0x0001|0x0004|0x0010): raise RuntimeError('Could not position identification window')
        logging.info('Native identify placement: %s at (%s,%s)',name,x,y)
    finally:
        dpi(old)
