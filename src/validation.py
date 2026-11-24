"""Validation layer: independent invariant checks run on every module output.
They recompute from the raw inputs and never trust the algorithm's own claims."""


class InvariantError(AssertionError):
    pass


def check_load(crates, ids, capacity):
    by_id = {c.crate_id: c for c in crates}
    if len(set(ids)) != len(ids):
        raise InvariantError('a crate is loaded twice')
    for i in ids:
        if i not in by_id:
            raise InvariantError('unknown crate %r' % (i,))
    w = sum(by_id[i].weight for i in ids)
    if w > capacity:
        raise InvariantError('load weight %d exceeds capacity %d' % (w, capacity))
    return w


def check_windows(windows, ids):
    by_id = {w.window_id: w for w in windows}
    if len(set(ids)) != len(ids):
        raise InvariantError('a window is staffed twice')
    chosen = sorted((by_id[i] for i in ids), key=lambda w: (w.start, w.finish))
    for a, b in zip(chosen, chosen[1:]):
        if a.finish > b.start:                         # touching (finish == start) is allowed
            raise InvariantError('windows %d and %d overlap' % (a.window_id, b.window_id))
    return sum(w.value for w in chosen)


def check_route(net, path, src, dst, claimed_cost):
    if not path or path[0] != src or path[-1] != dst:
        raise InvariantError('route does not run from source to destination')
    total = 0
    for a, b in zip(path, path[1:]):
        steps = [m for v, _rn, m in net.adj[a] if v == b]
        if not steps:
            raise InvariantError('route uses a missing or closed road %d-%d' % (a, b))
        total += steps[0] + net.penalty[b]
    if total != claimed_cost:
        raise InvariantError('route cost %d differs from claimed %d' % (total, claimed_cost))
    return total


def check_release(alarms, order):
    """order: list of (alarm_id, release_tick)."""
    by_id = {a.alarm_id: a for a in alarms}
    if sorted(i for i, _ in order) != sorted(by_id):
        raise InvariantError('every alarm must be released exactly once')
    ticks = [t for _, t in order]
    if any(t2 <= t1 for t1, t2 in zip(ticks, ticks[1:])):
        raise InvariantError('more than one alarm released in a tick')

    def key(a):
        return (-a.priority, a.tick, a.alarm_id)

    waiting = sorted(alarms, key=lambda a: (a.tick, a.alarm_id))
    released = set()
    for aid, t in order:
        a = by_id[aid]
        if a.tick > t:
            raise InvariantError('alarm %d released before it arrived' % aid)
        for b in waiting:
            if b.tick > t:
                break
            if b.alarm_id not in released and key(b) < key(a):
                raise InvariantError('alarm %d released while more urgent %d waits' % (aid, b.alarm_id))
        released.add(aid)
    return True


def check_cable(net, nodes, road_nos, cost):
    nodes = set(nodes)
    edge = {e[0]: e for e in net.edges}
    parent = {v: v for v in nodes}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    total = 0
    for rn in road_nos:
        if rn not in edge:
            raise InvariantError('cable on a missing or closed road %d' % rn)
        _, u, v, _m, c = edge[rn]
        if u not in nodes or v not in nodes:
            raise InvariantError('cable leaves the reachable set')
        ru, rv = find(u), find(v)
        if ru == rv:
            raise InvariantError('cable layout contains a cycle')
        parent[ru] = rv
        total += c
    if len({find(v) for v in nodes}) > 1:
        raise InvariantError('cable layout does not connect every reachable location')
    if total != cost:
        raise InvariantError('cable cost %d differs from claimed %d' % (total, cost))
    return total
