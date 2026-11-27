# Relay Report CLI

A Python 3.10+ command-line program for summarizing beacon readings. It uses the standard library.

From this directory, run the bundled data:

```sh
python relay_report.py samples/readings.csv
```

The report sorts beacon names and prints each retained charge, followed by the invalid row count. Blank lines are skipped.

Run the unit tests:

```sh
python -m unittest -v
```

Input uses one name and nonnegative integer charge per line, separated by a comma. If a beacon repeats, its highest valid reading wins. An unreadable input file produces an error on stderr and exits with status 1.
