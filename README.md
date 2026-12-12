# MTOOL

A lightweight, modular desktop command-line utility suite and hotkey daemon for Windows.  
MTOOL runs silently in the system tray, listens for global hotkeys, and dynamically loads standalone Python plugins without restarting the core application.

## Features

- **System Tray Daemon & Global Hotkeys:** Instant access from anywhere via `Ctrl+Alt+M` (open REPL console) or plugin-specific hotkeys.
- **Zero-Core Plugin Architecture:** Drop any `.py` script into the `instruments/` folder and it is automatically discovered and registered.
- **Silent Hotkey Execution:** Plugins can bind global hotkeys (`SILENT_HOTKEY = True`) to trigger background actions without popping up a console window.
- **Clean Process Management:** Uses Windows Job Objects (`KILL_ON_JOB_CLOSE`) and native Win32 hotkeys (`Ctrl+Alt+Q`) to ensure zero orphaned background workers on exit.
- **Standalone `.exe` Builder:** Includes `build_exe.py` for packaging the core into a portable Windows executable via PyInstaller while keeping `instruments/` external and hot-swappable.

## Built-in Instruments

- **`color`** — Color format converter and palette utility (HEX / RGB / HSL).
- **`conv`** — Unit and data conversion tool.
- **`encode`** — Text encoding, decoding, and hashing utility (Base64, URL, etc.).
- **`lorem`** — Placeholder text (Lorem Ipsum) generator.
- **`mathEquations`** — Quick math expression evaluator and equation solver.
- **`pass`** — Customizable secure password generator.
- **`qr`** — QR code generator from text or URLs.
- **`randomer`** — Random number, choice, and coin-flip generator.
- **`sysinfo`** — Quick system hardware and resource overview.
- **`timer`** — Persistent countdown timers and stopwatch manager.
- **`worldtime`** — Multi-timezone clock lookup.

## Installation & Running from Source

1. Clone the repository:
   ```bash
   git clone https://github.com/LiMeR4iK/MTOOL.git
   cd MTOOL
   ```

2. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Start the MTOOL daemon:
   ```bash
   python main.py
   ```

## Building Standalone `.exe`

To compile MTOOL into a standalone Windows executable:

```bash
python build_exe.py
```

Place the `instruments/` directory next to the generated `MTOOL.exe` so plugins remain editable and extensible without recompiling.

## Creating Custom Plugins

Create a new file in `instruments/my_tool.py` with a `NAME` and a `run(args)` entry point:

```python
NAME = "hello"
HOTKEY = "ctrl+alt+h"        # Optional global hotkey
SILENT_HOTKEY = False        # Set True to run in background without opening console
DESCRIPTION = "Sample plugin"

def run(args):
    print(f"Hello from MTOOL! Args: {args}")
```

## Default Hotkeys

| Hotkey | Action |
| :--- | :--- |
| `Ctrl + Alt + M` | Open / focus MTOOL REPL console |
| `Ctrl + Alt + Q` | Quit MTOOL daemon and terminate all workers |

## License

See [LICENSE](LICENSE) for details.