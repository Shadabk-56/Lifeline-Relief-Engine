"""Trusted references, kept separate from src/: brute force on tiny inputs, the tier-S claims
of cases.xlsx, and a shared dataset fixture."""
import itertools
import os

import pandas as pd

from src.data_loader import Dataset

DATA = os.environ.get('LIFELINE_DATA', 'data/sample' if os.path.isdir('data/sample') else 'cases.xlsx')
_ds = None


def dataset():
    global _ds
    if _ds is None:
        _ds = Dataset(DATA)
    return _ds


def claims():
    if os.path.isdir(DATA):
        return pd.read_csv(os.path.join(DATA, 'claims.csv'), dtype={'case_id': str}).set_index('case_id')
    return pd.read_excel(DATA, sheet_name='claims', dtype={'case_id': str}).set_index('case_id')


def cid(case_no):
    """case_id of the first case with this case_no (works for cases.xlsx and for the master dataset)."""
    df = dataset().cases_df
    exact = df[df['case_no'] == case_no]
    if len(exact):
        return exact.index[0]
    tier = 'S' if case_no < 20 else 'M' if case_no < 40 else 'L' if case_no < 46 else 'X'
    return df[df['tier'] == tier].index[0]


def brute_knapsack(crates, capacity):
    best = 0
    for mask in range(1 << len(crates)):
        w = v = 0
        for i, c in enumerate(crates):
            if mask >> i & 1:
                w += c.weight
                v += c.value
        if w <= capacity and v > best:
            best = v
    return best


def brute_windows(windows):
    """returns (max count, max value) by subset enumeration; windows must be few (<= 16)."""
    best_c = best_v = 0
    n = len(windows)
    for mask in range(1 << n):
        chosen = sorted((windows[i] for i in range(n) if mask >> i & 1), key=lambda w: (w.start, w.finish))
        if any(a.finish > b.start for a, b in zip(chosen, chosen[1:])):
            continue
        best_c = max(best_c, len(chosen))
        best_v = max(best_v, sum(w.value for w in chosen))
    return best_c, best_v


def floyd(V, arcs):
    INF = float('inf')
    d = [[INF] * V for _ in range(V)]
    for i in range(V):
        d[i][i] = 0
    for u, v, c in arcs:
        d[u][v] = min(d[u][v], c)
    for k in range(V):
        for i in range(V):
            for j in range(V):
                if d[i][k] + d[k][j] < d[i][j]:
                    d[i][j] = d[i][k] + d[k][j]
    return d
