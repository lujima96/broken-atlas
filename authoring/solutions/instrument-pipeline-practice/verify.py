from pathlib import Path
from settings import BATCH_SIZE, MAX_CHARGE
from stream import parse_readings, batched
from tools import retry, transaction


def main():
    lines = Path("data/readings.txt").read_text().splitlines()
    store = {}
    timeouts = {"remaining": 1}
    attempts = []

    @retry(2)
    def send(batch):
        attempts.append(len(batch))
        if timeouts["remaining"]:
            timeouts["remaining"] -= 1
            raise TimeoutError("simulated uplink timeout")
        return len(batch)

    accepted = rejected = 0
    for batch in batched(parse_readings(lines), BATCH_SIZE):
        try:
            with transaction(store):
                for row in batch:
                    if row["charge"] > MAX_CHARGE:
                        raise ValueError("charge above sensor range")
                    store[row["station"]] = row["charge"]
                accepted += send(batch)
        except ValueError:
            rejected += len(batch)
    print(f"accepted={accepted} rejected={rejected} send_attempts={len(attempts)}")
    print(f"north={store.get('north')} stations={sorted(store)}")


if __name__ == "__main__":
    main()
