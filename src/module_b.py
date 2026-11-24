"""Module B - Route planning.
Cost of the directed step u->v is minutes(u,v) + penalty(v).
Primary: Dijkstra with a binary heap, O((V+E) log V); BFS for reachability and fewest roads.
Baselines: Bellman-Ford, O(VE); array-scan Dijkstra, O(V^2)."""
from .structures import MinHeap

INF = float('inf')


class Network:
    """Network of one day: adjacency lists (neighbours in ascending id), costs, blocked roads."""

    def __init__(self, V, roads, penalty, blocked=None, minutes_fn=None, penalty_fn=None):
        self.V = V
        blocked = blocked or ()
        self.penalty = [penalty_fn(p) if penalty_fn else p for p in penalty]
        self.blocked = set(blocked)
        adj = [[] for _ in range(V)]
        self.edges = []                    # open roads: (road_no, u, v, minutes, cable)
        for r in roads:
            if r.road_no in self.blocked:
                continue
            m = minutes_fn(r.minutes) if minutes_fn else r.minutes
            adj[r.u].append((r.v, r.road_no, m))
            adj[r.v].append((r.u, r.road_no, m))
            self.edges.append((r.road_no, r.u, r.v, m, r.cable))
        for lst in adj:
            lst.sort()                     # ascending neighbour id (BFS rule)
        self.adj = adj

    def step_cost(self, minutes, v):
        return minutes + self.penalty[v]


def dijkstra_heap(net, src, ops=None):
    V = net.V
    dist = [INF] * V
    parent = [-1] * V
    dist[src] = 0
    h = MinHeap()
    h.push((0, src))
    pops = pushes = visited = relax = edges_seen = 0
    pushes += 1
    pen = net.penalty
    done = [False] * V
    while len(h):
        d, u = h.pop()
        pops += 1
        if done[u]:
            continue
        done[u] = True
        visited += 1
        for v, _, m in net.adj[u]:
            edges_seen += 1
            nd = d + m + pen[v]
            relax += 1
            if nd < dist[v]:
                dist[v] = nd
                parent[v] = u
                h.push((nd, v))
                pushes += 1
    if ops is not None:
        ops.update(nodes_visited=visited, edges_examined=edges_seen, relaxations=relax,
                   queue_ops=pops + pushes, comparisons=h.comparisons)
    return dist, parent


def dijkstra_array(net, src, ops=None):
    """Baseline 2: scan for the nearest unfinished node, O(V^2)."""
    V = net.V
    dist = [INF] * V
    parent = [-1] * V
    done = [False] * V
    dist[src] = 0
    pen = net.penalty
    scans = relax = visited = edges_seen = 0
    for _ in range(V):
        u = -1
        best = INF
        for x in range(V):
            scans += 1
            if not done[x] and dist[x] < best:
                best = dist[x]
                u = x
        if u == -1:
            break
        done[u] = True
        visited += 1
        for v, _, m in net.adj[u]:
            edges_seen += 1
            relax += 1
            nd = best + m + pen[v]
            if nd < dist[v]:
                dist[v] = nd
                parent[v] = u
    if ops is not None:
        ops.update(nodes_visited=visited, edges_examined=edges_seen, relaxations=relax, comparisons=scans)
    return dist, parent


def bellman_ford(net, src, ops=None, shuffle_seed=31):
    """Baseline: relax every directed step until nothing changes (at most V-1 rounds).
    The arcs are visited in a fixed pseudo-random order (seed 31; pass shuffle_seed=None to keep
    storage order): in storage order the generator lists tree roads parent-first, so one pass
    already settles everything and Bellman-Ford looks linear by luck of the file order."""
    V = net.V
    dist = [INF] * V
    parent = [-1] * V
    dist[src] = 0
    arcs = []
    for _, u, v, m, _c in net.edges:
        arcs.append((u, v, m + net.penalty[v]))
        arcs.append((v, u, m + net.penalty[u]))
    if shuffle_seed is not None:
        import random
        random.Random(shuffle_seed).shuffle(arcs)
    relax = 0
    rounds = 0
    for _ in range(V - 1):
        changed = False
        rounds += 1
        for u, v, c in arcs:
            relax += 1
            if dist[u] != INF and dist[u] + c < dist[v]:
                dist[v] = dist[u] + c
                parent[v] = u
                changed = True
        if not changed:
            break
    if ops is not None:
        ops.update(relaxations=relax, edges_examined=relax, rounds=rounds)
    return dist, parent


def route_to(parent, src, dst):
    """List of nodes src..dst, or None when dst is unreachable."""
    if dst == src:
        return [src]
    if parent[dst] == -1:
        return None
    path = [dst]
    while path[-1] != src:
        path.append(parent[path[-1]])
    path.reverse()
    return path


def route_cost(net, path):
    """Recompute the cost of a node path from the network (used by invariant checks)."""
    total = 0
    for a, b in zip(path, path[1:]):
        best = None
        for v, _, m in net.adj[a]:
            if v == b:
                best = m
                break
        if best is None:
            raise ValueError('route uses a missing or closed road %d-%d' % (a, b))
        total += best + net.penalty[b]
    return total


def bfs_fewest(net, src, ops=None):
    """Level-by-level exploration from src, neighbours in ascending id.
    Returns (level, parent); level[v] = -1 when unreachable."""
    V = net.V
    level = [-1] * V
    parent = [-1] * V
    level[src] = 0
    queue = [src]
    head = 0
    edges_seen = 0
    while head < len(queue):
        u = queue[head]
        head += 1
        for v, _, _m in net.adj[u]:
            edges_seen += 1
            if level[v] == -1:
                level[v] = level[u] + 1
                parent[v] = u
                queue.append(v)
    if ops is not None:
        ops.update(nodes_visited=len(queue), edges_examined=edges_seen, queue_ops=2 * len(queue))
    return level, parent


def reachable_set(level):
    return [v for v, l in enumerate(level) if l != -1]
