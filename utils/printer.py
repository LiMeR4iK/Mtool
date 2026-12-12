import os
import shutil

def print_center(text: str, block_width: int = 50):
    """Prints text centered in the console."""
    terminal_width = shutil.get_terminal_size().columns
    # Calculate left padding for the entire block
    margin = max(0, (terminal_width - block_width) // 2)
    indent = " " * margin

    for line in text.splitlines():
        print(indent + line)

def input_center(prompt: str, block_width: int = 50) -> str:
    """Prints a centered prompt and reads user input."""
    terminal_width = shutil.get_terminal_size().columns
    margin = max(0, (terminal_width - block_width) // 2)
    indent = " " * margin
    
    return input(indent + prompt)