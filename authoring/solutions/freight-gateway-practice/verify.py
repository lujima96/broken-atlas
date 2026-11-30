import json
from pathlib import Path
from settings import CAPACITY, RATE, MAX_PAGE, TTL, MAX_ATTEMPTS
from paging import parse_limit, page
from limiter import TokenBucket
from cache import TTLCache
from jobs import run_queue


def main():
    now = [0]
    clock = lambda: now[0]

    rows = json.loads(Path("data/shipments.json").read_text())
    cursor, pages, seen = None, [], []
    while True:
        result = page(rows, cursor, parse_limit("50", 2, MAX_PAGE))
        pages.append([row["id"] for row in result["items"]])
        cursor = result["next"]
        if cursor is None:
            break
    print(f"pages={pages}")

    bucket = TokenBucket(CAPACITY, RATE, clock)
    burst = [bucket.allow("dock-a") for _ in range(5)]
    other = bucket.allow("dock-b")[0]
    now[0] = 2
    later = bucket.allow("dock-a")[0]
    statuses = [200 if allowed else 429 for allowed, _ in burst]
    print(f"dock-a={statuses} retry_after={burst[-1][1]} dock-b={200 if other else 429} after_2s={200 if later else 429}")

    cache, loads = TTLCache(TTL, clock), []
    def load():
        loads.append(now[0])
        return {"region": "north", "open": len(loads)}
    hits = [cache.get("report:north", load)[1] for _ in range(2)]
    now[0] += TTL
    hits.append(cache.get("report:north", load)[1])
    cache.invalidate("report:north")
    hits += [cache.get("report:north", load)[1] for _ in range(2)]
    print(f"cache hits={hits} loads={len(loads)}")

    failures = {}
    def handler(job):
        if job.get("invalid"):
            raise ValueError("invalid label")
        failures[job["id"]] = failures.get(job["id"], 0) + 1
        if failures[job["id"]] <= job.get("fail", 0):
            raise TimeoutError("printer busy")
    jobs = json.loads(Path("data/jobs.json").read_text())
    summary = run_queue(jobs, handler, MAX_ATTEMPTS, {"label-0"})
    print("jobs " + " ".join(f"{name}={value}" for name, value in summary.items()))


if __name__ == "__main__":
    main()
