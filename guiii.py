import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from tkinter import font as tkFont
from PIL import Image, ImageTk
import threading
import scanner
from monitor import Monitor
import os
import pkgutil
import io

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("VigilScan")
        self.root.attributes('-fullscreen', True)

        # === Background Image (loaded from package data) ===
        try:
            data = pkgutil.get_data("vigilscan", "/home/sharon/oldscan/oldav/assets/j.jpg")
            if data:
                img = Image.open(io.BytesIO(data)).resize((1920, 1080))
                self.bg_photo = ImageTk.PhotoImage(img)
            else:
                self.bg_photo = None
        except Exception as e:
            print(f"[!] Could not load background: {e}")
            self.bg_photo = None

        self.canvas = tk.Canvas(self.root, highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        if self.bg_photo:
            self.canvas.create_image(0, 0, anchor="nw", image=self.bg_photo)

        # === Theme Colors ===
        self.primary_blue = "#1E3A8A"
        self.accent_yellow = "#FFD700"
        self.light_blue = "#E0F2FE"

        self.button_font = tkFont.Font(family="Segoe UI", size=13, weight="bold")
        self.header_font = tkFont.Font(family="Segoe UI Black", size=28)

        # === Top Header ===
        header_frame = tk.Frame(self.canvas, bg=self.primary_blue, height=70)
        header_frame.place(relx=0, rely=0, relwidth=1)

        tk.Label(header_frame, text=" V I G I L S 🌙  A N ",
                 fg=self.accent_yellow, bg=self.primary_blue,
                 font=self.header_font).pack(side=tk.LEFT, padx=20)

        # Auto-Quarantine toggle
        self.q_var = tk.BooleanVar(value=False)
        tk.Checkbutton(header_frame, text="Auto-Quarantine", variable=self.q_var,
                       fg=self.accent_yellow, bg=self.primary_blue,
                       selectcolor=self.primary_blue, font=self.button_font,
                       activebackground=self.primary_blue, activeforeground=self.accent_yellow
                       ).pack(side=tk.LEFT, padx=20)

        # Show Logs Button
        show_logs_btn = tk.Button(header_frame, text="📜 Show Logs",
                                  fg=self.primary_blue, bg=self.accent_yellow,
                                  font=self.button_font, relief="flat",
                                  command=self.show_logs)
        show_logs_btn.pack(side=tk.LEFT, padx=10)
        self.add_glow_effect(show_logs_btn)

        # Exit button (Top-Right)
        exit_btn = tk.Button(header_frame, text="EXIT ✖",
                             fg="white", bg="red", font=self.button_font,
                             command=self.exit_app, relief="flat", padx=10, pady=5)
        exit_btn.pack(side=tk.RIGHT, padx=15, pady=10)
        self.add_glow_effect(exit_btn, glow_color="#ff6666")

        # === Feature Buttons ===
        btn_frame = tk.Frame(self.canvas, bg=self.light_blue)
        btn_frame.place(relx=0.02, rely=0.12)

        def make_button(text, cmd):
            btn = tk.Button(btn_frame, text=text, command=cmd,
                            font=self.button_font, fg=self.primary_blue,
                            bg=self.accent_yellow, relief="flat",
                            padx=20, pady=12, bd=2, highlightthickness=2,
                            highlightbackground=self.primary_blue)
            btn.pack(fill=tk.X, pady=6)
            self.add_glow_effect(btn)
            return btn

        make_button("🗂 Scan File", self.scan_file)
        make_button("📂 Scan Folder", self.scan_folder)
        self.start_btn = make_button("▶ Start Monitor", self.start_monitor)
        self.stop_btn = make_button("⏹ Stop Monitor", self.stop_monitor)
        make_button("➕ Add Signature", self.add_signature)

        # === Resizable & Detachable Panels ===
        self.paned = ttk.PanedWindow(self.canvas, orient=tk.VERTICAL)
        self.paned.place(relx=0.25, rely=0.12, relwidth=0.73, relheight=0.85)

        # Detection Panel
        self.detect_frame = tk.Frame(self.paned, bg=self.light_blue)
        self.add_detach_button(self.detect_frame, "Detection Panel")
        self.log_text = tk.Text(self.detect_frame, wrap=tk.WORD,
                                bg="white", fg="black",
                                font=("Consolas", 11))
        scroll1 = tk.Scrollbar(self.detect_frame, command=self.log_text.yview)
        self.log_text.config(yscrollcommand=scroll1.set)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll1.pack(side=tk.RIGHT, fill=tk.Y)
        self.paned.add(self.detect_frame, weight=3)

        # Monitor Panel
        self.monitor_frame = tk.Frame(self.paned, bg=self.light_blue)
        self.add_detach_button(self.monitor_frame, "Monitor Panel")
        self.mon_status = tk.StringVar(value="Idle")
        tk.Label(self.monitor_frame, textvariable=self.mon_status,
                 fg=self.primary_blue, bg=self.light_blue,
                 font=self.button_font).pack(anchor="w", pady=10, padx=10)
        self.paned.add(self.monitor_frame, weight=1)

        self.monitor = None

    # === Helper UI methods (glow, detach, etc.) remain unchanged ===
    def add_glow_effect(self, widget, glow_color=None):
        normal_bg = widget.cget("bg")
        normal_hl = widget.cget("highlightbackground") if "highlightbackground" in widget.keys() else normal_bg
        if not glow_color:
            glow_color = "#FFD700"

        def on_enter(e):
            widget.config(bg=glow_color, highlightbackground=glow_color)

        def on_leave(e):
            widget.config(bg=normal_bg, highlightbackground=normal_hl)

        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)

    def add_detach_button(self, frame, title):
        btn = tk.Button(frame, text="⧉", bg=self.accent_yellow, fg=self.primary_blue,
                        font=("Segoe UI", 10, "bold"), relief="flat",
                        command=lambda: self.detach_panel(frame, title))
        btn.pack(anchor="ne", pady=2, padx=2)
        self.add_glow_effect(btn)

    def detach_panel(self, panel_frame, title):
        self.paned.forget(panel_frame)
        new_win = tk.Toplevel(self.root)
        new_win.title(title)
        panel_frame.pack(fill=tk.BOTH, expand=True)
        new_win.protocol("WM_DELETE_WINDOW", lambda: self.attach_panel(new_win, panel_frame))

    def attach_panel(self, win, panel_frame):
        win.destroy()
        self.paned.add(panel_frame, weight=3 if panel_frame == self.detect_frame else 1)

    # === Core functions (logging, scanning, monitor, etc.) stay the same ===
    def append_log(self, text):
        self.log_text.insert(tk.END, text + "\n")
        self.log_text.see(tk.END)

    def show_logs(self):
        log_win = tk.Toplevel(self.root)
        log_win.title("Detection Logs")
        log_win.geometry("800x500")
        txt = tk.Text(log_win, wrap=tk.WORD, bg="white", fg="black", font=("Consolas", 11))
        scroll = tk.Scrollbar(log_win, command=txt.yview)
        txt.config(yscrollcommand=scroll.set)
        txt.insert(tk.END, self.log_text.get("1.0", tk.END))
        txt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

    def scan_file(self):
        p = filedialog.askopenfilename()
        if not p: return
        threading.Thread(target=self._scan_file_job, args=(p,), daemon=True).start()

    def _scan_file_job(self, p):
        status, details = scanner.scan_file(p)
        if status == "INFECTED":
            self.append_log(f"[DETECTED] {p} -> {details}")
            if self.q_var.get():
                q = scanner.quarantine_file(p)
                if q:
                    self.append_log(f"[QUARANTINED] {p} -> {q}")
        elif status == "CLEAN":
            self.append_log(f"[CLEAN] {p}")

    def scan_folder(self):
        folder = filedialog.askdirectory()
        if not folder: return
        threading.Thread(target=self._scan_folder_job, args=(folder,), daemon=True).start()

    def _scan_folder_job(self, folder):
        results = scanner.scan_path(folder)
        for fp, (status, details) in results.items():
            if status == "INFECTED":
                self.append_log(f"[DETECTED] {fp} -> {details}")
                if self.q_var.get():
                    q = scanner.quarantine_file(fp)
                    if q:
                        self.append_log(f"[QUARANTINED] {fp} -> {q}")
            elif status == "CLEAN":
                self.append_log(f"[CLEAN] {fp}")

    def start_monitor(self):
        folder = filedialog.askdirectory() or "."
        self.monitor = Monitor(folder, callback=self._monitor_cb,
                               auto_quarantine=self.q_var.get())
        self.monitor.start()
        self.mon_status.set(f"Monitoring: {folder}")

    def stop_monitor(self):
        if self.monitor:
            self.monitor.stop()
            self.monitor = None
        self.mon_status.set("Idle")

    def _monitor_cb(self, path, status, details):
        self.root.after(1, lambda: self.append_log(f"[MONITOR] {path} -> {status}"))

    def add_signature(self):
        s = simpledialog.askstring("Add Signature", "Enter signature:")
        if s:
            with open(scanner.SIGNATURES_FILE, "a") as f:
                f.write(s + "\n")
            self.append_log(f"[SIGNATURE ADDED] {s}")

    def exit_app(self):
        if messagebox.askyesno("Exit VigiScan", "Are you sure you want to exit?"):
            self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()
