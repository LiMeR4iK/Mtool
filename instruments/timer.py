import ctypes
import json
import msvcrt
import os
import subprocess
import sys
import time
import winsound

NAME = "timer"
HOTKEY = "ctrl+alt+t"
HOTKEY_PREFILL = False
DESCRIPTION = "Live background timers and stopwatches (start, sw, lap, pause, resume, stop)"

MAIN_SCRIPT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "main.py"))
STATE_FILE = os.path.join(os.path.dirname(__file__), "timers_state.json")

# ANSI escape codes
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_LINE = "\033[K"
CLEAR_TO_END = "\033[J"
GREEN = "\033[92m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
MAGENTA = "\033[95m"
DIM = "\033[90m"
RESET = "\033[0m"


def _is_pid_alive(pid):
    if not pid:
        return False
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    handle = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return False
    exit_code = ctypes.c_ulong()
    ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code))
    ctypes.windll.kernel32.CloseHandle(handle)
    return exit_code.value == 259  # STILL_ACTIVE


def _kill_pid(pid):
    if not pid:
        return
    PROCESS_TERMINATE = 0x0001
    handle = ctypes.windll.kernel32.OpenProcess(PROCESS_TERMINATE, False, pid)
    if handle:
        ctypes.windll.kernel32.TerminateProcess(handle, 0)
        ctypes.windll.kernel32.CloseHandle(handle)


def _load_state():
    default_state = {"timers": [], "stopwatches": []}
    if not os.path.exists(STATE_FILE):
        return default_state
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        changed = False
        # Migrate from the old format if the file was saved as a list
        if isinstance(data, list):
            data = {"timers": data, "stopwatches": []}
            changed = True

        now = time.time()
        raw_timers = data.get("timers", [])
        valid_timers = []
        for t in raw_timers:
            if t.get("paused"):
                valid_timers.append(t)
            elif t.get("end_time", 0) > now and _is_pid_alive(t.get("pid")):
                valid_timers.append(t)
            else:
                changed = True

        state = {
            "timers": valid_timers,
            "stopwatches": data.get("stopwatches", []),
        }
        if changed:
            _save_state(state)
        return state
    except Exception:
        return default_state


def _save_state(state):
    tmp_file = f"{STATE_FILE}.{os.getpid()}.tmp"
    with open(tmp_file, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)
    os.replace(tmp_file, STATE_FILE)


def _parse_index(idx_str, items, kind):
    if idx_str is None:
        idx = 0
    elif idx_str.isdigit():
        idx = int(idx_str) - 1
    else:
        return None, f"Invalid {kind} ID."
    if not (0 <= idx < len(items)):
        return None, f"Invalid {kind} ID."
    return idx, None


def _parse_duration(token):
    token = token.strip().lower()
    if not token:
        return None
    multiplier = 1
    if token.endswith("s"):
        token = token[:-1]
    elif token.endswith("m"):
        multiplier = 60
        token = token[:-1]
    elif token.endswith("h"):
        multiplier = 3600
        token = token[:-1]

    try:
        val = float(token)
        return val * multiplier if val > 0 else None
    except ValueError:
        return None


def _format_timer(seconds):
    seconds = max(0, int(seconds + 0.9))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def _format_stopwatch(seconds):
    seconds = max(0.0, seconds)
    h, rem = divmod(int(seconds), 3600)
    m, s = divmod(rem, 60)
    cs = int((seconds - int(seconds)) * 100)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}.{cs:02d}"
    return f"{m:02d}:{s:02d}.{cs:02d}"


def _spawn_worker(seconds, label):
    if getattr(sys, "frozen", False):
        cmd = [sys.executable, "run", NAME, "--worker", str(seconds), label]
    else:
        cmd = [sys.executable, MAIN_SCRIPT, "run", NAME, "--worker", str(seconds), label]

    creation_flags = 0x08000000 | 0x00000008  # CREATE_NO_WINDOW | DETACHED_PROCESS
    proc = subprocess.Popen(cmd, creationflags=creation_flags, close_fds=True)
    return proc.pid


