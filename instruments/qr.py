NAME = "qr"
HOTKEY = None
DESCRIPTION = "Render a scannable ASCII/Unicode QR code in terminal (qr <url_or_text>)"

# Parameters for versions 1 (21x21) and 2 (25x25) with error correction level L
VERSIONS = [
    {"ver": 1, "size": 21, "data_cw": 19, "ec_cw": 7, "align": []},
    {"ver": 2, "size": 25, "data_cw": 34, "ec_cw": 10, "align": [6, 18]},
]


def _gf_mul(a: int, b: int) -> int:
    res = 0
    while b:
        if b & 1:
            res ^= a
        a <<= 1
        if a & 0x100:
            a ^= 0x11D
        b >>= 1
    return res


def _rs_encode(data: list[int], ec_count: int) -> list[int]:
    gen = [1]
    for i in range(ec_count):
        new_gen = [0] * (len(gen) + 1)
        factor = _gf_mul(1, 1)
        for _ in range(i):
            factor = _gf_mul(factor, 2)
        for j, coeff in enumerate(gen):
            new_gen[j] ^= coeff
            new_gen[j + 1] ^= _gf_mul(coeff, factor)
        gen = new_gen

    rem = list(data) + [0] * ec_count
    for i in range(len(data)):
        coef = rem[i]
        if coef != 0:
            for j in range(1, len(gen)):
                rem[i + j] ^= _gf_mul(gen[j], coef)
    return rem[len(data):]


def _encode_bytes(payload: bytes):
    for cfg in VERSIONS:
        if len(payload) + 2 <= cfg["data_cw"]:
            break
    else:
        return None, None

    bits = [0, 1, 0, 0]  # Byte mode (0100)
    length = len(payload)
    for i in range(7, -1, -1):
        bits.append((length >> i) & 1)
    for byte in payload:
        for i in range(7, -1, -1):
            bits.append((byte >> i) & 1)

    max_bits = cfg["data_cw"] * 8
    bits.extend([0] * min(4, max_bits - len(bits)))
    while len(bits) % 8:
        bits.append(0)

    codewords = [
        int("".join(str(b) for b in bits[i : i + 8]), 2)
        for i in range(0, len(bits), 8)
    ]
    pad_bytes = (0xEC, 0x11)
    idx = 0
    while len(codewords) < cfg["data_cw"]:
        codewords.append(pad_bytes[idx % 2])
        idx += 1

    ec = _rs_encode(codewords, cfg["ec_cw"])
    return cfg, codewords + ec


def _build_matrix(cfg: dict, full_codewords: list[int]) -> list[list[int]]:
    n = cfg["size"]
    grid = [[-1] * n for _ in range(n)]
    reserved = [[False] * n for _ in range(n)]

    def set_mod(r: int, c: int, val: int):
        grid[r][c] = val
        reserved[r][c] = True

    def place_finder(r0: int, c0: int):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = r0 + dr, c0 + dc
                if 0 <= r < n and 0 <= c < n:
                    in_outer = 0 <= dr <= 6 and 0 <= dc <= 6
                    on_border = dr in (0, 6) or dc in (0, 6)
                    in_center = 2 <= dr <= 4 and 2 <= dc <= 4
                    set_mod(r, c, 1 if (in_outer and (on_border or in_center)) else 0)

    place_finder(0, 0)
    place_finder(0, n - 7)
    place_finder(n - 7, 0)

    if cfg["align"]:
        c_pos = cfg["align"][-1]
        for dr in range(-2, 3):
            for dc in range(-2, 3):
                val = 1 if (max(abs(dr), abs(dc)) in (0, 2)) else 0
                set_mod(c_pos + dr, c_pos + dc, val)

    for i in range(8, n - 8):
        set_mod(6, i, 1 if i % 2 == 0 else 0)
        set_mod(i, 6, 1 if i % 2 == 0 else 0)

    set_mod(n - 8, 8, 1)  # Dark module

    # Reserve space for format info (mask 0, level L -> 111011111000100)
    fmt_bits = [1, 1, 1, 0, 1, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0]
    coords1 = [(8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8),
               (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8)]
    coords2 = [(n - 1, 8), (n - 2, 8), (n - 3, 8), (n - 4, 8), (n - 5, 8), (n - 6, 8), (n - 7, 8),
               (8, n - 8), (8, n - 7), (8, n - 6), (8, n - 5), (8, n - 4), (8, n - 3), (8, n - 2), (8, n - 1)]
    for idx, bit in enumerate(fmt_bits):
        r1, c1 = coords1[idx]
        r2, c2 = coords2[idx]
        set_mod(r1, c1, bit)
        set_mod(r2, c2, bit)

    # Zigzag data bit placement + mask (r + c) % 2 == 0
    bit_stream = []
    for cw in full_codewords:
        for i in range(7, -1, -1):
            bit_stream.append((cw >> i) & 1)

    bit_idx = 0
    col = n - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(n - 1, -1, -1) if upward else range(n)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not reserved[r][c]:
                    b = bit_stream[bit_idx] if bit_idx < len(bit_stream) else 0
                    bit_idx += 1
                    grid[r][c] = b ^ (1 if (r + c) % 2 == 0 else 0)
        upward = not upward
        col -= 2

    return grid


def _render_unicode(grid: list[list[int]]):
    n = len(grid)
    quiet = 2
    padded = [[0] * (n + quiet * 2) for _ in range(quiet)]
    for row in grid:
        padded.append([0] * quiet + row + [0] * quiet)
    padded.extend([[0] * (n + quiet * 2) for _ in range(quiet)])

    # Invert for dark terminal background (white quiet zone, black modules)
    h = len(padded)
    for r in range(0, h, 2):
        line = []
        for c in range(len(padded[0])):
            top = padded[r][c]
            bot = padded[r + 1][c] if r + 1 < h else 0
            if top == 0 and bot == 0:
                line.append("█")
            elif top == 0 and bot == 1:
                line.append("▀")
            elif top == 1 and bot == 0:
                line.append("▄")
            else:
                line.append(" ")
        print("".join(line))


def run(args):
    if not args:
        print("Usage: qr <text or short URL>  (max ~32 chars)")
        return

    text = " ".join(args).strip()
    cfg, codewords = _encode_bytes(text.encode("utf-8"))
    if cfg is None:
        print("Text too long for compact terminal QR (max 32 bytes).")
        return

    matrix = _build_matrix(cfg, codewords)
    print()
    _render_unicode(matrix)
    print(f"\nEncoded ({len(text)} chars): {text}")