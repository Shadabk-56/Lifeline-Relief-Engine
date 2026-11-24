"""Module D - Emergency queue. One alarm is released per tick, most urgent among those present.
Urgency: priority descending, tick ascending, alarm_id ascending (a total order).
Primary: binary heap, O(m log m).  Baseline: unsorted list with linear scan, O(m^2).
Extra: bucket queue (10 priorities)."""
from .structures import MinHeap, merge_sort


def _arrivals(alarms):
    return merge_sort(alarms, lambda a, b: (a.tick, a.alarm_id) < (b.tick, b.alarm_id))


def release_heap(alarms, ops=None):
    arr = _arrivals(alarms)
    h = MinHeap()
    out = []
    i, n = 0, len(arr)
    t = arr[0].tick if n else 0
    while i < n or len(h):
        if not len(h) and arr[i].tick > t:
            t = arr[i].tick                       # idle ticks: nothing present
        while i < n and arr[i].tick <= t:
            a = arr[i]
            h.push((-a.priority, a.tick, a.alarm_id))
            i += 1
        _, _tick, aid = h.pop()
        out.append((aid, t))
        t += 1
    if ops is not None:
        ops['comparisons'] = h.comparisons
        ops['moves'] = h.moves
    return out


def release_list_scan(alarms, ops=None):
    arr = _arrivals(alarms)
    pending = []
    out = []
    i, n = 0, len(arr)
    t = arr[0].tick if n else 0
    comps = 0
    while i < n or pending:
        if not pending and arr[i].tick > t:
            t = arr[i].tick
        while i < n and arr[i].tick <= t:
            a = arr[i]
            pending.append((-a.priority, a.tick, a.alarm_id))
            i += 1
        best = 0
        for k in range(1, len(pending)):
            comps += 1
            if pending[k] < pending[best]:
                best = k
        item = pending[best]
        pending[best] = pending[-1]               # order inside the list is irrelevant
        pending.pop()
        out.append((item[2], t))
        t += 1
    if ops is not None:
        ops['comparisons'] = comps
    return out


def release_bucket(alarms, ops=None):
    """10 FIFO buckets; arrivals are fed in (tick, id) order so each bucket stays in urgency order."""
    arr = _arrivals(alarms)
    buckets = [[] for _ in range(11)]
    heads = [0] * 11
    out = []
    i, n = 0, len(arr)
    t = arr[0].tick if n else 0
    present = 0
    checks = 0
    while i < n or present:
        if not present and arr[i].tick > t:
            t = arr[i].tick
        while i < n and arr[i].tick <= t:
            buckets[arr[i].priority].append(arr[i].alarm_id)
            present += 1
            i += 1
        for p in range(10, 0, -1):
            checks += 1
            if heads[p] < len(buckets[p]):
                out.append((buckets[p][heads[p]], t))
                heads[p] += 1
                present -= 1
                break
        t += 1
    if ops is not None:
        ops['comparisons'] = checks
    return out


def release_fifo(alarms):
    """Naive policy used only as a comparison in the campaign: first come, first served."""
    arr = _arrivals(alarms)
    out = []
    t = arr[0].tick if arr else 0
    for a in arr:
        if a.tick > t:
            t = a.tick
        out.append((a.alarm_id, t))
        t += 1
    return out
