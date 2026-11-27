"""Windows integration: single instance, autostart, sounds, DPI."""
import ctypes
import sys
import threading
from pathlib import Path

try:
    import winreg
    import winsound
except ImportError:  # non-Windows
    winreg = winsound = None

APP_NAME = "KegelCoach"
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_mutex = None


def enable_dpi_awareness():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def acquire_single_instance():
    """Return False if another instance is already running."""
    global _mutex
    if not hasattr(ctypes, "windll"):
        return True
    _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "Local\\KegelCoachSingleInstance")
    return ctypes.windll.kernel32.GetLastError() != 183  # ERROR_ALREADY_EXISTS


def _launch_command():
    exe = Path(sys.executable)
    pythonw = exe.with_name("pythonw.exe")
    interpreter = pythonw if pythonw.exists() else exe
    script = Path(__file__).resolve().parent.parent / "main.pyw"
    return f'"{interpreter}" "{script}"'


def set_autostart(enabled):
    if winreg is None:
        return
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, _launch_command())
        else:
            try:
                winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError:
                pass


def beep(frequency=880, duration_ms=120, enabled=True):
    if not enabled or winsound is None:
        return
    threading.Thread(target=winsound.Beep, args=(frequency, duration_ms), daemon=True).start()


def chime(enabled=True):
    if enabled and winsound is not None:
        winsound.PlaySound("SystemExclamation", winsound.SND_ALIAS | winsound.SND_ASYNC)
