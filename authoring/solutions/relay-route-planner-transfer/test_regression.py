import unittest
from graph import load_links, cheapest_route


class Regression(unittest.TestCase):
    def test_a_later_cheaper_path_replaces_the_first_one_found(self):
        graph = load_links(["a,b,4", "a,c,1", "c,b,1"])
        self.assertEqual(cheapest_route(graph, "a", "b"), [2, ["a", "c", "b"]])
