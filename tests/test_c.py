import random
import unittest

from src import module_c, validation
from src.data_loader import Window
from tests import reference as ref


def rand_windows(rng, n):
    out = []
    for i in range(n):
        s = rng.randint(0, 100)
        out.append(Window(i + 1, s, s + rng.randint(1, 30), rng.randint(1, 100)))
    return out


class TestModuleC(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(5)
        for _ in range(40):
            ws = rand_windows(rng, rng.randint(1, 12))
            bc, bv = ref.brute_windows(ws)
            self.assertEqual(len(module_c.greedy_count(ws)), bc)
            self.assertEqual(module_c.weighted_dp(ws)['value'], bv)
            self.assertEqual(module_c.weighted_dp_quadratic(ws)['value'], bv)

    def test_touching_windows_are_compatible(self):
        ws = [Window(1, 0, 10, 5), Window(2, 10, 20, 5)]
        self.assertEqual(module_c.greedy_count(ws), [1, 2])
        self.assertEqual(module_c.weighted_dp(ws)['ids'], [1, 2])

    def test_overlap_of_one_minute_is_not_compatible(self):
        ws = [Window(1, 0, 11, 5), Window(2, 10, 20, 5)]
        self.assertEqual(len(module_c.greedy_count(ws)), 1)

    def test_value_objective_differs_from_count(self):
        ws = [Window(1, 0, 100, 90), Window(2, 0, 10, 5), Window(3, 10, 20, 5)]
        self.assertEqual(len(module_c.greedy_count(ws)), 2)
        self.assertEqual(module_c.weighted_dp(ws)['ids'], [1])

    def test_empty_and_single(self):
        self.assertEqual(module_c.greedy_count([]), [])
        self.assertEqual(module_c.weighted_dp([])['value'], 0)
        self.assertEqual(module_c.weighted_dp([Window(1, 0, 5, 7)])['ids'], [1])

    def test_tier_s_claims(self):
        ds, cl = ref.dataset(), ref.claims()
        for cid in cl.index:
            ws = ds.case(cid).windows
            self.assertEqual(len(module_c.greedy_count(ws)), int(cl.loc[cid, 'window_count_opt']), cid)
            r = module_c.weighted_dp(ws)
            self.assertEqual(r['value'], int(cl.loc[cid, 'window_value_opt']), cid)
            validation.check_windows(ws, r['ids'])

    def test_large_case_two_dps_agree(self):
        ws = ref.dataset().case(ref.cid(41)).windows
        a, b = module_c.weighted_dp(ws), module_c.weighted_dp_quadratic(ws)
        self.assertEqual(a['value'], b['value'])
        validation.check_windows(ws, a['ids'])


if __name__ == '__main__':
    unittest.main()
