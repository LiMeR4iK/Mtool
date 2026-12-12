import ast
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
INSTRUMENTS_DIR = os.path.join(ROOT, "instruments")

# Standard base modules that PyInstaller always bundles automatically
BASE_IGNORE = {
    "os", "sys", "time", "datetime", "ctypes", "math", "string",
    "threading", "socket", "subprocess", "importlib", "core", "utils",
}


def collect_plugin_imports() -> list[str]:
    found = set()
    if not os.path.isdir(INSTRUMENTS_DIR):
        return []

    for fname in os.listdir(INSTRUMENTS_DIR):
        if not fname.endswith(".py") or fname.startswith("_"):
            continue
        path = os.path.join(INSTRUMENTS_DIR, fname)
        with open(path, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=fname)

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    found.add(alias.name)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                found.add(node.module)

    return sorted(m for m in found if m.split(".")[0] not in BASE_IGNORE)


def build():
    hidden = collect_plugin_imports()
    print(f"Found plugin dependencies ({len(hidden)}): {', '.join(hidden)}")

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--noconsole",
        "--name", "MTOOL",
        "--clean",
        "--collect-data", "imageio_ffmpeg",
    ]
    for mod in hidden:
        cmd.extend(["--hidden-import", mod])

    cmd.append(os.path.join(ROOT, "main.py"))

    subprocess.run(cmd, check=True)
    print("\nDone! Don't forget to place the instruments/ folder next to dist/MTOOL.exe")


if __name__ == "__main__":
    build()