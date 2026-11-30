import heapq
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
