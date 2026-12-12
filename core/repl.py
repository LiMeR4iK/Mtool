import msvcrt
import os
import socket
import subprocess
import sys
import threading
import time

from core.platform import bring_self_to_front

MAIN_SCRIPT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "main.py"))
UDP_PORT = 47321

LOGO = r"""
       __  ___  ______  ____    ____    __    
      /  |/  / /_  __/ / __ \  / __ \  / /    
     / /|_/ /   / /   / / / / / / / / / /     
    / /  / /   / /   / /_/ / / /_/ / / /___   
   /_/  /_/   /_/    \____/  \____/ /_____/   
  ==========================================  
   [ CONSOLE MULTI INSTRUMENT // TERMINAL ]   
"""


class ReplController:
    def __init__(self, tools):
        self.tools = tools
        self.active_proc = None
        self.interrupt_event = threading.Event()
        self.next_action = None  # ("MENU" | "RUN" | "PREFILL" | "QUIT", arg)
        self.lock = threading.Lock()

    def start_udp_listener(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.bind(("127.0.0.1", UDP_PORT))

        def listen():
            while True:
                try:
                    data, addr = sock.recvfrom(1024)
                    sock.sendto(b"OK", addr)
                    msg = data.decode("utf-8")
                    action, _, arg = msg.partition(":")
                    self.schedule_action(action, arg)
                except OSError:
                    break

        threading.Thread(target=listen, daemon=True).start()

    def schedule_action(self, action, arg=""):
        with self.lock:
            self.next_action = (action, arg)
            if self.active_proc and self.active_proc.poll() is None:
                self.active_proc.terminate()
            self.interrupt_event.set()

        if action != "QUIT":
            bring_self_to_front()

    def consume_action(self):
        with self.lock:
            act = self.next_action
            self.next_action = None
            self.interrupt_event.clear()
            return act

    def print_banner(self):
        os.system("cls")
        print(LOGO)
        print(f"  Loaded tools: {len(self.tools)} | Type 'help' for list, 'exit' to close.")

    def print_help(self):
        print()
        print(f"{'NAME':<14} {'HOTKEY':<16} DESCRIPTION")
        print("-" * 70)
        for tool in self.tools.values():
            hotkey = getattr(tool, "HOTKEY", "") or "-"
            description = (getattr(tool, "DESCRIPTION", "") or "-").replace("\n", " | ")
            print(f"{tool.NAME:<14} {hotkey:<16} {description}")

    def read_line_interruptible(self, prefill=""):
        """Reads a line with prefill ('r ') support and hotkey interruption."""
        buf = list(prefill)
        sys.stdout.write(f"\nmtool > {prefill}")
        sys.stdout.flush()

        while True:
            if self.interrupt_event.is_set():
                print()
                return None

            if msvcrt.kbhit():
                ch = msvcrt.getwch()

                if ch in ("\r", "\n"):
                    print()
                    return "".join(buf)

                elif ch == "\x08":
                    if buf:
                        buf.pop()
                        sys.stdout.write("\b \b")
                        sys.stdout.flush()

                elif ch == "\x03":
                    print()
                    return "exit"

                elif ch in ("\x00", "\xe0"):
                    msvcrt.getwch()

                elif ch.isprintable():
                    buf.append(ch)
                    sys.stdout.write(ch)
                    sys.stdout.flush()

            time.sleep(0.015)

    def run_tool_process(self, name, args):
        if name not in self.tools:
            print(f"Unknown command: '{name}'. Type 'help' for list.")
            return

        if getattr(sys, "frozen", False):
            cmd = [sys.executable, "run", name, *args]
        else:
            cmd = [sys.executable, MAIN_SCRIPT, "run", name, *args]

        interrupted = False
        self.active_proc = subprocess.Popen(cmd)
        try:
            self.active_proc.wait()
        except KeyboardInterrupt:
            interrupted = True
            if self.active_proc.poll() is None:
                try:
                    self.active_proc.wait(timeout=0.5)
                except subprocess.TimeoutExpired:
                    self.active_proc.terminate()
                    self.active_proc.wait()
        finally:
            self.active_proc = None
            sys.stdout.write("\033[0m\033[?25h")
            sys.stdout.flush()

        if not interrupted and not self.interrupt_event.is_set():
            sys.stdout.write("\nPress Enter to return to menu...")
            sys.stdout.flush()
            while not self.interrupt_event.is_set():
                if msvcrt.kbhit() and msvcrt.getwch() in ("\r", "\n"):
                    break
                time.sleep(0.02)

    def loop(self, initial_action="MENU", initial_arg=""):
        os.system("mode con: cols=110 lines=32")
        self.start_udp_listener()
        self.schedule_action(initial_action, initial_arg)

        prefill = ""

        while True:
            act = self.consume_action()
            if act:
                action, arg = act
                if action == "QUIT":
                    break
                elif action == "MENU":
                    prefill = ""
                    self.print_banner()
                elif action == "PREFILL":
                    self.print_banner()
                    prefill = arg
                elif action == "RUN":
                    os.system("cls")
                    parts = arg.split()
                    if parts:
                        self.run_tool_process(parts[0], parts[1:])
                    if self.next_action:
                        continue
                    self.print_banner()
                    prefill = ""

            line = self.read_line_interruptible(prefill)
            prefill = ""

            if line is None:
                continue

            parts = line.strip().split()
            if not parts:
                continue

            cmd_name, cmd_args = parts[0], parts[1:]
            if cmd_name in ("exit", "quit"):
                break
            elif cmd_name == "help":
                self.print_help()
            elif cmd_name == "clear":
                self.print_banner()
            else:
                os.system("cls")
                self.run_tool_process(cmd_name, cmd_args)
                if not self.next_action:
                    self.print_banner()


def run_repl(tools, initial_action="MENU", initial_arg=""):
    controller = ReplController(tools)
    controller.loop(initial_action, initial_arg)