"""Experiment runner. For every module: at least five geometrically spaced sizes, primary vs
baseline on identical inputs, 1 discarded warm-up + 5 timed runs (median, IQR), operation counts,
peak extra memory, DNF after 5 minutes, one row per run in results/results.csv.

  python -m src.experiments --data cases.xlsx --out results            (full run)
  python -m src.experiments --data cases.xlsx --out results --quick    (small sizes, smoke test)
  python -m src.experiments --only A B                                 (some modules)"""
import argparse
import csv
import json
import os
import platform
import queue
import sys
import time
import tracemalloc

import numpy as np

from . import module_a, module_b, module_c, module_d, module_f
from .data_loader import (Dataset, default_source, pool_alarms, pool_crates, pool_windows, synthetic_network)

SEED = 31
COLUMNS = ['module', 'experiment', 'algorithm', 'instance', 'size', 'size2', 'time_s', 'time_iqr_s',
           'ops', 'mem_bytes', 'status', 'note']

SIZES = {
    'A': [100, 200, 400, 800, 1600],
    'B': [250, 500, 1000, 2000, 4000],
    'C': [500, 1000, 2000, 4000, 8000],
    'D': [1000, 2000, 4000, 8000, 16000],
    'F': [250, 500, 1000, 2000, 4000],
}
QUICK = {'A': [20, 40, 80, 160, 320], 'B': [50, 100, 200, 400, 800], 'C': [100, 200, 400, 800, 1600],
         'D': [100, 200, 400, 800, 1600], 'F': [50, 100, 200, 400, 800]}

# which counters make up the single 'ops' number of a row (defined in the README)
OPS_MAIN = {
    ('A', 'dp'): ['cells'], ('A', 'greedy_ratio'): ['comparisons'],
    ('B', 'dijkstra_heap'): ['relaxations'], ('B', 'dijkstra_array'): ['relaxations', 'comparisons'],
    ('B', 'bellman_ford'): ['relaxations'],
    ('C', 'dp_bsearch'): ['comparisons', 'pred_steps'], ('C', 'dp_quadratic'): ['comparisons', 'pred_steps'],
    ('C', 'greedy_count'): ['comparisons'],
    ('D', 'heap'): ['comparisons'], ('D', 'list_scan'): ['comparisons'], ('D', 'bucket'): ['comparisons'],
    ('F', 'kruskal'): ['comparisons', 'find_steps'], ('F', 'prim_array'): ['comparisons', 'edges_examined'],
}
PRIMARY = {('A', 'dp'), ('B', 'dijkstra_heap'), ('C', 'dp_bsearch'), ('D', 'heap'), ('F', 'kruskal')}


# ------------------------------------------------------------------ instance builders
def _pool_cases(ds):
    """Consecutive cases of our sample (tier M, master order) used to build pooled instances.
    On our own cases.xlsx (no sample folder) the tier-M cases 20..39 play that role."""
    df = ds.cases_df
    ids = list(df[df['tier'] == 'M'].index) or ds.case_ids()
    return [ds.case(c) for c in ids]


def build(module, size, data):
    """Returns (instance dict, size2, instance description)."""
    if module == 'A':
        cases = _pool_cases(Dataset(data))
        crates = pool_crates(cases, size)
        W = max(1, int(0.3 * sum(c.weight for c in crates)))
        return {'crates': crates, 'W': W}, W, 'pooled crates, W=30% of total weight'
    if module == 'C':
        cases = _pool_cases(Dataset(data))
        return {'windows': pool_windows(cases, size)}, 0, 'pooled windows (shifted by 1440 min per case)'
    if module == 'D':
        cases = _pool_cases(Dataset(data))
        return {'alarms': pool_alarms(cases, size)}, 0, 'pooled alarms (ticks shifted past previous case)'
    case = synthetic_network(size, SEED + size)
    net = module_b.Network(case.V, case.roads, case.penalty)
    return {'net': net, 'nodes': list(range(size))}, len(case.roads), 'synthetic connected network, seed %d' % (SEED + size)


def runner(module, algo):
    def run(inst, ops):
        if module == 'A':
            fn = module_a.dp_knapsack if algo == 'dp' else module_a.greedy_knapsack
            return fn(inst['crates'], inst['W'], None, ops)
        if module == 'B':
            fn = {'dijkstra_heap': module_b.dijkstra_heap, 'dijkstra_array': module_b.dijkstra_array,
                  'bellman_ford': module_b.bellman_ford}[algo]
            return fn(inst['net'], 0, ops)
        if module == 'C':
            if algo == 'greedy_count':
                return module_c.greedy_count(inst['windows'], ops)
            fn = module_c.weighted_dp if algo == 'dp_bsearch' else module_c.weighted_dp_quadratic
            return fn(inst['windows'], ops)
        if module == 'D':
            fn = {'heap': module_d.release_heap, 'list_scan': module_d.release_list_scan,
                  'bucket': module_d.release_bucket}[algo]
            return fn(inst['alarms'], ops)
        fn = module_f.kruskal if algo == 'kruskal' else module_f.prim_array
        return fn(inst['net'], inst['nodes'], ops)
    return run


