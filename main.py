"""Entry point for VELOCITY // ZERO."""

import argparse
import curses
import sys
from typing import Optional

from game.ui import ArcadeUI


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="velocity-zero",
        description="VELOCITY // ZERO - Real-time terminal reflex arcade shooter.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Deterministic integer seed for the first run.",
    )
    parser.add_argument(
        "--unicode",
        action="store_true",
        help="Use fancy Unicode glyphs (box art, block bars) instead of pure ASCII.",
    )
    parser.add_argument(
        "--ascii",
        action="store_true",
        help="Deprecated: pure ASCII is now the default.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print(
            "VELOCITY // ZERO requires an interactive terminal (TTY).",
            file=sys.stderr,
        )
        return 1

    def _wrapped(stdscr: curses.window) -> None:
        ui = ArcadeUI(stdscr, ascii_mode=not args.unicode)
        ui.run(initial_seed=args.seed)

    curses.wrapper(_wrapped)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