def _background_worker(seconds, label):
    time.sleep(seconds)
    for _ in range(3):
        winsound.Beep(1000, 250)
        time.sleep(0.1)
    flags = 0x00000000 | 0x00000040 | 0x00001000 | 0x00040000
    ctypes.windll.user32.MessageBoxW(0, f"Time is up!\n\n{label}", "MTOOL Timer", flags)


# --- Timer management operations ---

def _cmd_timer_start(duration_str, label):
    seconds = _parse_duration(duration_str)
    if seconds is None:
        return f"Invalid duration '{duration_str}'. Use e.g. 30s, 5m, 1h."
    state = _load_state()
    pid = _spawn_worker(seconds, label)
    state["timers"].append({
        "pid": pid,
        "label": label,
        "end_time": time.time() + seconds,
        "paused": False,
        "remaining": seconds,
    })
    _save_state(state)
    return f"Timer started [{_format_timer(seconds)}] -> {label}"


def _cmd_timer_pause(idx_str=None):
    state = _load_state()
    timers = state["timers"]
    if not timers:
        return "No active timers."
    idx, err = _parse_index(idx_str, timers, "timer")
    if err:
        return err

    t = timers[idx]
    if t.get("paused"):
        return f"Timer #{idx + 1} is already paused."

    rem = max(1.0, t["end_time"] - time.time())
    _kill_pid(t.get("pid"))
    t["pid"] = None
    t["paused"] = True
    t["remaining"] = rem
    _save_state(state)
    return f"Timer #{idx + 1} paused at {_format_timer(rem)}"


def _cmd_timer_resume(idx_str=None):
    state = _load_state()
    timers = state["timers"]
    if not timers:
        return "No active timers."
    idx, err = _parse_index(idx_str, timers, "timer")
    if err:
        return err

    t = timers[idx]
    if not t.get("paused"):
        return f"Timer #{idx + 1} is already running."

    rem = t.get("remaining", 10.0)
    t["pid"] = _spawn_worker(rem, t["label"])
    t["end_time"] = time.time() + rem
    t["paused"] = False
    _save_state(state)
    return f"Timer #{idx + 1} resumed"


def _cmd_timer_stop(target=None):
    state = _load_state()
    timers = state["timers"]
    if not timers:
        return "No active timers."
    if target is not None and target.lower() == "all":
        for t in timers:
            _kill_pid(t.get("pid"))
        state["timers"] = []
        _save_state(state)
        return "All timers stopped."

    idx, err = _parse_index(target, timers, "timer")
    if err:
        return err

    removed = timers.pop(idx)
    _kill_pid(removed.get("pid"))
    _save_state(state)
    return f"Stopped timer: {removed['label']}"


# --- Stopwatch management operations ---

def _sw_elapsed(sw, now):
    if sw.get("paused"):
        return sw.get("accumulated", 0.0)
    return sw.get("accumulated", 0.0) + (now - sw.get("started_at", now))


def _cmd_sw_start(label):
    state = _load_state()
    now = time.time()
    sw_num = len(state["stopwatches"]) + 1
    state["stopwatches"].append({
        "label": label or f"Stopwatch #{sw_num}",
        "started_at": now,
        "accumulated": 0.0,
        "paused": False,
        "laps": [],
    })
    _save_state(state)
    return f"Stopwatch started -> {label or f'Stopwatch #{sw_num}'}"


def _cmd_sw_lap(idx_str=None):
    state = _load_state()
    sws = state["stopwatches"]
    if not sws:
        return "No active stopwatches."
    idx, err = _parse_index(idx_str, sws, "stopwatch")
    if err:
        return err

    sw = sws[idx]
    now = time.time()
    total = _sw_elapsed(sw, now)
    prev_total = sw["laps"][-1]["total"] if sw.get("laps") else 0.0
    split = total - prev_total

    sw.setdefault("laps", []).append({"total": total, "split": split})
    _save_state(state)
    return f"SW #{idx + 1} Lap {len(sw['laps'])}: +{_format_stopwatch(split)} (Total: {_format_stopwatch(total)})"


