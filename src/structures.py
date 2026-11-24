"""Hand-written building blocks shared by the modules: merge sort, binary min-heap,
union-find. Written from first principles (no heapq, no sorted() inside the algorithms
that are evaluated). Every structure keeps its own operation counters."""


def merge_sort(items, less, ops=None):
    """Stable top-down merge sort. less(a, b) is True when a must come strictly before b.
    Counts key comparisons and element moves in ops['comparisons'], ops['moves']."""
    comps = 0
    moves = 0
    n = len(items)
    a = list(items)
    if n < 2:
        return a
    b = [None] * n
    width = 1
    # bottom-up (iterative) to avoid recursion limits on 100k elements
    while width < n:
        for lo in range(0, n, 2 * width):
            mid = min(lo + width, n)
            hi = min(lo + 2 * width, n)
            i, j, k = lo, mid, lo
            while i < mid and j < hi:
                comps += 1
                if less(a[j], a[i]):          # take right only if strictly smaller (stable)
                    b[k] = a[j]; j += 1
                else:
                    b[k] = a[i]; i += 1
                k += 1
                moves += 1
            while i < mid:
                b[k] = a[i]; i += 1; k += 1; moves += 1
            while j < hi:
                b[k] = a[j]; j += 1; k += 1; moves += 1
        a, b = b, a
        width *= 2
    if ops is not None:
        ops['comparisons'] = ops.get('comparisons', 0) + comps
        ops['moves'] = ops.get('moves', 0) + moves
    return a


class MinHeap:
    """Binary min-heap on items that compare with '<' (tuples). Counts comparisons and moves."""

    def __init__(self):
        self.a = []
        self.comparisons = 0
        self.moves = 0

    def __len__(self):
        return len(self.a)

    def push(self, item):
        a = self.a
        a.append(item)
        i = len(a) - 1
        while i > 0:
            p = (i - 1) >> 1
            self.comparisons += 1
            if item < a[p]:
                a[i] = a[p]
                self.moves += 1
                i = p
            else:
                break
        a[i] = item
        self.moves += 1

    def pop(self):
        a = self.a
        top = a[0]
        last = a.pop()
        n = len(a)
        if n:
            i = 0
            while True:
                l = 2 * i + 1
                if l >= n:
                    break
                r = l + 1
                c = l
                if r < n:
                    self.comparisons += 1
                    if a[r] < a[l]:
                        c = r
                self.comparisons += 1
                if a[c] < last:
                    a[i] = a[c]
                    self.moves += 1
                    i = c
                else:
                    break
            a[i] = last
            self.moves += 1
        return top

    def peek(self):
        return self.a[0]


class UnionFind:
    """Disjoint sets with union by rank and path compression (iterative)."""

    def __init__(self, n):
        self.parent = list(range(n))
        self.rank = [0] * n
        self.finds = 0
        self.unions = 0

    def find(self, x):
        self.finds += 1
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != root:
            self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        self.unions += 1
        return True
