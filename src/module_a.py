"""Module A - Relief inventory (0/1 knapsack).
Primary: dynamic programming over capacity, O(nW).  Baseline: greedy by exact value/weight ratio."""
from .structures import merge_sort


def _result(crates, chosen_idx):
    ids = sorted(crates[i].crate_id for i in chosen_idx)
    by_id = {c.crate_id: c for c in crates}
    return {'ids': ids,
            'value': sum(by_id[i].value for i in ids),
            'weight': sum(by_id[i].weight for i in ids)}


def greedy_knapsack(crates, capacity, values=None, ops=None):
    """Take crates by decreasing value/weight (exact cross-multiplication, ties by crate_id
    ascending); skip a crate that does not fit and continue. values: optional list of
    today's values aligned with crates."""
    vals = values if values is not None else [c.value for c in crates]
    idx = list(range(len(crates)))

    def less(i, j):   # i strictly before j
        lhs = vals[i] * crates[j].weight       # ratio_i > ratio_j  <=>  v_i*w_j > v_j*w_i
        rhs = vals[j] * crates[i].weight
        if lhs != rhs:
            return lhs > rhs
        return crates[i].crate_id < crates[j].crate_id

    own = {}
    order = merge_sort(idx, less, own)
    left = capacity
    chosen = []
    examined = 0
    for i in order:
        examined += 1
        w = crates[i].weight
        if w <= left:
            chosen.append(i)
            left -= w
    res = _result(crates, chosen)
    res['value'] = sum(vals[i] for i in chosen)
    if ops is not None:
        ops['comparisons'] = ops.get('comparisons', 0) + own.get('comparisons', 0)
        ops['moves'] = ops.get('moves', 0) + own.get('moves', 0)
        ops['items_examined'] = ops.get('items_examined', 0) + examined
    return res


def dp_knapsack(crates, capacity, values=None, ops=None):
    """Exact 0/1 knapsack. dp[c] = best value with weight budget c (1-D array);
    one bytearray row per item records 'taken' so the set can be rebuilt."""
    vals = values if values is not None else [c.value for c in crates]
    n = len(crates)
    W = capacity
    dp = [0] * (W + 1)
    taken = []
    cells = 0
    for i in range(n):
        w = crates[i].weight
        v = vals[i]
        row = bytearray(W + 1)
        for c in range(W, w - 1, -1):          # downwards: each crate is used at most once
            cand = dp[c - w] + v
            if cand > dp[c]:
                dp[c] = cand
                row[c] = 1
        cells += max(0, W - w + 1)
        taken.append(row)
    c = W
    chosen = []
    for i in range(n - 1, -1, -1):
        if taken[i][c]:
            chosen.append(i)
            c -= crates[i].weight
    res = _result(crates, chosen)
    res['value'] = sum(vals[i] for i in chosen)
    if ops is not None:
        ops['cells'] = ops.get('cells', 0) + cells
        ops['items_examined'] = ops.get('items_examined', 0) + n
    return res
