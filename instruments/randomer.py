import random

NAME = "r"
HOTKEY = "ctrl+alt+r"
HOTKEY_PREFILL = True
DESCRIPTION = "r <min> <max> - Generate a random number between min and max\nr - Coinflip (Heads or Tails)"

def generate_random_number(min_val, max_val):
    return random.randint(min_val, max_val)

def run(args):
    if len(args) == 2:
        try:
            min_val, max_val = int(args[0]), int(args[1])
        except ValueError:
            print("Invalid format! Use: r <min> <max> (e.g., r 10 100) or just 'r' for coinflip.")
            return
        if min_val <= max_val:
            random_num = generate_random_number(min_val, max_val)
            print(f"Your random number ({min_val}-{max_val}) is: {random_num}")
        else:
            print("Error: Minimum value cannot be greater than maximum value!")

    elif len(args) == 0:
        random_num = generate_random_number(0, 1)
        result = "Heads" if random_num == 0 else "Tails"
        print(f"Coinflip result: {result}")
        
    else:
        print("Invalid format! Use: r <min> <max> (e.g., r 10 100) or just 'r' for coinflip.")