# ui.py

import os
import scanner
import monitor
from monitor import Monitor


def main_menu():
    auto_quarantine = False
    monitor_inst = None

    while True:
        print("\n=== V I G I L S 🌙 A N ===")
        print("1) Scan file")
        print("2) Scan folder")
        print("3) Start monitor (real-time)")
        print("4) Stop monitor")
        print(f"5) Toggle Auto-Quarantine (currently: {'ON' if auto_quarantine else 'OFF'})")
        print("6) Add signature")
        print("7) Show log")
        print("8) Exit")
        ch = input("Choose: ").strip()

        if ch == "1":
            p = input("File path: ").strip()
            status, details = scanner.scan_file(p)
            if status == "INFECTED":
                print(f"DETECTED -> {p} : {details}")
                if auto_quarantine:
                    if scanner.quarantine_file(p):
                        print("Quarantined.")
            elif status == "CLEAN":
                print("✅ Clean")
            else:
                print("ERROR:", details)

        elif ch == "2":
            p = input("Folder path: ").strip()
            res = scanner.scan_path(p, progress_cb=None)
            for fp, (status, details) in res.items():
                if status == "INFECTED":
                    print(f"DETECTED -> {fp} : {details}")
                    if auto_quarantine:
                        if scanner.quarantine_file(fp):
                            print("Quarantined:", fp)
                elif status == "CLEAN":
                    print(f"CLEAN -> {fp}")

        elif ch == "3":
            if monitor_inst:
                print("Monitor already running.")
            else:
                folder = input("Folder to watch (default .): ").strip() or "."
                monitor_inst = Monitor(folder, callback=lambda p,s,d: print(f"[MONITOR] {s} -> {p} : {d}"), auto_quarantine=auto_quarantine)
                monitor_inst.start()
                print("Monitor started.")

        elif ch == "4":
            if monitor_inst:
                monitor_inst.stop()
                monitor_inst = None
                print("Monitor stopped.")
            else:
                print("No monitor running.")

        elif ch == "5":
            auto_quarantine = not auto_quarantine
            print("Auto-quarantine is now", "ON" if auto_quarantine else "OFF")

        elif ch == "6":
            sig = input("Enter signature (TEXT:<text> or HEX:<hex> or plain text): ").strip()
            with open(scanner.SIGNATURES_FILE, "a", encoding="utf-8") as f:
                f.write(sig + "\n")
            print("Added.")

        elif ch == "7":
            if os.path.exists(scanner.LOG_FILE):
                with open(scanner.LOG_FILE, "r", encoding="utf-8") as f:
                    print(f.read())
            else:
                print("No log found.")

        elif ch == "8":
            if monitor_inst:
                monitor_inst.stop()
            break

        else:
            print("Invalid option.")
if __name__ == "__main__":
    main_menu()
