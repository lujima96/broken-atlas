# Instrument Pipeline

Python 3.12, standard library only. From a fresh extraction run:

python verify.py
python -m unittest -v contract_tests test_regression

verify.py reads data/readings.txt lazily, groups valid readings into batches,
and writes each batch inside a transaction. A batch containing an out-of-range
charge is rolled back as a whole, so the earlier north reading survives. The
uplink times out once and the retry decorator recovers. Change BATCH_SIZE or
UNIQUE_STATIONS in settings.py and predict the new summary before running it.
