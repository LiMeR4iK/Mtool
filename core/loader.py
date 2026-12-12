import importlib.util
import os
import sys


def _get_instruments_dir():
    if getattr(sys, "frozen", False):
        base_dir = os.path.dirname(sys.executable)
    else:
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    return os.path.join(base_dir, "instruments")


def load_tools():
    tools = {}
    instruments_dir = _get_instruments_dir()

    if not os.path.isdir(instruments_dir):
        os.makedirs(instruments_dir, exist_ok=True)
        return tools

    for filename in sorted(os.listdir(instruments_dir)):
        if not filename.endswith(".py") or filename.startswith("_"):
            continue

        mod_name = filename[:-3]
        file_path = os.path.join(instruments_dir, filename)

        try:
            spec = importlib.util.spec_from_file_location(f"instruments.{mod_name}", file_path)
            if spec is None or spec.loader is None:
                continue
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
        except Exception as exc:
            print(f"Failed to load plugin '{mod_name}': {exc}")
            continue

        if hasattr(module, "NAME") and hasattr(module, "run"):
            if module.NAME in ("help", "exit", "quit", "clear"):
                continue
            tools[module.NAME] = module

    return tools