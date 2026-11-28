import argparse
import csv
import sys
from pathlib import Path

from records import keep_readings, parse_readings


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit gauge readings.")
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    try:
        with args.source.open(encoding="utf-8", newline="") as source:
            readings = parse_readings(source)
    except (OSError, UnicodeError):
        print("could not read input", file=sys.stderr)
        return 1
    except csv.Error:
        print("malformed CSV", file=sys.stderr)
        return 1
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1

    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["site", "charge"])
    writer.writerows((row.site, row.charge) for row in keep_readings(readings))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