ALGOS = {
    'A': ['dp', 'greedy_ratio'],
    'B': ['dijkstra_heap', 'bellman_ford', 'dijkstra_array'],
    'C': ['dp_bsearch', 'dp_quadratic', 'greedy_count'],
    'D': ['heap', 'list_scan', 'bucket'],
    'F': ['kruskal', 'prim_array'],
}
EXPERIMENT = {'A': 'knapsack_vs_n', 'B': 'shortest_path_vs_V', 'C': 'scheduling_vs_n',
              'D': 'queue_vs_m', 'F': 'spanning_tree_vs_V'}


def _algo_key(module, algo):
    return 'greedy' if (module == 'A' and algo == 'greedy_ratio') else algo


def _child(spec, q):
    """Runs in a fresh process: build the instance, 1 warm-up, 5 timed runs, one counted run,
    one memory run. Reports every run to the parent so a run over the limit can be killed."""
    try:
        module, algo, size, data = spec
        inst, size2, desc = build(module, size, data)
        run = runner(module, 'greedy' if (module == 'A' and algo == 'greedy_ratio') else algo)
        q.put(('meta', size2, desc))
        run(inst, None)                               # warm-up, discarded
        for _ in range(5):
            t = time.perf_counter()
            run(inst, None)
            q.put(('t', time.perf_counter() - t))
        ops = {}
        run(inst, ops)
        q.put(('ops', ops))
        tracemalloc.start()
        run(inst, None)
        q.put(('mem', tracemalloc.get_traced_memory()[1]))
        tracemalloc.stop()
        q.put(('done',))
    except Exception as exc:                          # report, never hang
        q.put(('err', repr(exc)))


def measure(module, algo, size, data, timeout):
    import multiprocessing as mp
    ctx = mp.get_context('spawn')
    q = ctx.Queue()
    p = ctx.Process(target=_child, args=((module, algo, size, data), q))
    p.start()
    times, ops, mem, size2, desc, status, note = [], {}, None, 0, '', 'OK', ''
    while True:
        try:
            msg = q.get(timeout=timeout)
        except queue.Empty:
            p.kill()
            if len(times) == 5 and ops:           # timing finished; only the memory run was too slow
                note = 'memory run (tracemalloc) exceeded %d s: mem_bytes not measured' % timeout
                break
            status, note = 'DNF', 'a single run exceeded %d s' % timeout
            break
        if msg[0] == 'meta':
            size2, desc = msg[1], msg[2]
        elif msg[0] == 't':
            times.append(msg[1])
        elif msg[0] == 'ops':
            ops = msg[1]
        elif msg[0] == 'mem':
            mem = msg[1]
        elif msg[0] == 'err':
            status, note = 'FAIL', msg[1]
            break
        elif msg[0] == 'done':
            break
    p.join(5)
    return times, ops, mem, size2, desc, status, note


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default=default_source())
    ap.add_argument('--out', default='results')
    ap.add_argument('--quick', action='store_true')
    ap.add_argument('--only', nargs='*', default=list(SIZES))
    ap.add_argument('--timeout', type=int, default=None)
    a = ap.parse_args(argv)
    timeout = a.timeout or (30 if a.quick else 300)
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, 'results_quick.csv' if a.quick else 'results.csv')
    sizes = QUICK if a.quick else SIZES
    with open(os.path.join(a.out, 'environment.txt'), 'w') as fh:
        fh.write('python %s\nplatform %s\nprocessor %s\nnumpy %s\nsingle-threaded, one process per measurement\n'
                 'timing: 1 discarded warm-up, median of 5 runs, IQR = Q3-Q1 (numpy linear percentiles); '
                 'data loading and instance building excluded; timeout %d s\nquick=%s\n' % (
                     sys.version.split()[0], platform.platform(), platform.processor(), np.__version__,
                     timeout, a.quick))
    with open(path, 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(COLUMNS)
        for module in a.only:
            for algo in ALGOS[module]:
                dnf = False
                for size in sizes[module]:
                    if dnf:
                        row = [module, EXPERIMENT[module], algo, '', size, '', '', '', '', '', 'DNF',
                               'skipped: a smaller size already exceeded the time limit']
                    else:
                        times, ops, mem, size2, desc, status, note = measure(module, algo, size, a.data, timeout)
                        if status == 'OK':
                            arr = np.array(times)
                            med = float(np.median(arr))
                            iqr = float(np.percentile(arr, 75) - np.percentile(arr, 25))
                            keys = OPS_MAIN[(module, algo)]
                            main_ops = sum(ops.get(k, 0) for k in keys)
                            note = (note + ' ' if note else '') + json.dumps({'ops_main': keys, 'ops_all': ops})
                            row = [module, EXPERIMENT[module], algo, desc, size, size2, '%.6f' % med,
                                   '%.6f' % iqr, main_ops, mem if mem is not None else '', 'OK', note]
                        else:
                            dnf = status == 'DNF'
                            row = [module, EXPERIMENT[module], algo, desc, size, size2, '', '', '', '', status, note]
                    w.writerow(row)
                    fh.flush()
                    print(' '.join(str(x) for x in row[:8]), row[10], flush=True)
    print('written', path)
    return 0


if __name__ == '__main__':
    sys.exit(main())
