from pathlib import Path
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