def _cmd_sw_pause(idx_str=None):
    state = _load_state()
    sws = state["stopwatches"]
    if not sws:
        return "No active stopwatches."
    idx, err = _parse_index(idx_str, sws, "stopwatch")
    if err:
        return err

    sw = sws[idx]
    if sw.get("paused"):
        return f"Stopwatch #{idx + 1} is already paused."

    now = time.time()
    sw["accumulated"] = _sw_elapsed(sw, now)
    sw["paused"] = True
    _save_state(state)
    return f"Stopwatch #{idx + 1} paused at {_format_stopwatch(sw['accumulated'])}"


def _cmd_sw_resume(idx_str=None):
    state = _load_state()
    sws = state["stopwatches"]
    if not sws:
        return "No active stopwatches."
    idx, err = _parse_index(idx_str, sws, "stopwatch")
    if err:
        return err

    sw = sws[idx]
    if not sw.get("paused"):
        return f"Stopwatch #{idx + 1} is already running."

    sw["started_at"] = time.time()
    sw["paused"] = False
    _save_state(state)
    return f"Stopwatch #{idx + 1} resumed"


def _cmd_sw_stop(target=None):
    state = _load_state()
    sws = state["stopwatches"]
    if not sws:
        return "No active stopwatches."
    if target is not None and target.lower() == "all":
        state["stopwatches"] = []
        _save_state(state)
        return "All stopwatches cleared."

    idx, err = _parse_index(target, sws, "stopwatch")
    if err:
        return err

    removed = sws.pop(idx)
    _save_state(state)
    return f"Removed stopwatch: {removed['label']}"


def _execute_command(parts):
    cmd = parts[0].lower()

    if cmd in ("sw", "stopwatch"):
        if len(parts) == 1:
            return True, _cmd_sw_start("")
        sub = parts[1].lower()
        arg_id = parts[2] if len(parts) > 2 else None
        if sub == "pause":
            return True, _cmd_sw_pause(arg_id)
        if sub in ("resume", "unpause"):
            return True, _cmd_sw_resume(arg_id)
        if sub in ("stop", "del", "cancel", "reset"):
            return True, _cmd_sw_stop(arg_id)
        if sub == "lap":
            return True, _cmd_sw_lap(arg_id)
        return True, _cmd_sw_start(" ".join(parts[1:]))

    if cmd == "lap":
        return True, _cmd_sw_lap(parts[1] if len(parts) > 1 else None)

    if cmd == "start":
        if len(parts) < 2:
            return True, "Usage: start <time> [label]"
        lbl = " ".join(parts[2:]) if len(parts) > 2 else f"Timer ({parts[1]})"
        return True, _cmd_timer_start(parts[1], lbl)

    if cmd == "pause":
        return True, _cmd_timer_pause(parts[1] if len(parts) > 1 else None)

    if cmd in ("resume", "unpause"):
        return True, _cmd_timer_resume(parts[1] if len(parts) > 1 else None)

    if cmd in ("stop", "del", "cancel"):
        return True, _cmd_timer_stop(parts[1] if len(parts) > 1 else None)

    if _parse_duration(parts[0]) is not None:
        lbl = " ".join(parts[1:]) if len(parts) > 1 else f"Timer ({parts[0]})"
        return True, _cmd_timer_start(parts[0], lbl)

    return False, f"Unknown command: '{cmd}'"


# --- Interactive live dashboard ---

