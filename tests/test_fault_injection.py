import unittest

from tests import fault_injection


class TestFaultInjection(unittest.TestCase):
    def test_every_injected_fault_is_caught(self):
        for name, tm, clean_ok, caught in fault_injection.run_all():
            self.assertTrue(clean_ok, 'clean suite must pass: ' + tm)
            self.assertGreater(caught, 0, 'fault survived: ' + name)


if __name__ == '__main__':
    unittest.main()
