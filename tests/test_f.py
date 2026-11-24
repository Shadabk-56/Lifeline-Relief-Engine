import itertools
import unittest

from src import module_b, module_f, validation
from src.data_loader import Road, synthetic_network
from tests import reference as ref


def brute_mst_cost(V, roads):
    best = None
    for combo in itertools.combinations(roads, V - 1):
        parent = list(range(V))

        def find(x):
            while parent[x] != x:
                x = parent[x]
            return x
        ok = True
        for r in combo:
            a, b = find(r.u), find(r.v)
            if a == b:
                ok = False
                break
            parent[a] = b
        if ok:
            c = sum(r.cable for r in combo)
            best = c if best is None else min(best, c)
    return best


class TestModuleF(unittest.TestCase):
    def test_against_brute_force_small(self):
        for seed in range(8):
            case = synthetic_network(6, seed, extra_ratio=1.0)
            net = module_b.Network(case.V, case.roads, case.penalty)
            nodes = list(range(6))
            k, p = module_f.kruskal(net, nodes), module_f.prim_array(net, nodes)
            self.assertEqual(k['cost'], p['cost'])
            self.assertEqual(k['cost'], brute_mst_cost(6, case.roads))
            validation.check_cable(net, nodes, k['roads'], k['cost'])

    def test_forest_when_closures_split_the_map(self):
        roads = [Road(0, 0, 1, 1, 7), Road(1, 1, 2, 1, 3), Road(2, 2, 3, 1, 9)]
        net = module_b.Network(4, roads, [0] * 4, blocked={2})
        level, _ = module_b.bfs_fewest(net, 0)
        reach = module_b.reachable_set(level)
        self.assertEqual(reach, [0, 1, 2])
        self.assertEqual(module_f.kruskal(net, reach)['cost'], 10)

    def test_single_location(self):
        net = module_b.Network(2, [Road(0, 0, 1, 1, 5)], [0, 0], blocked={0})
        self.assertEqual(module_f.kruskal(net, [0]), {'roads': [], 'cost': 0})
        self.assertEqual(module_f.prim_array(net, [0]), {'roads': [], 'cost': 0})

    def test_real_cases_kruskal_equals_prim(self):
        ds = ref.dataset()
        for cid in (ref.cid(0), ref.cid(23), ref.cid(41)):
            case = ds.case(cid)
            net = module_b.Network(case.V, case.roads, case.penalty)
            nodes = list(range(case.V))
            k = module_f.kruskal(net, nodes)
            self.assertEqual(k['cost'], module_f.prim_array(net, nodes)['cost'], cid)
            validation.check_cable(net, nodes, k['roads'], k['cost'])


if __name__ == '__main__':
    unittest.main()
