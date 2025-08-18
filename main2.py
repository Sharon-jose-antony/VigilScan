#!/usr/bin/env python3
import subprocess
import sys
import os

def main():
    script_dir = os.path.dirname(os.path.realpath(__file__))  # Directory where main2.py is
    gui_path = os.path.join(script_dir, "guicc.py")
    cli_path = os.path.join(script_dir, "ui.py")

    print("\n=== VigiScan Launcher ===")
    print("1. Run GUI Mode")
    print("2. Run CLI Mode")
    choice = input("Select mode (1/2): ").strip()

    if choice == "1":
        subprocess.run([sys.executable, gui_path])
    elif choice == "2":
        subprocess.run([sys.executable, cli_path])
    else:
        print("Invalid choice. Exiting.")

if __name__ == "__main__":
    main()
