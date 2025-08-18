# scanner.py
import os
import hashlib
import shutil
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SIGNATURES_FILE = os.path.join(BASE_DIR, "signatures.txt")
HASHES_FILE = os.path.join(BASE_DIR, "hashes.txt")
QUARANTINE_DIR = os.path.join(BASE_DIR, "quarantine")
LOG_FILE = os.path.join(BASE_DIR, "scan.log")

os.makedirs(QUARANTINE_DIR, exist_ok=True)

# --- Loaders ------------------------------------------------
def load_signatures():
    """
    Supported signature formats (one per line):
    - TEXT:<pattern>
    - HEX:<hexbytes>    (no 0x, spaces optional)
    - <plain pattern>   (treated as TEXT)
    Returns list of tuples: (type, pattern) where type is "TEXT" or "HEX"
    """
    sigs = []
    if not os.path.exists(SIGNATURES_FILE):
        return sigs
    with open(SIGNATURES_FILE, "r", encoding="utf-8", errors="ignore") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if ":" in line:
                t, rest = line.split(":", 1)
                t = t.strip().upper()
                if t == "HEX":
                    pat = rest.strip().replace(" ", "").lower()
                    if pat:
                        sigs.append(("HEX", pat))
                        continue
                elif t == "TEXT":
                    pat = rest.strip()
                    if pat:
                        sigs.append(("TEXT", pat))
                        continue
            # fallback plain text
            sigs.append(("TEXT", line))
    return sigs

def load_hashes():
    hashes = set()
    if not os.path.exists(HASHES_FILE):
        return hashes
    with open(HASHES_FILE, "r", encoding="utf-8", errors="ignore") as f:
        for raw in f:
            line = raw.strip().lower()
            if not line or line.startswith("#"):
                continue
            if ":" in line:
                _, hv = line.split(":", 1)
                hashes.add(hv.strip())
            else:
                hashes.add(line)
    return hashes

# --- Utilities ----------------------------------------------
def md5sum(path):
    h = hashlib.md5()
    try:
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(8192), b""):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return None

def _log(line):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"{ts} {line}\n")
    except Exception:
        pass

def quarantine_file(path):
    """Move file into quarantine; return destination path or None"""
    if not os.path.exists(path):
        return None
    try:
        name = os.path.basename(path)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest = os.path.join(QUARANTINE_DIR, f"{stamp}_{name}")
        shutil.move(path, dest)
        _log(f"QUARANTINE {path} -> {dest}")
        return dest
    except Exception as e:
        _log(f"QUARANTINE_FAIL {path} -> {e}")
        return None

# --- Scanning API -------------------------------------------
def scan_file(path, signatures=None, hashes=None):
    """
    Scan a single file.
    Returns: (status, details)
      status = "INFECTED", "CLEAN", "ERROR", or "MISSING"
      details = list of detection strings (when INFECTED), or error message list
    IMPORTANT: returns [] for details when CLEAN.
    """
    if signatures is None:
        signatures = load_signatures()
    if hashes is None:
        hashes = load_hashes()

    if not os.path.exists(path):
        return "MISSING", [f"Not found: {path}"]

    try:
        with open(path, "rb") as f:
            data = f.read()
    except Exception as e:
        return "ERROR", [f"Read error: {e}"]

    data_hex = data.hex().lower()
    try:
        data_text = data.decode("utf-8", errors="ignore").lower()
    except Exception:
        data_text = ""

    detections = []

    # signature checks
    for stype, pattern in signatures:
        if stype == "HEX":
            pat = pattern.replace(" ", "").lower()
            if pat and pat in data_hex:
                detections.append(f"SIG_HEX:{pattern}")
        else:  # TEXT
            pat = pattern.lower()
            if pat and pat in data_text:
                detections.append(f"SIG_TEXT:{pattern}")

    # hash check (md5)
    h = md5sum(path)
    if h and h.lower() in hashes:
        detections.append(f"HASH_MD5:{h.lower()}")

    if detections:
        _log(f"DETECTED {path} -> {detections}")
        return "INFECTED", detections

    _log(f"CLEAN {path}")
    return "CLEAN", []

def scan_path(path, signatures=None, hashes=None, progress_cb=None):
    """
    Scan a file or directory recursively.
    Returns dict: {file_path: (status, details)} only for files scanned.
      Note: files with CLEAN are included with status "CLEAN" and empty details.
    progress_cb(optional) receives fraction 0..1
    """
    if signatures is None:
        signatures = load_signatures()
    if hashes is None:
        hashes = load_hashes()

    results = {}
    if os.path.isfile(path):
        results[path] = scan_file(path, signatures, hashes)
        return results

    # directory
    total = 0
    for _, _, files in os.walk(path):
        total += len(files)
    seen = 0
    for root, _, files in os.walk(path):
        for name in files:
            fp = os.path.join(root, name)
            results[fp] = scan_file(fp, signatures, hashes)
            seen += 1
            if progress_cb and total:
                try:
                    progress_cb(seen / total)
                except Exception:
                    pass
    return results
