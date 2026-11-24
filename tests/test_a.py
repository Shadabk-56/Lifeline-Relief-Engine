import random
import unittest

from src import module_a, validation
from src.data_loader import Crate
from tests import reference as ref


def rand_crates(rng, n):
    return [Crate(i + 1, rng.randrange(5), rng.randint(1, 20), rng.randint(10, 100), 0, 0) for i in range(n)]


class TestModuleA(unittest.TestCase):
    def test_dp_matches_brute_force_random(self):
        rng = random.Random(1)
        for _ in range(60):
            cr = rand_crates(rng, rng.randint(1, 11))
            cap = max(1, rng.randint(1, sum(c.weight for c in cr)))
            r = module_a.dp_knapsack(cr, cap)
            self.assertEqual(r['value'], ref.brute_knapsack(cr, cap))
            validation.check_load(cr, r['ids'], cap)

    def test_dp_matches_tier_s_claims(self):
        ds, cl = ref.dataset(), ref.claims()
        for cid in cl.index:
            case = ds.case(cid)
            r = module_a.dp_knapsack(case.crates, case.capacity)
            self.assertEqual(r['value'], int(cl.loc[cid, 'cargo_opt']), cid)

    def test_greedy_is_feasible_and_never_better(self):
        rng = random.Random(2)
        for _ in range(60):
            cr = rand_crates(rng, rng.randint(1, 30))
            cap = max(1, sum(c.weight for c in cr) // 3)
            g, d = module_a.greedy_knapsack(cr, cap), module_a.dp_knapsack(cr, cap)
            validation.check_load(cr, g['ids'], cap)
            self.assertLessEqual(g['value'], d['value'])

    def test_greedy_ratio_tie_breaks_by_crate_id(self):
        cr = [Crate(1, 0, 2, 10, 0, 0), Crate(2, 0, 2, 10, 0, 0), Crate(3, 0, 2, 10, 0, 0)]
        self.assertEqual(module_a.greedy_knapsack(cr, 4)['ids'], [1, 2])

    def test_ratio_is_exact_not_float(self):
        # 1/3 vs 333333333/1000000000 differ by 1e-10 in value; exact comparison must see it
        cr = [Crate(1, 0, 3, 1, 0, 0), Crate(2, 0, 1000000000 // 1, 333333333, 0, 0)]
        self.assertEqual(module_a.greedy_knapsack(cr, 3)['ids'], [1])

    def test_boundaries(self):
        cr = [Crate(1, 0, 5, 50, 0, 0)]
        self.assertEqual(module_a.dp_knapsack(cr, 5)['ids'], [1])          # exactly full
        self.assertEqual(module_a.dp_knapsack(cr, 4)['ids'], [])           # nothing fits
        self.assertEqual(module_a.dp_knapsack([], 10)['value'], 0)         # no crates
        self.assertEqual(module_a.greedy_knapsack(cr, 4)['ids'], [])

    def test_trap_47_greedy_below_60_percent(self):
        case = ref.dataset().case(ref.cid(47))
        g, d = module_a.greedy_knapsack(case.crates, case.capacity), module_a.dp_knapsack(case.crates, case.capacity)
        self.assertLessEqual(g['value'] * 100, 60 * d['value'])
        validation.check_load(case.crates, d['ids'], case.capacity)

    def test_todays_values_used(self):
        cr = [Crate(1, 0, 5, 10, 0, 0), Crate(2, 3, 5, 10, 0, 0)]
        r = module_a.dp_knapsack(cr, 5, values=[10, 20])
        self.assertEqual((r['ids'], r['value']), ([2], 20))


if __name__ == '__main__':
    unittest.main()
