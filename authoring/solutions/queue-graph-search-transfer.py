import heapq


def cheapest_cost(roads, start, goal):
    graph = {}
    for a, b, cost in roads:
        graph.setdefault(a, []).append((b, cost))
        graph.setdefault(b, []).append((a, cost))
    best = {start: 0}
    heap = [(0, start)]
    while heap:
        cost, node = heapq.heappop(heap)
        if node == goal:
            return cost
        if cost > best[node]:
            continue
        for nxt, step in graph.get(node, []):
            total = cost + step
            if nxt not in best or total < best[nxt]:
                best[nxt] = total
                heapq.heappush(heap, (total, nxt))
    return None
