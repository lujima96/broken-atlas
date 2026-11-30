from collections import deque


def fewest_hops(links, start, goal):
    if start == goal:
        return 0
    graph = {}
    for a, b in links:
        graph.setdefault(a, []).append(b)
        graph.setdefault(b, []).append(a)
    hops = {start: 0}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for nxt in graph.get(node, []):
            if nxt not in hops:
                hops[nxt] = hops[node] + 1
                if nxt == goal:
                    return hops[nxt]
                queue.append(nxt)
    return None
