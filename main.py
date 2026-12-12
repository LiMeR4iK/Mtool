import ctypes
import sys

from core.loader import load_tools
from core.repl import run_repl
from core.daemon import acquire_single_instance, register_hotkeys, wait_quit, open_menu


def _attach_console_streams():
    if sys.stdout is None or sys.stderr is None or sys.stdin is None:
        kernel32 = ctypes.windll.kernel32
        if kernel32.GetConsoleWindow() == 0:
            if not kernel32.AttachConsole(0xFFFFFFFF):
                kernel32.AllocConsole()

        if sys.stdout is None:
            sys.stdout = open("CONOUT$", "w", encoding="utf-8", buffering=1)
        if sys.stderr is None:
            sys.stderr = open("CONOUT$", "w", encoding="utf-8", buffering=1)
        if sys.stdin is None:
            sys.stdin = open("CONIN$", "r", encoding="utf-8")


if __name__ == "__main__":
    tools = load_tools()
    mode = sys.argv[1] if len(sys.argv) > 1 else None

    if mode == "repl":
        _attach_console_streams()
        from core.platform import setup_console
        setup_console()
        action = sys.argv[2] if len(sys.argv) >= 3 else "MENU"
        arg = sys.argv[3] if len(sys.argv) >= 4 else ""
        run_repl(tools, initial_action=action, initial_arg=arg)

    elif mode == "run" and len(sys.argv) >= 3:
        _attach_console_streams()
        from core.platform import setup_console
        setup_console()
        name = sys.argv[2]
        if name in tools:
            try:
                tools[name].run(sys.argv[3:])
            except KeyboardInterrupt:
                pass
            except Exception as e:
                print(f"Error in '{name}': {e}")
        else:
            print(f"Unknown command: {name}")

    elif mode == "--replay-worker":
        if "replay" in tools and hasattr(tools["replay"], "ReplayWorker"):
            tools["replay"].ReplayWorker().serve()

    else:
        if not acquire_single_instance():
            open_menu()
            sys.exit(0)
        register_hotkeys(tools)
        open_menu()
        wait_quit()