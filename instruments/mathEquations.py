import random
import os

OPS = ["+", "-", "*", "/"]
NUMBERS_PER_LEVEL = {1: 2, 2: 3, 3: 5}
MAX_NUMBER = {1: 50, 2: 20, 3: 12}

NAME = "math"
HOTKEY = "ctrl+alt+e"
DESCRIPTION = "math <level> - Play a math game at the specified level\nAvailable levels: 1, 2, 3"

clear = lambda: os.system('cls')

def build_expression(level):
    count = NUMBERS_PER_LEVEL[level]
    max_num = MAX_NUMBER[level]
    while True:
        numbers = [random.randint(1, max_num) for _ in range(count)]
        ops = [random.choice(OPS) for _ in range(count - 1)]

        expr = str(numbers[0])
        for op, n in zip(ops, numbers[1:]):
            expr += f" {op} {n}"

        try:
            value = eval(expr)  #safe
        except ZeroDivisionError:
            continue

        if abs(value - round(value)) < 1e-9:
            return expr, round(value)


def run(args):
    level = int(args[0]) if args and args[0] in ("1", "2", "3") else 1
    score = 0
    total = 0

    print("Math game, type 'back' to return to the main menu.")

    while True:
        expr, answer = build_expression(level)
        print(f"{expr} = ???")

        user = input("> ").strip().lower()

        if user == "back":
            clear()
            break
        if user.startswith("lvl"):
            parts = user.split()
            if len(parts) == 2 and parts[1] in ("1", "2", "3"):
                level = int(parts[1])
                print(f"Level {level}")
            else:
                print("Format: lvl 1, lvl 2 or lvl 3")
            continue

        try:
            total += 1
            if int(user) == answer:
                score += 1
                print("yup!")
            else:
                print(f"Nope, it's: {answer}")
        except ValueError:
            total -= 1
            print("Invalid input, please enter a number")

    clear()
    print(f"Result: {score} : {total}")