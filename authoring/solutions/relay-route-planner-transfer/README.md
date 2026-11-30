# Relay Route Planner

Python 3.12, standard library only. From a fresh extraction run:

python verify.py
python -m unittest -v contract_tests test_regression

verify.py loads data/links.csv, skipping malformed and negative links, then
compares the fewest-hop route with the cheapest route. They differ on purpose:
the direct ash-bay link is one hop but costs more than the detour through cove.
Before running, trace both searches on paper and predict the output. In an
interview, state each search's time complexity: O(V + E) for breadth-first
search and O((V + E) log V) for Dijkstra with a binary heap.
