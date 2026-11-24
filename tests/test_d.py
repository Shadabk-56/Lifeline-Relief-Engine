import random
import unittest

from src import module_d, validation
from src.data_loader import Alarm
from tests import reference as ref


def rand_alarms(rng, m):
    t, out = 0, []
    for i in range(m):
        if rng.random() < 0.4:
            t += 1
        out.append(Alarm(i + 1, t, rng.randint(1, 10)))
    return out


class TestModuleD(unittest.TestCase):
    def test_three_queues_agree_and_satisfy_contract(self):
        rng = random.Random(9)
        for _ in range(30):
            al = rand_alarms(rng, rng.randint(1, 80))
            h = module_d.release_heap(al)
            self.assertEqual(h, module_d.release_list_scan(al))
            self.assertEqual(h, module_d.release_bucket(al))
            validation.check_release(al, h)

    def test_urgency_order_and_ties(self):
        al = [Alarm(1, 0, 5), Alarm(2, 0, 9), Alarm(3, 0, 9), Alarm(4, 1, 10)]
        self.assertEqual(module_d.release_heap(al), [(2, 0), (4, 1), (3, 2), (1, 3)])

    def test_same_priority_older_tick_first(self):
        al = [Alarm(1, 3, 7), Alarm(2, 0, 7)]
        self.assertEqual([i for i, _ in module_d.release_heap(al)], [2, 1])

    def test_idle_ticks_are_skipped(self):
        al = [Alarm(1, 0, 3), Alarm(2, 100, 3)]
        self.assertEqual(module_d.release_heap(al), [(1, 0), (2, 100)])

    def test_empty_queue(self):
        self.assertEqual(module_d.release_heap([]), [])
        self.assertEqual(module_d.release_list_scan([]), [])

    def test_real_case_contract(self):
        al = ref.dataset().case(ref.cid(26)).alarms
        validation.check_release(al, module_d.release_heap(al))

    def test_added_tick0_alarm_goes_first(self):
        al = ref.dataset().case(ref.cid(4)).alarms
        extra = al + [Alarm(max(a.alarm_id for a in al) + 1, 0, 10)]
        order = module_d.release_heap(extra)
        top = max(a.priority for a in extra)
        first_ids = [a.alarm_id for a in extra if a.tick == 0 and a.priority == top]
        self.assertEqual(order[0][0], min(first_ids))


if __name__ == '__main__':
    unittest.main()
