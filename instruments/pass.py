import secrets
import string
import uuid

NAME = "pass"
HOTKEY = "ctrl+alt+p"
HOTKEY_PREFILL = True
DESCRIPTION = "Generate secure passwords, PINs, or UUIDs (pass [len|pin <len>|uuid])"


def run(args):
    if not args:
        length = 16
        alphabet = string.ascii_letters + string.digits + "!@#$%^&*-_"
        pwd = "".join(secrets.choice(alphabet) for _ in range(length))
        print(f"Password ({length}): {pwd}")
        return

    mode = args[0].lower()

    if mode == "uuid":
        print(f"UUID4: {uuid.uuid4()}")
        return

    if mode == "pin":
        length = 6
        if len(args) > 1 and args[1].isdigit():
            length = max(4, min(32, int(args[1])))
        pin = "".join(secrets.choice(string.digits) for _ in range(length))
        print(f"PIN ({length}): {pin}")
        return

    if mode.isdigit():
        length = max(6, min(128, int(mode)))
        alphabet = string.ascii_letters + string.digits + "!@#$%^&*-_"
        pwd = "".join(secrets.choice(alphabet) for _ in range(length))
        print(f"Password ({length}): {pwd}")
        return

    print("Usage: pass [length] | pass pin [length] | pass uuid")