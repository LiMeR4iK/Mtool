import base64
import binascii
import codecs
import urllib.parse

NAME = "encode"
HOTKEY = None
DESCRIPTION = "Encode/decode strings (encode b64|url|hex|rot13 <text> | encode -d <mode> <text>)"


def _process(decode: bool, mode: str, text: str) -> str:
    if mode in ("b64", "base64"):
        if decode:
            padded = text + "=" * (-len(text) % 4)
            return base64.b64decode(padded.encode("utf-8")).decode("utf-8", errors="replace")
        return base64.b64encode(text.encode("utf-8")).decode("ascii")

    if mode == "url":
        if decode:
            return urllib.parse.unquote(text)
        return urllib.parse.quote(text, safe="")

    if mode == "hex":
        if decode:
            cleaned = text.replace(" ", "").removeprefix("0x")
            return bytes.fromhex(cleaned).decode("utf-8", errors="replace")
        return text.encode("utf-8").hex()

    if mode == "rot13":
        return codecs.encode(text, "rot_13")

    raise ValueError(f"Unknown mode: {mode}")


def run(args):
    if len(args) < 2:
        print("Usage:")
        print("  encode <b64|url|hex|rot13> <text>")
        print("  encode -d <b64|url|hex|rot13> <text>")
        return

    decode = False
    if args[0].lower() in ("-d", "--decode", "dec", "decode"):
        decode = True
        args = args[1:]

    if len(args) < 2:
        print("Missing mode or text.")
        return

    mode = args[0].lower()
    text = " ".join(args[1:])

    try:
        result = _process(decode, mode, text)
        print(result)
    except (binascii.Error, ValueError) as e:
        print(f"Error: {e}")