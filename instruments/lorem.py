import json
import random

NAME = "lorem"
HOTKEY = None
DESCRIPTION = "Generate placeholder text, words, or JSON (lorem [paragraphs | words <n> | json <n>])"

WORDS = (
    "system", "module", "process", "buffer", "signal", "stream", "socket",
    "packet", "memory", "kernel", "thread", "window", "cursor", "vector",
    "matrix", "render", "shader", "device", "driver", "client", "server",
    "config", "script", "plugin", "engine", "binary", "syntax", "method",
    "object", "string", "number", "status", "output", "source", "target",
    "active", "static", "global", "local", "random", "secure", "simple",
    "direct", "modern", "visual", "custom", "native", "clean", "fast",
)

FIRST_NAMES = ("Alex", "Marta", "Taras", "Olena", "Max", "Nadia", "Bohdan", "Iryna")
LAST_NAMES = ("Koval", "Melnyk", "Shevchenko", "Boyko", "Tkachenko", "Bondar")


def _sentence(min_w=6, max_w=12):
    count = random.randint(min_w, max_w)
    chosen = [random.choice(WORDS) for _ in range(count)]
    chosen[0] = chosen[0].capitalize()
    return " ".join(chosen) + "."


def _paragraph(sentences=4):
    return " ".join(_sentence() for _ in range(sentences))


def run(args):
    if not args:
        print(_paragraph())
        return

    mode = args[0].lower()

    if mode.isdigit():
        count = max(1, min(20, int(mode)))
        print("\n\n".join(_paragraph() for _ in range(count)))
        return

    if mode == "words":
        count = 20
        if len(args) > 1 and args[1].isdigit():
            count = max(1, min(500, int(args[1])))
        print(" ".join(random.choice(WORDS) for _ in range(count)))
        return

    if mode == "json":
        count = 3
        if len(args) > 1 and args[1].isdigit():
            count = max(1, min(50, int(args[1])))
        items = []
        for idx in range(1, count + 1):
            fn = random.choice(FIRST_NAMES)
            ln = random.choice(LAST_NAMES)
            items.append({
                "id": idx,
                "name": f"{fn} {ln}",
                "email": f"{fn.lower()}.{ln.lower()}@example.com",
                "active": random.choice([True, False]),
            })
        print(json.dumps(items, indent=2))
        return

    print("Usage: lorem [paragraphs] | lorem words <n> | lorem json <n>")