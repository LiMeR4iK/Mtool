import ctypes
from ctypes import wintypes
import colorsys

NAME = "color"
HOTKEY = "ctrl+alt+c"
HOTKEY_PREFILL = True
DESCRIPTION = "Convert HEX/RGB colors or pick pixel under cursor (color #hex | r g b | pick)"


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


def _print_color(r, g, b):
    hex_val = f"#{r:02X}{g:02X}{b:02X}"
    h, l, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
    hsl_str = f"hsl({round(h * 360)}, {round(s * 100)}%, {round(l * 100)}%)"
    swatch = f"\033[48;2;{r};{g};{b}m      \033[0m"
    print(f"{swatch}  HEX: {hex_val} | RGB: rgb({r}, {g}, {b}) | HSL: {hsl_str}")


def _pick_screen_pixel():
    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32
    pt = POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    hdc = user32.GetDC(0)
    pixel = gdi32.GetPixel(hdc, pt.x, pt.y)
    user32.ReleaseDC(0, hdc)
    if pixel == -1:
        print("Failed to read pixel color.")
        return
    r = pixel & 0xFF
    g = (pixel >> 8) & 0xFF
    b = (pixel >> 16) & 0xFF
    print(f"Cursor ({pt.x}, {pt.y}):")
    _print_color(r, g, b)


def run(args):
    if not args or args[0].lower() == "pick":
        _pick_screen_pixel()
        return

    if len(args) == 1:
        raw = args[0].lstrip("#")
        if len(raw) == 3:
            raw = "".join(c * 2 for c in raw)
        if len(raw) == 6:
            try:
                r = int(raw[0:2], 16)
                g = int(raw[2:4], 16)
                b = int(raw[4:6], 16)
                _print_color(r, g, b)
                return
            except ValueError:
                pass

    if len(args) == 3:
        try:
            r, g, b = [max(0, min(255, int(x.rstrip(",")))) for x in args]
            _print_color(r, g, b)
            return
        except ValueError:
            pass

    print("Usage: color pick | color #FF5733 | color 255 87 51")