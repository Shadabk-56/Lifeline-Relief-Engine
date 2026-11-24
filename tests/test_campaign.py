"""Integration tests: the seven-day campaign on several cases (S, M, L and a trap)."""
import unittest

from src import campaign
from tests import reference as ref


class TestCampaign(unittest.TestCase):
    CASES = [ref.cid(4), ref.cid(23), ref.cid(41), ref.cid(47)]

    def test_campaign_runs_and_all_invariants_hold(self):
        ds = ref.dataset()
        for cid in self.CASES:
            days = campaign.play_campaign(ds.case(cid))
            self.assertEqual([d['day'] for d in days], list(range(1, 8)))
            for d in days:
                self.assertTrue(d['checks'])

    def test_calendar_effects(self):
        case = ref.dataset().case(ref.cid(47))
        days = {d['day']: d for d in campaign.play_campaign(case)}
        self.assertEqual(days[7]['load'], None)                                  # no loading on day 7
        self.assertEqual(days[2]['alarms']['count'], len(case.alarms) + 1)       # extra alarm
        self.assertEqual(days[5]['alarms']['count'], len(case.alarms) + 1)
        self.assertEqual(days[1]['alarms']['count'], len(case.alarms))

    def test_world_of_the_day(self):
        case = ref.dataset().case(ref.cid(4))
        w2 = campaign.day_world(case, 2)
        self.assertEqual(w2['minutes_fn'](7), 11)                                # ceil(1.5*7)
        self.assertEqual(w2['mult'][3], 2)
        self.assertEqual(w2['blocked'], set(case.waves[0]))
        w4 = campaign.day_world(case, 4)
        self.assertEqual(w4['penalty_fn'](2), 4)
        self.assertEqual(w4['penalty_fn'](1), 1)
        w6 = campaign.day_world(case, 6)
        self.assertEqual(w6['blocked'], set(r for w in case.waves for r in w))
        self.assertEqual(campaign.day_world(case, 5)['mult'][2], 3)

    def test_unreachable_destination_is_skipped_not_crashed(self):
        ds = ref.dataset()
        skipped = 0
        for cid in ds.case_ids():
            case = ds.case(cid)
            if case.scenario == 5 and case.tier != 'X':
                for d in campaign.play_campaign(case):
                    if not d['trip_made']:
                        skipped += 1
                        self.assertIsNone(d['route'])
                        self.assertIsNone(d['load'])
        self.assertGreater(skipped, 0)          # story 5 must cut a target off

    def test_greedy_loses_in_trap_47(self):
        d1 = campaign.play_campaign(ref.dataset().case(ref.cid(47)))[0]
        self.assertLess(d1['load']['greedy_pct_of_opt'], 60)


if __name__ == '__main__':
    unittest.main()
