"""Standard-library missions for the Python depth, algorithms, and backend-scale chapters.

Each project(variant) returns the same contract as the other *_project modules.
The expected runner output is produced by running the reference files, so the
mission check and the reference solution cannot drift apart.
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace


def observed_output(files, runner):
    with tempfile.TemporaryDirectory(prefix='atlas-reference-') as directory:
        root = Path(directory)
        for name, source in {**files, 'verify.py': runner}.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(source)
        result = subprocess.run([sys.executable, 'verify.py'], cwd=root, text=True, capture_output=True)
        if result.returncode or result.stderr:
            raise RuntimeError(result.stderr)
        return result.stdout


def package(core, assets, readme, regression, runner, defect):
    output = observed_output({**core, **assets, 'test_regression.py': regression}, runner)
    return dict(core=core, assets=assets, readme=readme, regression=regression, runner=runner, defect=defect, output=output)


README_COMMANDS = '''python verify.py
python -m unittest -v contract_tests test_regression'''


# ---------------------------------------------------------------- Clockwork Annex

STREAM = '''from settings import UNIQUE_STATIONS


def parse_readings(lines):
    seen = set()
    for line in lines:
        text = line.strip()
        if not text or text.startswith("#"):
            continue
        parts = [part.strip() for part in text.split(",")]
        if len(parts) != 2:
            continue
        station, charge = parts
        if not station or not (charge.isascii() and charge.isdigit()):
            continue
        if UNIQUE_STATIONS:
            if station in seen:
                continue
            seen.add(station)
        yield {"station": station, "charge": int(charge)}


def batched(items, size):
    if size < 1:
        raise ValueError("size must be positive")
    batch = []
    for item in items:
        batch.append(item)
        if len(batch) == size:
            yield batch
            batch = []
    if batch:
        yield batch
'''

TOOLS = '''import functools


def retry(times, retry_on=(TimeoutError,)):
    if times < 1:
        raise ValueError("times must be positive")

    def decorate(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except retry_on:
                    if attempt == times:
                        raise
        return wrapper
    return decorate


class transaction:
    def __init__(self, store):
        self.store = store

    def __enter__(self):
        self.snapshot = dict(self.store)
        return self.store

    def __exit__(self, exc_type, exc, tb):
        if exc_type is not None:
            self.store.clear()
            self.store.update(self.snapshot)
        return False
'''

PIPELINE_RUNNER = '''from pathlib import Path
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
'''

PIPELINE_CONTRACT = '''import unittest
from settings import UNIQUE_STATIONS
from stream import parse_readings, batched
from tools import retry, transaction


def stops_after(*values):
    yield from values
    raise AssertionError("read past the values this stage needed")


class Contract(unittest.TestCase):
    def test_parse_skips_malformed_lines_and_keeps_zero(self):
        lines = ["# station,charge", "", "a,0", "b,-1", "c,x", "d,1,2", " e , 7 ", ",3", "f,\\u0663"]
        self.assertEqual(list(parse_readings(lines)), [{"station": "a", "charge": 0}, {"station": "e", "charge": 7}])

    def test_parse_is_lazy(self):
        self.assertEqual(next(iter(parse_readings(stops_after("a,1")))), {"station": "a", "charge": 1})

    def test_duplicate_station_policy(self):
        charges = [row["charge"] for row in parse_readings(["a,1", "b,5", "a,2"])]
        self.assertEqual(charges, [1, 5] if UNIQUE_STATIONS else [1, 5, 2])

    def test_batches_keep_order_and_remainder(self):
        self.assertEqual(list(batched(range(5), 2)), [[0, 1], [2, 3], [4]])
        self.assertEqual(list(batched([], 3)), [])
        with self.assertRaises(ValueError):
            list(batched([1], 0))

    def test_batching_is_lazy(self):
        self.assertEqual(next(iter(batched(stops_after(1, 2), 2))), [1, 2])

    def test_retry_bounds_attempts_and_reraises(self):
        calls = []

        @retry(3)
        def always_slow():
            calls.append(1)
            raise TimeoutError("slow")

        with self.assertRaises(TimeoutError):
            always_slow()
        self.assertEqual(len(calls), 3)

    def test_retry_skips_permanent_errors_and_keeps_metadata(self):
        calls = []

        @retry(3)
        def invalid(value):
            """Docs."""
            calls.append(value)
            raise ValueError("bad")

        with self.assertRaises(ValueError):
            invalid(value=1)
        self.assertEqual(calls, [1])
        self.assertEqual((invalid.__name__, invalid.__doc__), ("invalid", "Docs."))

    def test_retry_returns_the_result(self):
        outcomes = [TimeoutError(), "ok"]

        @retry(2)
        def flaky():
            value = outcomes.pop(0)
            if isinstance(value, Exception):
                raise value
            return value

        self.assertEqual(flaky(), "ok")
        with self.assertRaises(ValueError):
            retry(0)

    def test_transaction_commits_and_rolls_back(self):
        store = {"a": 1}
        with transaction(store) as active:
            active["b"] = 2
        self.assertEqual(store, {"a": 1, "b": 2})
        with self.assertRaises(KeyError):
            with transaction(store):
                store["a"] = 9
                del store["b"]
                raise KeyError("boom")
        self.assertEqual(store, {"a": 1, "b": 2})
'''

PIPELINE_REGRESSION = '''import unittest
from tools import transaction


class Regression(unittest.TestCase):
    def test_failed_transaction_restores_store(self):
        store = {"north": 40}
        with self.assertRaises(ValueError):
            with transaction(store):
                store["north"] = 55
                raise ValueError("out of range")
        self.assertEqual(store, {"north": 40})
'''

READINGS = '''# station,charge
north,40
south,0
east,abc
west,-3

north,55
ridge,140
cove,7
bay,12
'''


def clockwork(variant):
    unique, size = (True, 3) if variant == 'transfer' else (False, 2)
    spec = f'''# Instrument pipeline contract

Implement stream.parse_readings(lines), stream.batched(items, size),
tools.retry(times, retry_on=(TimeoutError,)), and tools.transaction(store).

parse_readings is a generator. For each line, strip whitespace and skip blank
lines and lines starting with "#". Split on commas; require exactly two fields,
each stripped. The station must be nonempty and the charge must be ASCII digits
only (so "-3", "1.5", and non-ASCII digits are skipped). Yield
{{"station": name, "charge": int(charge)}}. UNIQUE_STATIONS is {unique}: when
true, keep only the first valid reading for each station. Never read further
than the caller asks.

batched is a generator that yields consecutive lists of at most size items and
never an empty list. size < 1 raises ValueError. It must not pull the next
item before yielding a full batch.

retry(times) returns a decorator. times < 1 raises ValueError immediately. The
wrapper forwards positional and keyword arguments, returns the function result,
retries only exceptions in retry_on, makes at most times attempts, and
re-raises the last error. Other exceptions propagate on the first attempt.
Use functools.wraps so __name__ and __doc__ are preserved.

transaction(store) is a context manager over a dictionary. __enter__ snapshots
the dictionary and returns the same store object. On a clean exit keep the
changes. When the body raises, restore the snapshot in place and let the
exception propagate.

verify.py streams data/readings.txt in batches of BATCH_SIZE={size}, rejects a
whole batch inside a transaction when a charge exceeds MAX_CHARGE, and sends
accepted batches through a retried uplink that times out once. Write the
regression described in test_regression.py: a failed transaction must restore
the previous store. The independent build keeps only the first reading per
station and uses batches of three.
'''
    readme = f'''# Instrument Pipeline

Python 3.12, standard library only. From a fresh extraction run:

{README_COMMANDS}

verify.py reads data/readings.txt lazily, groups valid readings into batches,
and writes each batch inside a transaction. A batch containing an out-of-range
charge is rolled back as a whole, so the earlier north reading survives. The
uplink times out once and the retry decorator recovers. Change BATCH_SIZE or
UNIQUE_STATIONS in settings.py and predict the new summary before running it.
'''
    defect = {'tools.py': TOOLS.replace('            self.store.clear()\n            self.store.update(self.snapshot)\n', '            pass\n')}
    assert defect['tools.py'] != TOOLS
    return package(
        core={'stream.py': STREAM, 'tools.py': TOOLS},
        assets={'settings.py': f'BATCH_SIZE = {size}\nMAX_CHARGE = 100\nUNIQUE_STATIONS = {unique}\n',
                'contract_tests.py': PIPELINE_CONTRACT, 'data/readings.txt': READINGS,
                'build-contract.md': spec, '.gitignore': '.venv/\n__pycache__/\n'},
        readme=readme, regression=PIPELINE_REGRESSION, runner=PIPELINE_RUNNER, defect=defect)


# ---------------------------------------------------------------- Cartographer's Trial

GRAPH = '''import heapq
from collections import deque
from settings import CLOSED


def load_links(lines):
    graph = {}
    for line in lines:
        parts = [part.strip() for part in line.split(",")]
        if len(parts) != 3:
            continue
        a, b, cost = parts
        if not a or not b or a == b or not (cost.isascii() and cost.isdigit()):
            continue
        cost = int(cost)
        graph.setdefault(a, {})
        graph.setdefault(b, {})
        if b not in graph[a] or cost < graph[a][b]:
            graph[a][b] = cost
            graph[b][a] = cost
    return graph


def _usable(graph, node):
    return node in graph and node not in CLOSED


def _path(parent, node):
    path = []
    while node is not None:
        path.append(node)
        node = parent[node]
    return path[::-1]


def fewest_hops(graph, start, goal):
    if not _usable(graph, start) or not _usable(graph, goal):
        return None
    parent = {start: None}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        if node == goal:
            return _path(parent, node)
        for nxt in sorted(graph[node]):
            if nxt not in parent and nxt not in CLOSED:
                parent[nxt] = node
                queue.append(nxt)
    return None


def cheapest_route(graph, start, goal):
    if not _usable(graph, start) or not _usable(graph, goal):
        return None
    best = {start: 0}
    parent = {start: None}
    heap = [(0, start)]
    while heap:
        cost, node = heapq.heappop(heap)
        if cost > best[node]:
            continue
        if node == goal:
            return [cost, _path(parent, node)]
        for nxt in sorted(graph[node]):
            total = cost + graph[node][nxt]
            if nxt not in CLOSED and (nxt not in best or total < best[nxt]):
                best[nxt] = total
                parent[nxt] = node
                heapq.heappush(heap, (total, nxt))
    return None
'''

ROUTE_RUNNER = '''from pathlib import Path
from graph import load_links, fewest_hops, cheapest_route


def show(path):
    return " > ".join(path) if path else "unreachable"


def main():
    graph = load_links(Path("data/links.csv").read_text().splitlines())
    print(f"towers={len(graph)} links={sum(len(n) for n in graph.values()) // 2}")
    for start, goal in [("ash", "ember"), ("fen", "ember")]:
        print(f"hops {start}->{goal}: {show(fewest_hops(graph, start, goal))}")
        route = cheapest_route(graph, start, goal)
        print(f"cheapest {start}->{goal}: " + (f"{route[0]} via {show(route[1])}" if route else "unreachable"))


if __name__ == "__main__":
    main()
'''

ROUTE_CONTRACT = '''import unittest
from settings import CLOSED
from graph import load_links, fewest_hops, cheapest_route


class Contract(unittest.TestCase):
    def test_load_links_validates_and_keeps_cheapest_duplicate(self):
        graph = load_links(["from,to,cost", "a,b,4", "a,a,1", "a,c,-1", "c,", "a,b,2", "b,c,0", " x , y , 3 "])
        self.assertEqual(graph, {"a": {"b": 2}, "b": {"a": 2, "c": 0}, "c": {"b": 0}, "x": {"y": 3}, "y": {"x": 3}})

    def test_fewest_hops_breaks_ties_by_name(self):
        graph = load_links(["a,c,1", "a,b,1", "b,d,1", "c,d,1"])
        self.assertEqual(fewest_hops(graph, "a", "d"), ["a", "b", "d"])
        self.assertEqual(fewest_hops(graph, "a", "a"), ["a"])

    def test_unknown_and_unreachable_towers(self):
        graph = load_links(["a,b,1", "c,d,1"])
        self.assertIsNone(fewest_hops(graph, "a", "d"))
        self.assertIsNone(cheapest_route(graph, "a", "d"))
        self.assertIsNone(fewest_hops(graph, "a", "zz"))
        self.assertIsNone(cheapest_route(graph, "zz", "a"))

    def test_cheapest_route_prefers_a_cheaper_detour(self):
        graph = load_links(["a,b,9", "a,c,1", "c,d,1", "d,b,1"])
        self.assertEqual(fewest_hops(graph, "a", "b"), ["a", "b"])
        self.assertEqual(cheapest_route(graph, "a", "b"), [3, ["a", "c", "d", "b"]])
        self.assertEqual(cheapest_route(graph, "a", "a"), [0, ["a"]])

    def test_closed_towers_are_never_used(self):
        for closed in CLOSED:
            graph = load_links([f"s,{closed},1", f"{closed},t,1", "s,q,5", "q,t,5"])
            self.assertEqual(fewest_hops(graph, "s", "t"), ["s", "q", "t"])
            self.assertEqual(cheapest_route(graph, "s", "t"), [10, ["s", "q", "t"]])
            self.assertIsNone(fewest_hops(graph, closed, "t"))

    def test_long_chain_needs_no_recursion(self):
        lines = [f"n{i},n{i + 1},1" for i in range(5000)]
        graph = load_links(lines)
        self.assertEqual(len(fewest_hops(graph, "n0", "n5000")), 5001)
        self.assertEqual(cheapest_route(graph, "n0", "n5000")[0], 5000)
'''

ROUTE_REGRESSION = '''import unittest
from graph import load_links, cheapest_route


class Regression(unittest.TestCase):
    def test_a_later_cheaper_path_replaces_the_first_one_found(self):
        graph = load_links(["a,b,4", "a,c,1", "c,b,1"])
        self.assertEqual(cheapest_route(graph, "a", "b"), [2, ["a", "c", "b"]])
'''

LINKS = '''from,to,cost
ash,bay,4
ash,cove,1
cove,bay,1
bay,dune,2
cove,dune,7
dune,ember,3
fen,glen,1
ash,ash,1
bay,dune,-2
cove,
cove,dune,5
'''


def cartographer(variant):
    closed = ['bay'] if variant == 'transfer' else []
    spec = f'''# Relay route planner contract

Implement graph.load_links(lines), graph.fewest_hops(graph, start, goal), and
graph.cheapest_route(graph, start, goal). Use only the standard library.

load_links parses "a,b,cost" lines into an undirected adjacency dictionary
{{tower: {{neighbor: cost}}}}. Strip each field. Skip lines without exactly
three fields, empty names, self-links, and costs that are not ASCII digits
(the header and negative costs are skipped this way). When a link repeats, keep
the lowest cost in both directions.

fewest_hops uses breadth-first search with collections.deque and returns the
list of towers from start to goal, or None. Explore neighbors in ascending name
order and record each tower's parent the first time it is reached, so ties are
broken by name. Return [start] when start == goal.

cheapest_route uses Dijkstra's algorithm with heapq and returns [total_cost,
path] or None. Push (cost, tower) pairs, skip stale heap entries, and replace a
tower's parent whenever a strictly cheaper total is found.

Both searches return None for a tower missing from the graph. CLOSED is
{closed}: no route may start at, end at, or pass through a closed tower. Neither
search may use recursion; the contract includes a 5,000-tower chain. Write the
regression described in test_regression.py: a later, cheaper path must replace
the first one found. The independent build closes the bay tower.
'''
    readme = f'''# Relay Route Planner

Python 3.12, standard library only. From a fresh extraction run:

{README_COMMANDS}

verify.py loads data/links.csv, skipping malformed and negative links, then
compares the fewest-hop route with the cheapest route. They differ on purpose:
the direct ash-bay link is one hop but costs more than the detour through cove.
Before running, trace both searches on paper and predict the output. In an
interview, state each search's time complexity: O(V + E) for breadth-first
search and O((V + E) log V) for Dijkstra with a binary heap.
'''
    defect = {'graph.py': GRAPH.replace('(nxt not in best or total < best[nxt])', 'nxt not in best')}
    assert defect['graph.py'] != GRAPH
    return package(
        core={'graph.py': GRAPH},
        assets={'settings.py': f'CLOSED = {set(closed) if closed else "set()"}\n', 'contract_tests.py': ROUTE_CONTRACT,
                'data/links.csv': LINKS, 'build-contract.md': spec, '.gitignore': '.venv/\n__pycache__/\n'},
        readme=readme, regression=ROUTE_REGRESSION, runner=ROUTE_RUNNER, defect=defect)


# ---------------------------------------------------------------- Freight Exchange

PAGING = '''import base64
import json
from settings import SORT_KEYS


def parse_limit(raw, default, maximum):
    if raw is None or raw == "":
        return default
    if not isinstance(raw, str) or not (raw.isascii() and raw.isdigit()):
        raise ValueError("limit must be a whole number")
    return min(max(int(raw), 1), maximum)


def encode_cursor(values):
    return base64.urlsafe_b64encode(json.dumps(values).encode()).decode()


def decode_cursor(text):
    if text is None or text == "":
        return None
    try:
        values = json.loads(base64.urlsafe_b64decode(text.encode("ascii")))
    except ValueError:
        raise ValueError("malformed cursor") from None
    if not isinstance(values, list) or len(values) != len(SORT_KEYS) or any(
            isinstance(value, bool) or not isinstance(value, (int, str)) for value in values):
        raise ValueError("malformed cursor")
    return values


def page(rows, cursor, limit):
    after = decode_cursor(cursor)

    def key(row):
        return [row[name] for name in SORT_KEYS]

    try:
        remaining = sorted((row for row in rows if after is None or key(row) > after), key=key)
    except TypeError:
        raise ValueError("cursor does not match the sort keys") from None
    items = remaining[:limit]
    return {"items": items, "next": encode_cursor(key(items[-1])) if len(remaining) > limit else None}
'''

LIMITER = '''import math


class TokenBucket:
    def __init__(self, capacity, rate, clock):
        if capacity < 1 or rate <= 0:
            raise ValueError("capacity and rate must be positive")
        self.capacity = capacity
        self.rate = rate
        self.clock = clock
        self.buckets = {}

    def allow(self, key):
        now = self.clock()
        tokens, last = self.buckets.get(key, (self.capacity, now))
        tokens = min(self.capacity, tokens + (now - last) * self.rate)
        if tokens >= 1:
            self.buckets[key] = (tokens - 1, now)
            return True, 0
        self.buckets[key] = (tokens, now)
        return False, math.ceil((1 - tokens) / self.rate)
'''

CACHE = '''class TTLCache:
    def __init__(self, ttl, clock):
        self.ttl = ttl
        self.clock = clock
        self.entries = {}

    def get(self, key, load):
        now = self.clock()
        entry = self.entries.get(key)
        if entry is not None and now < entry[1]:
            return entry[0], True
        value = load()
        self.entries[key] = (value, now + self.ttl)
        return value, False

    def invalidate(self, key):
        self.entries.pop(key, None)
'''

JOBS = '''from collections import deque


def run_queue(jobs, handler, max_attempts, completed):
    queue = deque((job, 0) for job in jobs)
    result = {"done": [], "skipped": [], "dead": [], "attempts": 0}
    while queue:
        job, tried = queue.popleft()
        if job["id"] in completed:
            result["skipped"].append(job["id"])
            continue
        result["attempts"] += 1
        try:
            handler(job)
        except TimeoutError:
            tried += 1
            if tried >= max_attempts:
                result["dead"].append(job["id"])
            else:
                queue.append((job, tried))
            continue
        except ValueError:
            result["dead"].append(job["id"])
            continue
        completed.add(job["id"])
        result["done"].append(job["id"])
    return result
'''

GATEWAY_RUNNER = '''import json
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
'''

GATEWAY_CONTRACT = '''import unittest
from settings import SORT_KEYS
from paging import parse_limit, encode_cursor, decode_cursor, page
from limiter import TokenBucket
from cache import TTLCache
from jobs import run_queue

ROWS = [{"id": 1, "created": "b"}, {"id": 2, "created": "a"}, {"id": 3, "created": "b"},
        {"id": 4, "created": "a"}, {"id": 5, "created": "c"}]


def all_pages(rows, limit):
    cursor, ids = None, []
    while True:
        result = page(rows, cursor, limit)
        ids.append([row["id"] for row in result["items"]])
        cursor = result["next"]
        if cursor is None:
            return ids


class Clock:
    def __init__(self):
        self.now = 0

    def __call__(self):
        return self.now


class Contract(unittest.TestCase):
    def test_parse_limit(self):
        self.assertEqual([parse_limit(raw, 20, 100) for raw in [None, "", "5", "0", "500"]], [20, 20, 5, 1, 100])
        for raw in ["ten", "-1", "1.5", "\\u0663"]:
            with self.assertRaises(ValueError):
                parse_limit(raw, 20, 100)

    def test_pages_cover_every_row_once_in_key_order(self):
        order = sorted(ROWS, key=lambda row: [row[name] for name in SORT_KEYS])
        pages = all_pages(ROWS, 2)
        self.assertEqual(sum(pages, []), [row["id"] for row in order])
        self.assertTrue(all(len(p) <= 2 for p in pages))
        self.assertEqual(page([], None, 3), {"items": [], "next": None})

    def test_cursor_survives_an_inserted_earlier_row(self):
        first = page(ROWS, None, 2)
        earlier = {name: ("" if name == "created" else 0) for name in SORT_KEYS}
        second = page(ROWS + [earlier], first["next"], 10)
        ids = [row["id"] for row in first["items"] + second["items"]]
        self.assertEqual(sorted(ids), [1, 2, 3, 4, 5])

    def test_cursor_is_opaque_and_validated(self):
        values = [ROWS[0][name] for name in SORT_KEYS]
        self.assertEqual(decode_cursor(encode_cursor(values)), values)
        self.assertIsNone(decode_cursor(None))
        for bad in ["!!!", encode_cursor({"id": 1}), encode_cursor([True] * len(SORT_KEYS)), encode_cursor([1] * (len(SORT_KEYS) + 1)), "\\u00e9"]:
            with self.assertRaises(ValueError):
                page(ROWS, bad, 2)

    def test_token_bucket_bursts_refills_and_reports_retry_after(self):
        clock = Clock()
        bucket = TokenBucket(2, 0.5, clock)
        self.assertEqual([bucket.allow("a") for _ in range(3)], [(True, 0), (True, 0), (False, 2)])
        self.assertEqual(bucket.allow("b"), (True, 0))
        clock.now = 1
        self.assertEqual(bucket.allow("a"), (False, 1))
        clock.now = 2
        self.assertEqual(bucket.allow("a"), (True, 0))
        with self.assertRaises(ValueError):
            TokenBucket(0, 1, clock)

    def test_cache_hits_expires_and_invalidates(self):
        clock, loads = Clock(), []
        cache = TTLCache(10, clock)
        load = lambda: loads.append(clock.now) or len(loads)
        self.assertEqual(cache.get("k", load), (1, False))
        clock.now = 9
        self.assertEqual(cache.get("k", load), (1, True))
        clock.now = 10
        self.assertEqual(cache.get("k", load), (2, False))
        cache.invalidate("k")
        cache.invalidate("missing")
        self.assertEqual(cache.get("k", load), (3, False))

    def test_cache_does_not_store_failed_loads(self):
        cache = TTLCache(10, Clock())
        def broken():
            raise TimeoutError("database slow")
        with self.assertRaises(TimeoutError):
            cache.get("k", broken)
        self.assertEqual(cache.get("k", lambda: "ok"), ("ok", False))

    def test_queue_retries_dead_letters_and_skips_duplicates(self):
        tries = {}
        def handler(job):
            tries[job["id"]] = tries.get(job["id"], 0) + 1
            if job["id"] == "bad":
                raise ValueError("invalid")
            if tries[job["id"]] <= job["fail"]:
                raise TimeoutError("busy")
        completed = {"old"}
        jobs = [{"id": "a", "fail": 1}, {"id": "old", "fail": 0}, {"id": "slow", "fail": 9},
                {"id": "bad", "fail": 0}, {"id": "a", "fail": 0}]
        result = run_queue(jobs, handler, 3, completed)
        self.assertEqual(result, {"done": ["a"], "skipped": ["old", "a"], "dead": ["bad", "slow"], "attempts": 6})
        self.assertEqual(completed, {"old", "a"})
        self.assertEqual(tries["bad"], 1)
'''

GATEWAY_REGRESSION = '''import unittest
from settings import CAPACITY, RATE
from limiter import TokenBucket


class Regression(unittest.TestCase):
    def test_idle_time_never_exceeds_capacity(self):
        now = [0]
        bucket = TokenBucket(CAPACITY, RATE, lambda: now[0])
        bucket.allow("dock")
        now[0] = 1000
        results = [bucket.allow("dock")[0] for _ in range(CAPACITY + 1)]
        self.assertEqual(results, [True] * CAPACITY + [False])
'''

SHIPMENTS = [
    {'id': 1, 'created': '2026-11-02T08:00', 'dest': 'ash'},
    {'id': 2, 'created': '2026-11-01T09:00', 'dest': 'bay'},
    {'id': 3, 'created': '2026-11-02T08:00', 'dest': 'cove'},
    {'id': 4, 'created': '2026-11-01T07:30', 'dest': 'dune'},
    {'id': 5, 'created': '2026-11-03T10:00', 'dest': 'ember'},
    {'id': 6, 'created': '2026-11-02T08:00', 'dest': 'fen'},
    {'id': 7, 'created': '2026-11-01T09:00', 'dest': 'glen'},
]

JOB_LIST = [
    {'id': 'label-0', 'fail': 0},
    {'id': 'label-1', 'fail': 0},
    {'id': 'label-2', 'fail': 1},
    {'id': 'label-3', 'fail': 9},
    {'id': 'label-4', 'invalid': True},
    {'id': 'label-1', 'fail': 0},
]


def freight(variant):
    if variant == 'transfer':
        settings = dict(SORT_KEYS=['created', 'id'], MAX_PAGE=3, CAPACITY=2, RATE=0.5, TTL=30, MAX_ATTEMPTS=2)
    else:
        settings = dict(SORT_KEYS=['id'], MAX_PAGE=2, CAPACITY=3, RATE=1, TTL=30, MAX_ATTEMPTS=3)
    spec = f'''# Freight gateway contract

Implement paging.parse_limit, paging.encode_cursor, paging.decode_cursor,
paging.page, limiter.TokenBucket, cache.TTLCache, and jobs.run_queue. Use only
the standard library and the injected clock; never call time directly.

parse_limit(raw, default, maximum): None or "" returns default. Anything other
than an ASCII digit string raises ValueError. Clamp the value to 1..maximum.

page(rows, cursor, limit) is keyset pagination ordered by SORT_KEYS={settings["SORT_KEYS"]}.
A row's key is the list of its SORT_KEYS values. Return rows whose key is
greater than the decoded cursor (all rows for no cursor), sorted by key, at
most limit of them, as {{"items": rows, "next": cursor_or_None}}. next encodes
the last returned row's key only when more rows remain. A cursor that cannot be
compared with the keys raises ValueError.

encode_cursor(values) is URL-safe base64 of the JSON list. decode_cursor(text)
returns None for None or "", otherwise the decoded list. Raise ValueError unless
it decodes to a list of len(SORT_KEYS) integers or strings (not booleans).

TokenBucket(capacity, rate, clock) raises ValueError unless capacity >= 1 and
rate > 0. allow(key) keeps a separate bucket per key that starts full, refills
rate tokens per second since that key's previous call, and never exceeds
capacity. Return (True, 0) and spend a token, or (False, retry_after) where
retry_after is the whole number of seconds (rounded up) until one token exists.

TTLCache(ttl, clock).get(key, load) returns (value, True) while now < expiry,
otherwise calls load(), stores the value until now + ttl, and returns
(value, False). A failing load stores nothing. invalidate(key) removes a key
and ignores missing keys.

run_queue(jobs, handler, max_attempts, completed) processes jobs first in,
first out. Skip (and record in "skipped") any job whose id is in completed. A
TimeoutError sends the job to the back of the queue until it has failed
max_attempts times, then to "dead". A ValueError is permanent: dead at once.
On success add the id to completed and to "done". Count every handler call in
"attempts". Return {{"done", "skipped", "dead", "attempts"}}.

Write the regression described in test_regression.py: idle time must never
refill a bucket above its capacity. The independent build pages by
(created, id), raises the page size to 3, and tightens the rate limit and retry
budget in settings.py.
'''
    readme = f'''# Freight Gateway

Python 3.12, standard library only. From a fresh extraction run:

{README_COMMANDS}

verify.py exercises four backend-scale building blocks with a fake clock, so
every run is deterministic: cursor pages over data/shipments.json, a token
bucket for two clients, a TTL cache with expiry and invalidation, and a job
queue with retries, a dead letter, and a duplicate delivery that is skipped.

These are in-process versions. In a multi-worker deployment the limiter,
cache, and queue need shared storage such as Redis or PostgreSQL; the
interfaces and tests here stay the same, and the walkthrough should say so.
'''
    defect = {'limiter.py': LIMITER.replace('min(self.capacity, tokens + (now - last) * self.rate)', 'tokens + (now - last) * self.rate')}
    assert defect['limiter.py'] != LIMITER
    return package(
        core={'paging.py': PAGING, 'limiter.py': LIMITER, 'cache.py': CACHE, 'jobs.py': JOBS},
        assets={'settings.py': ''.join(f'{name} = {value!r}\n' for name, value in settings.items()),
                'contract_tests.py': GATEWAY_CONTRACT, 'data/shipments.json': json.dumps(SHIPMENTS, indent=2) + '\n',
                'data/jobs.json': json.dumps(JOB_LIST, indent=2) + '\n', 'build-contract.md': spec,
                '.gitignore': '.venv/\n__pycache__/\n'},
        readme=readme, regression=GATEWAY_REGRESSION, runner=GATEWAY_RUNNER, defect=defect)


clockwork_project = SimpleNamespace(project=clockwork)
route_project = SimpleNamespace(project=cartographer)
gateway_project = SimpleNamespace(project=freight)
