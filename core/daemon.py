import ctypes
from ctypes import wintypes
import os
import socket
import subprocess
import sys
import threading
import time
import keyboard
from PIL import Image, ImageDraw
import pystray

from core.platform import register_hotkey

MAIN_SCRIPT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "main.py"))
MENU_HOTKEY = "ctrl+alt+m"
QUIT_HOTKEY = "ctrl+alt+q"
UDP_PORT = 47321
ERROR_ALREADY_EXISTS = 183

_last_trigger_ts = 0.0

# Win32 API constants
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
JobObjectExtendedLimitInformation = 9
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_NOREPEAT = 0x4000
WM_HOTKEY = 0x0312
VK_Q = 0x51
HOTKEY_ID_QUIT = 9999

_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_user32 = ctypes.WinDLL("user32", use_last_error=True)
_mutex_handle = None
_job_handle = None


class _IO_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("ReadOperationCount", ctypes.c_uint64),
        ("WriteOperationCount", ctypes.c_uint64),
        ("OtherOperationCount", ctypes.c_uint64),
        ("ReadTransferCount", ctypes.c_uint64),
        ("WriteTransferCount", ctypes.c_uint64),
        ("OtherTransferCount", ctypes.c_uint64),
    ]


class _JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", ctypes.c_int64),
        ("PerJobUserTimeLimit", ctypes.c_int64),
        ("LimitFlags", wintypes.DWORD),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", wintypes.DWORD),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", wintypes.DWORD),
        ("SchedulingClass", wintypes.DWORD),
    ]


class _JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", _JOBOBJECT_BASIC_LIMIT_INFORMATION),
        ("IoInfo", _IO_COUNTERS),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


def _init_process_job():
    global _job_handle
    if _job_handle is not None:
        return

    job = _kernel32.CreateJobObjectW(None, None)
    if not job:
        return

    info = _JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
    info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE

    ok = _kernel32.SetInformationJobObject(
        job,
        JobObjectExtendedLimitInformation,
        ctypes.byref(info),
        ctypes.sizeof(info),
    )
    if ok:
        _kernel32.AssignProcessToJobObject(job, _kernel32.GetCurrentProcess())
        _job_handle = job
    else:
        _kernel32.CloseHandle(job)


def acquire_single_instance(name: str = "Local\\MTOOL_Daemon_Mutex") -> bool:
    global _mutex_handle
    _init_process_job()

    handle = _kernel32.CreateMutexW(None, False, name)
    if not handle:
        return True
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        _kernel32.CloseHandle(handle)
        return False
    _mutex_handle = handle
    return True


def _send_udp(payload: str) -> bool:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(0.08)
    try:
        sock.sendto(payload.encode("utf-8"), ("127.0.0.1", UDP_PORT))
        data, _ = sock.recvfrom(64)
        return data == b"OK"
    except OSError:
        return False
    finally:
        sock.close()


def _trigger(action: str, arg: str = ""):
    global _last_trigger_ts
    payload = f"{action}:{arg}"
    if _send_udp(payload):
        return

    # Prevent double-clicking the tray icon or double-pressing the hotkey
    # while the first console instance is still starting up (700 ms)
    now = time.monotonic()
    if now - _last_trigger_ts < 0.7:
        return
    _last_trigger_ts = now

    env = os.environ.copy()
    if getattr(sys, "frozen", False):
        env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
        cmd = [sys.executable, "repl", action, arg]
    else:
        cmd = [sys.executable, MAIN_SCRIPT, "repl", action, arg]

    subprocess.Popen(cmd, env=env, creationflags=subprocess.CREATE_NEW_CONSOLE)


def _trigger_silent(module):
    args = getattr(module, "SILENT_HOTKEY_ARGS", ["save"])
    threading.Thread(target=module.run, args=(args,), daemon=True).start()


def open_menu():
    _trigger("MENU")


def register_hotkeys(tools):
    register_hotkey(MENU_HOTKEY, open_menu)

    for name, module in tools.items():
        hotkey = getattr(module, "HOTKEY", None)
        if not hotkey:
            continue

        if getattr(module, "SILENT_HOTKEY", False):
            register_hotkey(hotkey, lambda m=module: _trigger_silent(m))
        elif getattr(module, "HOTKEY_PREFILL", False):
            register_hotkey(hotkey, lambda n=name: _trigger("PREFILL", f"{n} "))
        else:
            register_hotkey(hotkey, lambda n=name: _trigger("RUN", n))


def _create_tray_icon():
    img = Image.new("RGB", (64, 64), color="#000000")
    draw = ImageDraw.Draw(img)
    draw.rectangle([2, 2, 61, 61], outline="#7A0303", width=4)
    draw.line([(16, 48), (16, 16), (32, 34), (48, 16), (48, 48)], fill="#f04bda", width=5)
    return img


def _kill_all_children():
    global _job_handle
    if _job_handle:
        try:
            _kernel32.TerminateJobObject(_job_handle, 0)
            _kernel32.CloseHandle(_job_handle)
        except Exception:
            pass
        _job_handle = None

    if getattr(sys, "frozen", False):
        exe_name = os.path.basename(sys.executable)
        my_pid = os.getpid()
        subprocess.run(
            ["taskkill", "/F", "/T", "/FI", f"PID ne {my_pid}", "/IM", exe_name],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )


def _force_exit(tray_icon=None):
    _send_udp("QUIT:")
    try:
        keyboard.unhook_all()
    except Exception:
        pass
    _kill_all_children()
    if tray_icon is not None:
        try:
            tray_icon.visible = False
            tray_icon.stop()
        except Exception:
            pass
    os._exit(0)


def _native_quit_listener(tray_icon):
    """Listens for Ctrl+Alt+Q directly via Win32 RegisterHotKey in its own thread."""
    if not _user32.RegisterHotKey(None, HOTKEY_ID_QUIT, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, VK_Q):
        return
    msg = wintypes.MSG()
    try:
        while _user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
            if msg.message == WM_HOTKEY and msg.wParam == HOTKEY_ID_QUIT:
                _force_exit(tray_icon)
                break
    finally:
        _user32.UnregisterHotKey(None, HOTKEY_ID_QUIT)


def wait_quit():
    tray_icon = None

    def on_open(icon, item):
        open_menu()

    def on_exit(icon, item):
        _force_exit(icon)

    menu = pystray.Menu(
        pystray.MenuItem("Open MTOOL (Ctrl+Alt+M)", on_open, default=True),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quit Daemon (Ctrl+Alt+Q)", on_exit),
    )

    tray_icon = pystray.Icon("MTOOL", _create_tray_icon(), "MTOOL Daemon", menu)
    threading.Thread(target=_native_quit_listener, args=(tray_icon,), daemon=True).start()
    tray_icon.run()