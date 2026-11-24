"""Module C - Rescue scheduling (interval scheduling). Touching windows are compatible.
Primary: earliest-finish greedy (count), weighted-interval DP with binary search (value),
O(n log n).  Baseline: weighted-interval DP with linear predecessor search, O(n^2)."""
from .structures import merge_sort


def _by_finish(windows, ops=None):
    return merge_sort(windows, lambda a, b: (a.finish, a.window_id) < (b.finish, b.window_id), ops)


def greedy_count(windows, ops=None):
    """Earliest finish first; optimal for the number of compatible windows."""
    own = {}
    ws = _by_finish(windows, own)
    chosen = []
    last = None
    for w in ws:
        if last is None or w.start >= last:
            chosen.append(w)
            last = w.finish
    if ops is not None:
        ops['comparisons'] = ops.get('comparisons', 0) + own.get('comparisons', 0)
        ops['items_examined'] = ops.get('items_examined', 0) + len(ws)
    return sorted(w.window_id for w in chosen)


def _predecessors_binary(ws, ops):
    """p[j] = number of windows (in finish order) that finish <= start of window j."""
    n = len(ws)
    fin = [w.finish for w in ws]
    p = [0] * n
    steps = 0
    for j in range(n):
        lo, hi = 0, j                       # windows before j; finish <= start_j <= finish_j
        s = ws[j].start
        while lo < hi:
            mid = (lo + hi) // 2
            steps += 1
            if fin[mid] <= s:
                lo = mid + 1
            else:
                hi = mid
        p[j] = lo
    ops['pred_steps'] = steps
    return p


def _predecessors_linear(ws, ops):
    n = len(ws)
    p = [0] * n
    steps = 0
    for j in range(n):
        s = ws[j].start
        k = j
        while k > 0:
            steps += 1
            if ws[k - 1].finish <= s:
                break
            k -= 1
        p[j] = k
    ops['pred_steps'] = steps
    return p


def _dp(windows, pred_fn, available=None, ops=None):
    own = {}
    ws = _by_finish(windows, own)
    n = len(ws)
    p = pred_fn(ws, own)
    best = [0] * (n + 1)
    take = [False] * n
    for j in range(1, n + 1):
        with_j = ws[j - 1].value + best[p[j - 1]]
        if with_j > best[j - 1]:
            best[j] = with_j
            take[j - 1] = True
        else:
            best[j] = best[j - 1]
    chosen = []
    j = n
    while j > 0:
        if take[j - 1]:
            chosen.append(ws[j - 1])
            j = p[j - 1]
        else:
            j -= 1
    if ops is not None:
        ops['comparisons'] = ops.get('comparisons', 0) + own.get('comparisons', 0)
        ops['pred_steps'] = ops.get('pred_steps', 0) + own.get('pred_steps', 0)
        ops['cells'] = ops.get('cells', 0) + n
    return {'ids': sorted(w.window_id for w in chosen), 'value': best[n]}


def weighted_dp(windows, ops=None):
    return _dp(windows, _predecessors_binary, ops=ops)


def weighted_dp_quadratic(windows, ops=None):
    return _dp(windows, _predecessors_linear, ops=ops)
