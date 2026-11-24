import random
import unittest

from src import module_b, validation
from src.data_loader import Road, synthetic_network
from tests import reference as ref

INF = float('inf')


def net_of(case, blocked=()):
    return module_b.Network(case.V, case.roads, case.penalty, blocked)


class TestModuleB(unittest.TestCase):
    def test_penalty_belongs_to_destination(self):
        roads = [Road(0, 0, 1, 10, 5), Road(1, 1, 2, 10, 5)]
        net = module_b.Network(3, roads, [0, 4, 6])
        d, _ = module_b.dijkstra_heap(net, 0)
        self.assertEqual(d, [0, 14, 30])                 # 10+4, then 10+6
        d2, _ = module_b.dijkstra_heap(net, 2)
        self.assertEqual(d2[1], 10 + 4)                   # step 2->1 pays penalty of 1
        self.assertEqual(d2[0], 10 + 4 + 10 + 0)

    def test_three_algorithms_agree_with_floyd(self):
        for seed in range(6):
            case = synthetic_network(25, seed)
            net = net_of(case)
            arcs = []
            for rn, u, v, m, _c in net.edges:
                arcs += [(u, v, m + net.penalty[v]), (v, u, m + net.penalty[u])]
            d = ref.floyd(25, arcs)[0]
            for fn in (module_b.dijkstra_heap, module_b.dijkstra_array, module_b.bellman_ford):
                self.assertEqual(fn(net, 0)[0], d, fn.__name__)

    def test_blocked_roads_and_unreachable(self):
        roads = [Road(0, 0, 1, 5, 1), Road(1, 1, 2, 5, 1)]
        net = module_b.Network(3, roads, [0, 0, 0], blocked={1})
        d, p = module_b.dijkstra_heap(net, 0)
        self.assertEqual(d[2], INF)
        self.assertIsNone(module_b.route_to(p, 0, 2))
        level, _ = module_b.bfs_fewest(net, 0)
        self.assertEqual(module_b.reachable_set(level), [0, 1])

    def test_route_is_valid_and_costed(self):
        case = synthetic_network(60, 3)
        net = net_of(case)
        d, p = module_b.dijkstra_heap(net, 0)
        for dst in (5, 17, 59):
            path = module_b.route_to(p, 0, dst)
            validation.check_route(net, path, 0, dst, d[dst])

    def test_bfs_fewest_roads_ascending_ids(self):
        # square 0-1, 0-2, 1-3, 2-3: two 2-road routes to 3; ascending-id rule picks via 1
        roads = [Road(0, 0, 1, 1, 1), Road(1, 0, 2, 1, 1), Road(2, 1, 3, 1, 1), Road(3, 2, 3, 1, 1)]
        net = module_b.Network(4, roads, [0, 0, 0, 0])
        level, parent = module_b.bfs_fewest(net, 0)
        self.assertEqual(module_b.route_to(parent, 0, 3), [0, 1, 3])
        self.assertEqual(level, [0, 1, 1, 2])

    def test_trap_48_fewest_roads_costs_more(self):
        case = ref.dataset().case(ref.cid(48))
        net = net_of(case)
        d, p = module_b.dijkstra_heap(net, 0)
        level, bp = module_b.bfs_fewest(net, 0)
        worst = 0
        for t in case.targets:
            fp = module_b.route_to(bp, 0, t)
            worst = max(worst, module_b.route_cost(net, fp) / d[t])
        self.assertGreaterEqual(worst, 1.5)

    def test_real_cases_dijkstra_equals_bellman_ford(self):
        ds = ref.dataset()
        for cid in (ref.cid(0), ref.cid(7), ref.cid(23), ref.cid(41)):
            case = ds.case(cid)
            net = net_of(case)
            self.assertEqual(module_b.dijkstra_heap(net, 0)[0], module_b.bellman_ford(net, 0)[0], cid)


if __name__ == '__main__':
    unittest.main()
