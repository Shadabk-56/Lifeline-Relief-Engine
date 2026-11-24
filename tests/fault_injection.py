"""Fault injection: plant a deliberate bug in one function, run the matching test file, and
require that the suite FAILS. A mutant that survives means the tests are too weak.
Run:  python -m tests.fault_injection     (writes results/fault_injection_report.txt)"""
import inspect
import io
import os
import sys
import textwrap
import unittest

from src import module_a, module_b, module_c, module_d, module_f

# (name, module, function, text to find, replacement, test module that must catch it)
MUTANTS = [
    ('A1 wrong boundary: crate that exactly fills the truck is never taken',
     module_a, 'dp_knapsack', 'range(W, w - 1, -1)', 'range(W, w, -1)', 'tests.test_a'),
    ('A2 wrong tie rule: equal ratios broken by crate_id descending',
     module_a, 'greedy_knapsack', 'return crates[i].crate_id < crates[j].crate_id',
     'return crates[i].crate_id > crates[j].crate_id', 'tests.test_a'),
    ('B1 wrong cost model: penalty of the source instead of the destination',
     module_b, 'dijkstra_heap', 'nd = d + m + pen[v]', 'nd = d + m + pen[u]', 'tests.test_b'),
    ('C1 wrong compatibility: touching windows treated as overlapping',
     module_c, 'greedy_count', 'w.start >= last', 'w.start > last', 'tests.test_c'),
    ('D1 wrong tie rule: equal urgency broken by alarm_id descending',
     module_d, 'release_heap', 'h.push((-a.priority, a.tick, a.alarm_id))',
     'h.push((-a.priority, a.tick, -a.alarm_id))', 'tests.test_d'),
    ('F1 missing check: Kruskal takes the most expensive edges first',
     module_f, 'kruskal', '(a[4], a[0]) < (b[4], b[0])', '(a[4], a[0]) > (b[4], b[0])', 'tests.test_f'),
]


def build_mutant(module, func, old, new):
    src = textwrap.dedent(inspect.getsource(getattr(module, func)))
    if old not in src:
        raise RuntimeError('mutation text not found in %s' % func)
    ns = dict(module.__dict__)
    exec(compile(src.replace(old, new, 1), '<mutant>', 'exec'), ns)
    return ns[func]


def run_suite(test_module):
    suite = unittest.defaultTestLoader.loadTestsFromName(test_module)
    res = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    return res


def run_all():
    rows = []
    for name, module, func, old, new, tm in MUTANTS:
        original = getattr(module, func)
        clean = run_suite(tm)
        setattr(module, func, build_mutant(module, func, old, new))
        try:
            res = run_suite(tm)
        finally:
            setattr(module, func, original)
        caught = len(res.failures) + len(res.errors)
        rows.append((name, tm, clean.wasSuccessful(), caught))
    return rows


def main():
    rows = run_all()
    lines = ['FAULT-INJECTION REPORT', '=' * 60]
    for name, tm, clean_ok, caught in rows:
        lines.append('%s\n   suite %s: clean run %s | with the bug: %d failing test(s) -> %s' % (
            name, tm, 'passes' if clean_ok else 'FAILS', caught, 'CAUGHT' if caught else 'SURVIVED (tests too weak)'))
    ok = all(c and k for _, _, k, c in rows)
    lines.append('=' * 60)
    lines.append('ALL %d INJECTED FAULTS CAUGHT' % len(rows) if ok else 'SOME FAULTS WERE NOT CAUGHT')
    text = '\n'.join(lines)
    print(text)
    os.makedirs('results', exist_ok=True)
    with open('results/fault_injection_report.txt', 'w') as fh:
        fh.write(text + '\n')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
