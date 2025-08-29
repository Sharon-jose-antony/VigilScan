import pyfiglet
from colorama import Fore, Style

def show_banner():
    try:
        # Figlet banner
        banner = pyfiglet.figlet_format("VigilScan", font="big")
        print(Fore.CYAN + banner + Style.RESET_ALL)
    except Exception:
        # Fallback if pyfiglet not installed
        print(Fore.CYAN + "=== VIGILSCAN ===" + Style.RESET_ALL)

    print(Fore.MAGENTA + "          🌙 Secure. Smart. Vigilant. 👁️" + Style.RESET_ALL)
    print("=" * 70)
