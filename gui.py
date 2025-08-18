# gui.py
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import scanner
from monitor import Monitor
import os

class App:
    def __init__(self, root):
        self.root = root
        root.title("VigiScan")
        root.geometry("900x600")

        top = ttk.Frame(root); top.pack(fill=tk.X, padx=6, pady=6)
        ttk.Button(top, text="Scan File", command=self.scan_file).pack(side=tk.LEFT, padx=4)
        ttk.Button(top, text="Scan Folder", command=self.scan_folder).pack(side=tk.LEFT, padx=4)
        self.start_btn = ttk.Button(top, text="Start Monitor", command=self.start_monitor); self.start_btn.pack(side=tk.LEFT, padx=4)
        self.stop_btn = ttk.Button(top, text="Stop Monitor", command=self.stop_monitor, state=tk.DISABLED); self.stop_btn.pack(side=tk.LEFT, padx=4)
        self.q_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text="Auto-Quarantine", variable=self.q_var).pack(side=tk.LEFT, padx=10)
        ttk.Button(top, text="Add Signature", command=self.add_signature).pack(side=tk.LEFT, padx=4)

        # Notebook for tabs
        nb = ttk.Notebook(root); nb.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        self.tab_log = ttk.Frame(nb); nb.add(self.tab_log, text="Detections")
        self.tab_monitor = ttk.Frame(nb); nb.add(self.tab_monitor, text="Monitor")
        self.tab_files = ttk.Frame(nb); nb.add(self.tab_files, text="Logs/Quarantine")

        # Log area
        self.log_text = tk.Text(self.tab_log, wrap=tk.WORD, state=tk.NORMAL)
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        # Monitor status
        self.mon_status = tk.StringVar(value="Idle")
        ttk.Label(self.tab_monitor, textvariable=self.mon_status).pack(anchor=tk.W)

        # Logs / Quarantine lists
        self.log_list = tk.Listbox(self.tab_files)
        self.log_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4, pady=4)
        self.quar_list = tk.Listbox(self.tab_files)
        self.quar_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4, pady=4)
        ttk.Button(self.tab_files, text="Refresh", command=self.refresh_file_lists).pack()

        self.monitor = None
        self.monitor_thread = None

        self.refresh_file_lists()

    def append_log(self, text):
        self.log_text.insert(tk.END, text + "\n")
        self.log_text.see(tk.END)

    def scan_file(self):
        p = filedialog.askopenfilename()
        if not p:
            return
        def job():
            status, details = scanner.scan_file(p)
            if status == "INFECTED":
                self.append_log(f"[DETECTED] {p} -> {details}")
                if self.q_var.get():
                    q = scanner.quarantine_file(p)
                    if q:
                        self.append_log(f"[QUARANTINED] {p} -> {q}")
            elif status == "CLEAN":
                self.append_log(f"[CLEAN] {p}")
            else:
                self.append_log(f"[ERROR] {p} -> {details}")
        threading.Thread(target=job, daemon=True).start()

    def scan_folder(self):
        folder = filedialog.askdirectory()
        if not folder:
            return
        def job():
            results = scanner.scan_path(folder, progress_cb=None)
            for fp, (status, details) in results.items():
                if status == "INFECTED":
                    self.append_log(f"[DETECTED] {fp} -> {details}")
                    if self.q_var.get():
                        q = scanner.quarantine_file(fp)
                        if q:
                            self.append_log(f"[QUARANTINED] {fp} -> {q}")
                elif status == "CLEAN":
                    self.append_log(f"[CLEAN] {fp}")
        threading.Thread(target=job, daemon=True).start()

    def start_monitor(self):
        if self.monitor:
            messagebox.showinfo("Monitor", "Already running")
            return
        folder = filedialog.askdirectory() or "."
        self.monitor = Monitor(folder, callback=self._monitor_cb, auto_quarantine=self.q_var.get())
        self.monitor.start()
        self.mon_status.set(f"Monitoring {folder}")
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.append_log(f"[MONITOR] Started on {folder}")

    def stop_monitor(self):
        if not self.monitor:
            return
        self.monitor.stop()
        self.monitor = None
        self.append_log("[MONITOR] Stopped")
        self.mon_status.set("Idle")
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)

    def _monitor_cb(self, path, status, details):
        # runs inside watchdog threads -> we must marshal to main thread
        self.root_after(lambda: self._monitor_ui_update(path, status, details))

    def _monitor_ui_update(self, path, status, details):
        if status == "INFECTED":
            self.append_log(f"[MON DETECTED] {path} -> {details}")
            # quarantining was handled by monitor if auto_quarantine True
            self.refresh_file_lists()
        else:
            # if you want to log cleans from monitor, uncomment:
            # self.append_log(f"[MON CLEAN] {path}")
            pass

    def root_after(self, fn):
        # schedule on main thread
        self.log_text.after(1, fn)

    def add_signature(self):
        s = tk.simpledialog.askstring("Add signature", "Enter signature (TEXT:<text> or HEX:<hex> or plain text):")
        if not s:
            return
        with open(scanner.SIGNATURES_FILE, "a", encoding="utf-8") as f:
            f.write(s.strip() + "\n")
        self.append_log(f"[SIGNATURE ADDED] {s}")
        self.refresh_file_lists()

    def refresh_file_lists(self):
        # logs
        self.log_list.delete(0, tk.END)
        if os.path.exists(scanner.LOG_FILE):
            self.log_list.insert(tk.END, scanner.LOG_FILE)
        # quarantine
        self.quar_list.delete(0, tk.END)
        qd = os.path.join(os.path.dirname(scanner.SIGNATURES_FILE), "quarantine")
        if os.path.exists(qd):
            for name in os.listdir(qd):
                self.quar_list.insert(tk.END, name)

if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()
