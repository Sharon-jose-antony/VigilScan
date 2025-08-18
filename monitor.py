# monitor.py
import time
import threading
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import scanner

class MonitorHandler(FileSystemEventHandler):
    def __init__(self, callback=None, auto_quarantine=False, exclude_dirs=None):
        super().__init__()
        self.callback = callback or (lambda p,s,d: None)
        self.auto_quarantine = auto_quarantine
        self.exclude_dirs = exclude_dirs or ["logs", "quarantine"]

    def _should_scan(self, path):
        ap = path if isinstance(path, str) else str(path)
        for ex in self.exclude_dirs:
            if f"/{ex}/" in ap.replace("\\", "/"):
                return False
        return True

    def _process(self, path):
        if not self._should_scan(path):
            return
        # small delay to avoid partial writes
        time.sleep(0.15)
        status, details = scanner.scan_file(path)
        if status == "INFECTED":
            if self.auto_quarantine:
                scanner.quarantine_file(path)
            # callback receives (path, status, details)
            self.callback(path, status, details)
        else:
            # We choose not to callback for CLEAN to reduce noise,
            # but you can enable if you want.
            pass

    def on_created(self, event):
        if not event.is_directory:
            self._process(event.src_path)

    def on_modified(self, event):
        if not event.is_directory:
            self._process(event.src_path)

class Monitor:
    """
    Monitor runs non-blocking: start() returns immediately, stop() stops cleanly.
    callback signature: callback(path, status, details)
    """
    def __init__(self, folder=".", callback=None, auto_quarantine=False, exclude_dirs=None):
        self.folder = folder
        self.callback = callback or (lambda p,s,d: print(f"[MON] {s} {p} {d}"))
        self.auto_quarantine = auto_quarantine
        self.exclude_dirs = exclude_dirs or ["logs", "quarantine"]
        self.observer = None

    def start(self):
        if self.observer:
            return
        handler = MonitorHandler(callback=self.callback, auto_quarantine=self.auto_quarantine, exclude_dirs=self.exclude_dirs)
        self.observer = Observer()
        self.observer.schedule(handler, self.folder, recursive=True)
        self.observer.start()

    def stop(self):
        if not self.observer:
            return
        self.observer.stop()
        self.observer.join()
        self.observer = None
