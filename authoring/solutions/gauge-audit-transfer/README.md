# Gauge audit

Requires Python 3.10 or later. This project uses the Python standard library.

From the extracted project directory, create an isolated interpreter:

```sh
python -m venv .venv
```

Activate it with `source .venv/bin/activate` on macOS or Linux.
On Windows PowerShell, use `.venv\Scripts\Activate.ps1`.
Verify the package installer belongs to this environment:

```sh
python -m pip --version
```

Run the sample audit and tests:

```sh
python gauge_audit.py samples/readings.csv
python -m unittest -v
```

The input header is `site,charge`. Charges are nonnegative integers.
Site names are trimmed and may contain quoted commas. Rows with invalid
values or extra fields are skipped. Invalid headers and malformed CSV
quoting cause the command to exit with an error.

Keep the latest valid charge for each site. The output uses the first valid
encounter order. The command writes accepted readings as CSV to standard output.
