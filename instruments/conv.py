NAME = "conv"
HOTKEY = None
DESCRIPTION = "Convert units & bases (conv 100 km mi | conv 32 c f | conv 255 hex)"

LINEAR_UNITS = {
    # Length (base: meters)
    "mm": ("len", 0.001), "cm": ("len", 0.01), "m": ("len", 1.0), "km": ("len", 1000.0),
    "in": ("len", 0.0254), "ft": ("len", 0.3048), "yd": ("len", 0.9144), "mi": ("len", 1609.344),
    # Mass (base: grams)
    "mg": ("mass", 0.001), "g": ("mass", 1.0), "kg": ("mass", 1000.0),
    "oz": ("mass", 28.349523), "lb": ("mass", 453.59237),
    # Data (base: bytes)
    "b": ("data", 1.0), "kb": ("data", 1024.0), "mb": ("data", 1024.0 ** 2),
    "gb": ("data", 1024.0 ** 3), "tb": ("data", 1024.0 ** 4),
    # Speed (base: m/s)
    "ms": ("spd", 1.0), "kmh": ("spd", 1 / 3.6), "mph": ("spd", 0.44704), "kn": ("spd", 0.514444),
}


def _convert_temp(val, src, dst):
    if src == "c":
        c = val
    elif src == "f":
        c = (val - 32) * 5 / 9
    elif src == "k":
        c = val - 273.15
    else:
        return None

    if dst == "c":
        return c
    if dst == "f":
        return c * 9 / 5 + 32
    if dst == "k":
        return c + 273.15
    return None


def run(args):
    if len(args) == 2 and args[1].lower() in ("hex", "bin", "oct", "dec"):
        raw, target = args[0].lower(), args[1].lower()
        try:
            num = int(raw, 0)
            out = {"hex": hex(num), "bin": bin(num), "oct": oct(num), "dec": str(num)}[target]
            print(f"{args[0]} -> {out}")
        except ValueError:
            print("Invalid integer for base conversion.")
        return

    if len(args) != 3:
        print("Usage: conv <value> <from> <to>  (e.g. conv 10 km mi, conv 25 c f, conv 255 hex)")
        return

    try:
        val = float(args[0].replace(",", "."))
    except ValueError:
        print("Invalid number.")
        return

    src, dst = args[1].lower(), args[2].lower()

    if src in ("c", "f", "k") and dst in ("c", "f", "k"):
        res = _convert_temp(val, src, dst)
        print(f"{val:g} {src.upper()} = {res:.2f} {dst.upper()}")
        return

    if src in LINEAR_UNITS and dst in LINEAR_UNITS:
        cat_s, mul_s = LINEAR_UNITS[src]
        cat_d, mul_d = LINEAR_UNITS[dst]
        if cat_s != cat_d:
            print(f"Cannot convert {src} ({cat_s}) to {dst} ({cat_d}).")
            return
        res = val * mul_s / mul_d
        print(f"{val:g} {src} = {res:.4g} {dst}")
        return

    print(f"Unsupported units: {src} -> {dst}")