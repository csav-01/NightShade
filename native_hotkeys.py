"""Standard Win32 registered shortcuts; no keyboard capture or hooks."""
import ctypes as c
from ctypes import wintypes as w
import threading, queue, logging, time

from hotkeys import MOUSE_KEYS
from polling_hotkeys import PollingHotkeys

class NativeHotkeys:
    def __init__(self):
        self.events=queue.Queue(); self.thread=None; self.tid=0
        self.results={}; self.failure=''; self.keyboard_last_event=None
        self.mouse=PollingHotkeys(events=self.events)
        self.has_mouse=False
        self.stopping=False
    @property
    def last_event(self):
        records = [stamp for stamp in (self.keyboard_last_event, self.mouse.last_event) if stamp is not None]
        return max(records, default=None)

    @property
    def alive(self):
        return bool(self.thread and self.thread.is_alive() and
                    (not self.has_mouse or self.mouse.thread and self.mouse.thread.is_alive()))

    def stop(self):
        self.mouse.stop()
        self.has_mouse=False
        self.stopping=True
        if self.thread and self.thread.is_alive():
            u=c.WinDLL('user32',use_last_error=True)
            u.PostThreadMessageW.argtypes=[w.DWORD,w.UINT,w.WPARAM,w.LPARAM]
            u.PostThreadMessageW.restype=w.BOOL
            if not u.PostThreadMessageW(self.tid,0x12,0,0) and self.thread.is_alive():
                raise RuntimeError(f'Cannot stop hotkey worker: Windows error {c.get_last_error()}')
            self.thread.join(3)
            if self.thread.is_alive(): raise RuntimeError('Hotkey worker did not stop')
        while True:
            try: self.events.get_nowait()
            except queue.Empty: break
    def start(self,bindings):
        self.stop(); ready=threading.Event(); self.results={}; self.failure=''; self.tid=0; self.stopping=False
        self.keyboard_last_event=None
        mouse_bindings = [binding for binding in bindings if binding[2] in MOUSE_KEYS]
        keyboard_bindings = [binding for binding in bindings if binding[2] not in MOUSE_KEYS]
        def run():
            u=None
            try:
                u=c.WinDLL('user32',use_last_error=True); k=c.WinDLL('kernel32'); k.GetCurrentThreadId.restype=w.DWORD
                u.RegisterHotKey.argtypes=[w.HWND,c.c_int,w.UINT,w.UINT]; u.RegisterHotKey.restype=w.BOOL
                u.UnregisterHotKey.argtypes=[w.HWND,c.c_int]; u.UnregisterHotKey.restype=w.BOOL
                u.PeekMessageW.argtypes=[c.POINTER(w.MSG),w.HWND,w.UINT,w.UINT,w.UINT]; u.PeekMessageW.restype=w.BOOL
                u.GetMessageW.argtypes=[c.POINTER(w.MSG),w.HWND,w.UINT,w.UINT]; u.GetMessageW.restype=c.c_int
                msg=w.MSG(); self.tid=k.GetCurrentThreadId(); u.PeekMessageW(c.byref(msg),None,0,0,0)
                for i,m,v in keyboard_bindings:
                    c.set_last_error(0); self.results[i]=0 if u.RegisterHotKey(None,i,m,v) else c.get_last_error() or -1
                    logging.info('RegisterHotKey id=%s result=%s thread=%s',i,self.results[i],self.tid)
                ready.set()
                while True:
                    result=u.GetMessageW(c.byref(msg),None,0,0)
                    if result==-1: raise RuntimeError(f'GetMessageW failed: {c.get_last_error()}')
                    if result==0: break
                    if msg.message==0x312 and self.results.get(int(msg.wParam))==0:
                        self.keyboard_last_event=time.time(); logging.info('Native WM_HOTKEY received: %s',msg.wParam); self.events.put(int(msg.wParam))
            except Exception as exc:
                self.failure=str(exc); logging.exception('Hotkey worker failed')
            finally:
                if u:
                    for i,error in self.results.items():
                        if error==0: u.UnregisterHotKey(None,i)
                ready.set()
        self.thread=threading.Thread(target=run,daemon=True); self.thread.start()
        if not ready.wait(3): raise RuntimeError('Hotkey worker startup timed out')
        if self.failure: raise RuntimeError(self.failure)
        self.has_mouse=bool(mouse_bindings)
        mouse_results={}
        if mouse_bindings:
            try:
                mouse_results=self.mouse.start(mouse_bindings)
            except RuntimeError:
                logging.exception("Mouse shortcut worker could not start")
                mouse_results={i:-1 for i,_,_ in mouse_bindings}
        return {**self.results, **mouse_results}