def _interactive_dashboard():
    os.system("")
    os.system("cls")
    sys.stdout.write(HIDE_CURSOR)
    sys.stdout.flush()

    input_buf = []
    status_msg = "Ready."
    last_render = 0.0

    try:
        while True:
            now = time.time()
            # Refresh 20 times per second (0.05s) so hundredths of a second update smoothly
            if now - last_render >= 0.05:
                last_render = now
                state = _load_state()
                timers = state["timers"]
                sws = state["stopwatches"]

                lines = [
                    f"{CYAN}======================================================================{RESET}{CLEAR_LINE}",
                    f"{CYAN}  MTOOL // LIVE TIMERS & STOPWATCHES{RESET}{CLEAR_LINE}",
                    f"{CYAN}======================================================================{RESET}{CLEAR_LINE}",
                    f"{CLEAR_LINE}",
                    f"  {MAGENTA}[ STOPWATCHES ]{RESET}{CLEAR_LINE}",
                ]

                if not sws:
                    lines.append(f"  {DIM}No active stopwatches (type 'sw [name]' to start){RESET}{CLEAR_LINE}")
                else:
                    lines.append(f"  {'ID':<4} {'ELAPSED':<14} {'STATUS':<10} {'LAPS':<7} LABEL{CLEAR_LINE}")
                    lines.append(f"  {'-' * 62}{CLEAR_LINE}")
                    for i, sw in enumerate(sws, 1):
                        el_str = _format_stopwatch(_sw_elapsed(sw, now))
                        if sw.get("paused"):
                            st_str, pad = f"{YELLOW}PAUSED{RESET}", "PAUSED"
                        else:
                            st_str, pad = f"{GREEN}RUNNING{RESET}", "RUNNING"
                        laps = sw.get("laps", [])
                        lap_count = f"{len(laps)}"
                        last_lap_info = f" (last: {_format_stopwatch(laps[-1]['split'])})" if laps else ""
                        spaces = " " * (10 - len(pad))
                        lines.append(
                            f"  {i:<4} {el_str:<14} {st_str}{spaces} {lap_count:<7} {sw['label']}{DIM}{last_lap_info}{RESET}{CLEAR_LINE}"
                        )

                lines.extend([
                    f"{CLEAR_LINE}",
                    f"  {CYAN}[ TIMERS ]{RESET}{CLEAR_LINE}",
                ])

                if not timers:
                    lines.append(f"  {DIM}No active timers (type '10m [name]' or 'start 10m [name]'){RESET}{CLEAR_LINE}")
                else:
                    lines.append(f"  {'ID':<4} {'TIME LEFT':<14} {'STATUS':<10} LABEL{CLEAR_LINE}")
                    lines.append(f"  {'-' * 62}{CLEAR_LINE}")
                    for i, t in enumerate(timers, 1):
                        if t.get("paused"):
                            rem_str = _format_timer(t.get("remaining", 0))
                            st_str, pad = f"{YELLOW}PAUSED{RESET}", "PAUSED"
                        else:
                            rem_str = _format_timer(t["end_time"] - now)
                            st_str, pad = f"{GREEN}RUNNING{RESET}", "RUNNING"
                        spaces = " " * (10 - len(pad))
                        lines.append(f"  {i:<4} {rem_str:<14} {st_str}{spaces} {t['label']}{CLEAR_LINE}")

                lines.extend([
                    f"{CLEAR_LINE}",
                    f"  {DIM}Timer: start <time> [name] | pause [id] | resume [id] | stop [id|all]{RESET}{CLEAR_LINE}",
                    f"  {DIM}SW   : sw [name] | lap [id] | sw pause/resume/stop [id|all] | back{RESET}{CLEAR_LINE}",
                    f"  {DIM}Status: {status_msg}{RESET}{CLEAR_LINE}",
                    f"{CLEAR_LINE}",
                    f"  timer > {''.join(input_buf)}█{CLEAR_LINE}",
                ])

                sys.stdout.write("\033[H" + "\n".join(lines) + CLEAR_TO_END)
                sys.stdout.flush()

            if msvcrt.kbhit():
                ch = msvcrt.getwch()
                last_render = 0.0

                if ch in ("\r", "\n"):
                    raw = "".join(input_buf).strip()
                    input_buf.clear()
                    if not raw:
                        continue

                    parts = raw.split()
                    cmd = parts[0].lower()

                    if cmd in ("back", "exit", "quit", "q"):
                        break

                    _, status_msg = _execute_command(parts)

                elif ch == "\x08":
                    if input_buf:
                        input_buf.pop()
                elif ch == "\x03":
                    break
                elif ch in ("\x00", "\xe0"):
                    msvcrt.getwch()
                elif ch.isprintable():
                    input_buf.append(ch)

            time.sleep(0.015)

    finally:
        sys.stdout.write(SHOW_CURSOR + RESET + "\n")
        sys.stdout.flush()


def run(args):
    if len(args) >= 2 and args[0] == "--worker":
        seconds = float(args[1])
        label = " ".join(args[2:]) if len(args) > 2 else "Timer finished"
        _background_worker(seconds, label)
        return

    # Quick commands directly from the main mtool > prompt
    if args:
        handled, msg = _execute_command(args)
        if handled:
            print(msg)
            return

    _interactive_dashboard()