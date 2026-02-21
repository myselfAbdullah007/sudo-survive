
from __future__ import annotations

import curses
import sys

from .constants import init_colors
from .engine import run_game

MINIMUM_TERMINAL_WIDTH = 60
MINIMUM_TERMINAL_HEIGHT = 30


def main(stdscr: curses.window) -> None:
    curses.curs_set(0)
    stdscr.keypad(True)
    stdscr.timeout(-1)
    init_colors()

    max_y, max_x = stdscr.getmaxyx()
    if max_x < MINIMUM_TERMINAL_WIDTH or max_y < MINIMUM_TERMINAL_HEIGHT:
        stdscr.addstr(
            0, 0,
            f"Terminal too small ({max_x}x{max_y}). "
            f"Need at least {MINIMUM_TERMINAL_WIDTH}x{MINIMUM_TERMINAL_HEIGHT}. "
            "Resize and press any key.",
        )
        stdscr.refresh()
        stdscr.getch()
        return

    run_game(stdscr)


def entry() -> None:
    try:
        curses.wrapper(main)
    except KeyboardInterrupt:
        pass
    finally:
        print("Thanks for playing Sudo Survive!")
        sys.exit(0)


if __name__ == "__main__":
    entry()
