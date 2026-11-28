def gauge_histories(first, second):
    class Gauge:
        def __init__(self):
            self.history = []

        def record(self, reading: int) -> None:
            self.history.append(reading)

    east = Gauge()
    west = Gauge()
    for reading in first:
        east.record(reading)
    for reading in second:
        west.record(reading)
    return {"first": east.history, "second": west.history}
