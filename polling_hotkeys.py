"""Configured shortcut polling using the documented Win32 key-state API."""
import ctypes as c
import threading, queue, logging, time

MODIFIERS = ((1,(0x12,)), (2,(0x11,)), (4,(0x10,)), (8,(0x5b,0x5c)))

class EdgeDetector:
    def __init__(self, bindings):
        self.bindings = tuple(bindings)
        self.previous = None
        self.latched = set()
    def sample(self, down):
        mods = sum(bit for bit, keys in MODIFIERS if any(down(k) for k in keys))
        current = {i for i,m,v in self.bindings if mods == (m & 15) and down(v)}
        held = {i for i,_,v in self.bindings if down(v)}
        self.latched.intersection_update(held)
        hits = sorted(current - self.latched) if self.previous is not None else []
        self.latched.update(current if self.previous is not None else held)
        self.previous = current
        return hits

class PollingHotkeys:
    def __init__(self, events=None):
        self.owns_queue=events is None
        self.events=events if events is not None else queue.Queue(); self.thread=None; self.results={}
        self.failure=''; self.last_event=None; self.cancel=threading.Event()
    def stop(self):
        self.cancel.set()
        if self.thread:
            self.thread.join(3)
            if self.thread.is_alive(): raise RuntimeError('Polling worker did not stop')
        if self.owns_queue:
            while True:
                try: self.events.get_nowait()
                except queue.Empty: break
    def start(self, bindings):
        self.stop()
        self.cancel=threading.Event(); self.failure=''; self.results={}; self.last_event=None
        ready=threading.Event()
        def run():
            try:
                api=c.WinDLL('user32').GetAsyncKeyState
                api.argtypes=[c.c_int]; api.restype=c.c_short
                detector=EdgeDetector(bindings)
                keys={v for _,_,v in bindings} | {k for _,ks in MODIFIERS for k in ks}
                self.results={i:0 for i,_,_ in bindings}
                ready.set()
                while not self.cancel.is_set():
                    states={k:bool(api(k)&0x8000) for k in keys}
                    for i in detector.sample(states.__getitem__):
                        self.last_event=time.time()
                        logging.info('Key-state shortcut received: %s',i)
                        self.events.put(i)
                    self.cancel.wait(0.008)
            except Exception as exc:
                self.failure=str(exc); logging.exception('Polling worker failed')
            finally: ready.set()
        self.thread=threading.Thread(target=run,daemon=True)
        self.thread.start()
        if not ready.wait(3):
            self.stop(); raise RuntimeError('Polling worker startup timed out')
        if self.failure: raise RuntimeError(self.failure)
        return dict(self.results)
