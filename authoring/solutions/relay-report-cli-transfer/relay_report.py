import argparse
from pathlib import Path
import sys

from readings import load_readings


def main(argv=None):
    parser = argparse.ArgumentParser(description="Summarize beacon readings.")
    parser.add_argument("path", help="Path to the readings file")
    args = parser.parse_args(argv)
    try:
        with Path(args.path).open(encoding="utf-8") as stream:
            readings, invalid = load_readings(stream)
    except (OSError, UnicodeError):
        print("error: cannot read input file", file=sys.stderr)
        return 1

    for name in sorted(readings):
        print(f"{name}: {readings[name]}")
    print(f"Invalid rows: {invalid}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
