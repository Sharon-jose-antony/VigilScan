import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from tkinter import font as tkFont
from PIL import Image, ImageTk
import threading
import scanner
from monitor import Monitor
import os

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("VigiScan Antivirus")
        self.root.attributes('-fullscreen', True)

        # === Background Image ===
        try:
            bg_img = Image.open("j.jpg").resize((1920, 1080))
            self.bg_photo = ImageTk.PhotoImage(bg_img)
        except:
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

        tk.Label(header_frame, text="⚡ VigiScan Antivirus ⚡",
                 fg=self.accent_yellow, bg=self.primary_blue,
                 font=self.header_font).pack(side=tk.LEFT, padx=20)

        # Auto-Quarantine toggle
        self.q_var = tk.BooleanVar(value=False)
        tk.Checkbutton(header_frame, text="Auto-Quarantine", variable=self.q_var,
                       fg=self.accent_yellow, bg=self.primary_blue,
                       selectcolor=self.primary_blue, font=self.button_font,
                       activebackground=self.primary_blue, activeforeground=self.accent_yellow
                       ).pack(side=tk.LEFT, padx=20)

        # Exit button (Top-Right)
        exit_btn = tk.Button(header_frame, text="EXIT ✖",
                             fg="white", bg="red", font=self.button_font,
                             command=self.exit_app, relief="flat", padx=10, pady=5)
        exit_btn.pack(side=tk.RIGHT, padx=15, pady=10)

        # === Feature Buttons ===
        btn_frame = tk.Frame(self.canvas, bg=self.light_blue)
        btn_frame.place(relx=0.02, rely=0.12)

        def make_button(text, cmd):
            btn = tk.Button(btn_frame, text=text, command=cmd,
                            font=self.button_font, fg=self.primary_blue,
                            bg=self.accent_yellow, activebackground="#e6c300",
                            activeforeground=self.primary_blue, relief="flat",
                            padx=20, pady=12)
            btn.pack(fill=tk.X, pady=6)
            btn.bind("<Enter>", lambda e: btn.config(bg="#e6c300"))
            btn.bind("<Leave>", lambda e: btn.config(bg=self.accent_yellow))
            return btn

        make_button("🗂 Scan File", self.scan_file)
        make_button("📂 Scan Folder", self.scan_folder)
        self.start_btn = make_button("▶ Start Monitor", self.start_monitor)
        self.stop_btn = make_button("⏹ Stop Monitor", self.stop_monitor)
        make_button("➕ Add Signature", self.add_signature)

        # === Resizable Detection & Monitor Panels ===
        paned = ttk.PanedWindow(self.canvas, orient=tk.VERTICAL)
        paned.place(relx=0.25, rely=0.12, relwidth=0.73, relheight=0.85)

        # Detection Panel
        detect_frame = tk.Frame(paned, bg=self.light_blue)
        self.log_text = tk.Text(detect_frame, wrap=tk.WORD,
                                bg="white", fg="black",
                                font=("Consolas", 11))
        scroll1 = tk.Scrollbar(detect_frame, command=self.log_text.yview)
        self.log_text.config(yscrollcommand=scroll1.set)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll1.pack(side=tk.RIGHT, fill=tk.Y)
        paned.add(detect_frame, weight=3)

        # Monitor Panel
        monitor_frame = tk.Frame(paned, bg=self.light_blue)
        self.mon_status = tk.StringVar(value="Idle")
        tk.Label(monitor_frame, textvariable=self.mon_status,
                 fg=self.primary_blue, bg=self.light_blue,
                 font=self.button_font).pack(anchor="w", pady=10, padx=10)
        paned.add(monitor_frame, weight=1)

        self.monitor = None

    # === Functions ===
    def append_log(self, text):
        self.log_text.insert(tk.END, text + "\n")
        self.log_text.see(tk.END)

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
