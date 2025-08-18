# main.py
import sys
if len(sys.argv) > 1 and sys.argv[1] == "--cli":
    import ui
    ui.main_menu()
else:
    # default: start GUI
    import gui
