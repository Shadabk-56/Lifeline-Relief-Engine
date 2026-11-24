"""Module F - Network planning: minimum-cost cable layout over the locations reachable from the HQ
(minimum spanning tree). Primary: Kruskal with union-find, O(E log E).
Baseline: Prim with an array scan, O(V^2)."""
from .structures import merge_sort, UnionFind

INF = float('inf')


def kruskal(net, nodes, ops=None):
    """nodes: the reachable locations. Returns {'roads': [road_no...], 'cost': total cable}."""
    inside = set(nodes)
    cand = [e for e in net.edges if e[1] in inside and e[2] in inside]
    own = {}
    cand = merge_sort(cand, lambda a, b: (a[4], a[0]) < (b[4], b[0]), own)
    uf = UnionFind(net.V)
    chosen = []
    cost = 0
    examined = 0
    for road_no, u, v, _m, cable in cand:
        examined += 1
        if uf.union(u, v):
            chosen.append(road_no)
            cost += cable
            if len(chosen) == len(inside) - 1:
                break
    if ops is not None:
        ops.update(edges_examined=examined, find_steps=uf.finds, unions=uf.unions,
                   comparisons=own.get('comparisons', 0))
    return {'roads': sorted(chosen), 'cost': cost}


def prim_array(net, nodes, ops=None):
    inside = set(nodes)
    if not inside:
        return {'roads': [], 'cost': 0}
    start = min(inside)
    best = {v: INF for v in inside}
    via = {v: None for v in inside}
    done = set()
    best[start] = 0
    cost = 0
    chosen = []
    scans = examined = 0
    # cable cost per neighbour: scan the adjacency lists and look the cable up in the edge table
    cable_of = {}
    for road_no, u, v, _m, cable in net.edges:
        cable_of[(u, v)] = (cable, road_no)
        cable_of[(v, u)] = (cable, road_no)
    for _ in range(len(inside)):
        u = None
        bu = INF
        for x in inside:
            scans += 1
            if x not in done and best[x] < bu:
                bu = best[x]
                u = x
        if u is None:
            break
        done.add(u)
        if via[u] is not None:
            cost += bu
            chosen.append(via[u])
        for v, _rn, _m in net.adj[u]:
            examined += 1
            if v in inside and v not in done:
                c, rn = cable_of[(u, v)]
                if c < best[v]:
                    best[v] = c
                    via[v] = rn
    if ops is not None:
        ops.update(edges_examined=examined, comparisons=scans)
    return {'roads': sorted(chosen), 'cost': cost}
