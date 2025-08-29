#!/usr/bin/env python3

from banner import show_banner
import subprocess
import sys
import os
from monitor import Monitor

show_banner()


def main():
    script_dir = os.path.dirname(os.path.realpath(__file__))  # Directory where main2.py is
    gui_path = os.path.join(script_dir, "guicc.py")
    cli_path = os.path.join(script_dir, "ui.py")

    print("\n=== V I G I L S 🌙 A N ===")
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
