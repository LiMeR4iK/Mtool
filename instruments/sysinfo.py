import ctypes
from ctypes import wintypes
import os
import shutil
import time

NAME = "sys"
HOTKEY = None
DESCRIPTION = "System resource snapshot (RAM, Disks, CPU cores, Uptime)"


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", wintypes.DWORD),
        ("dwMemoryLoad", wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def _bar(pct, width=20):
    filled = int(round(width * pct / 100))
    return "█" * filled + "░" * (width - filled)


def run(args):
    kernel32 = ctypes.windll.kernel32

    # RAM
    mem = MEMORYSTATUSEX(dwLength=ctypes.sizeof(MEMORYSTATUSEX))
    kernel32.GlobalMemoryStatusEx(ctypes.byref(mem))
    total_gb = mem.ullTotalPhys / (1024 ** 3)
    used_gb = (mem.ullTotalPhys - mem.ullAvailPhys) / (1024 ** 3)
    ram_pct = mem.dwMemoryLoad

    # Uptime
    uptime_sec = kernel32.GetTickCount64() // 1000
    days, rem = divmod(uptime_sec, 86400)
    hours, rem = divmod(rem, 3600)
    mins, _ = divmod(rem, 60)

    print("=== SYSTEM SNAPSHOT ===")
    print(f"CPU Cores : {os.cpu_count() or '?'}")
    print(f"Uptime    : {days}d {hours}h {mins}m")
    print(f"RAM       : [{_bar(ram_pct)}] {ram_pct}% ({used_gb:.1f} / {total_gb:.1f} GB)")
    print("\nDrives:")

    for letter in "CDEFGHIJKLMNOPQRSTUVWXYZ":
        drive = f"{letter}:\\"
        if os.path.exists(drive):
            try:
                total, used, free = shutil.disk_usage(drive)
                pct = int(round(used / total * 100))
                print(
                    f"  {letter}: [{_bar(pct, 16)}] {pct:3d}%  "
                    f"({free / (1024 ** 3):.1f} GB free / {total / (1024 ** 3):.0f} GB)"
                )
            except OSError:
                pass