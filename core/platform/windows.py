import ctypes
from ctypes import wintypes
import os
import keyboard

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

STD_OUTPUT_HANDLE = -11
ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004


class COORD(ctypes.Structure):
    _fields_ = [("X", wintypes.SHORT), ("Y", wintypes.SHORT)]


class SMALL_RECT(ctypes.Structure):
    _fields_ = [
        ("Left", wintypes.SHORT),
        ("Top", wintypes.SHORT),
        ("Right", wintypes.SHORT),
        ("Bottom", wintypes.SHORT),
    ]


class CONSOLE_SCREEN_BUFFER_INFO(ctypes.Structure):
    _fields_ = [
        ("dwSize", COORD),
        ("dwCursorPosition", COORD),
        ("wAttributes", wintypes.WORD),
        ("srWindow", SMALL_RECT),
        ("dwMaximumWindowSize", COORD),
    ]


def setup_console():
    handle = kernel32.GetStdHandle(STD_OUTPUT_HANDLE)
    if not handle or handle == -1:
        return

    mode = wintypes.DWORD()
    if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
        kernel32.SetConsoleMode(handle, mode.value | ENABLE_VIRTUAL_TERMINAL_PROCESSING)

    csbi = CONSOLE_SCREEN_BUFFER_INFO()
    if kernel32.GetConsoleScreenBufferInfo(handle, ctypes.byref(csbi)):
        win_w = csbi.srWindow.Right - csbi.srWindow.Left + 1
        win_h = csbi.srWindow.Bottom - csbi.srWindow.Top + 1
        if win_w > 0 and win_h > 0:
            kernel32.SetConsoleScreenBufferSize(handle, COORD(win_w, win_h))


def clear_screen():
    setup_console()
    os.system("cls")


def register_hotkey(combo, callback):
    keyboard.add_hotkey(combo, callback)


def wait_forever(quit_combo):
    keyboard.wait(quit_combo)


def bring_self_to_front():
    hwnd = kernel32.GetConsoleWindow()
    if not hwnd:
        return

    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)
    else:
        user32.ShowWindow(hwnd, 5)

    user32.keybd_event(0x12, 0, 0, 0)
    user32.SetForegroundWindow(hwnd)
    user32.keybd_event(0x12, 0, 2, 0)
    setup_console()