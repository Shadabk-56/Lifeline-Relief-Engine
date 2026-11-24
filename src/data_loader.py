"""Data loader: reads cases.xlsx or a folder of master-dataset CSVs (one CSV per sheet,
same columns as cases.xlsx) and builds plain-Python Case objects. Also builds the pooled
instances and synthetic networks of Section 4.3 of the project statement.
pandas is used only for file handling (documented in the README)."""
import os
import random
from collections import namedtuple, defaultdict

import pandas as pd

Crate = namedtuple('Crate', 'crate_id cat weight value expiry serial')
Road = namedtuple('Road', 'road_no u v minutes cable')
Window = namedtuple('Window', 'window_id start finish value')
Alarm = namedtuple('Alarm', 'alarm_id tick priority')

def default_source():
    """data/sample (our sample of the master dataset) if it exists, else our own cases.xlsx."""
    return 'data/sample' if os.path.isdir('data/sample') else 'cases.xlsx'


NEEDED = ['cases', 'crates', 'locations', 'roads', 'waves', 'windows', 'incidents']
PENALTIES = (0, 1, 2, 4, 6)


class Case:
    def __init__(self, case_id, tier, scenario, capacity, targets, crates, types,
                 penalty, roads, waves, windows, alarms):
        self.case_id = case_id
        self.tier = tier
        self.scenario = scenario
        self.capacity = capacity
        self.targets = targets          # (target_0, target_1, target_2)
        self.crates = crates            # list[Crate] in crate_id order
        self.types = types              # list of 'D','S','H','J' by loc_id
        self.penalty = penalty          # list by loc_id
        self.roads = roads              # list[Road] in road_no order
        self.waves = waves              # list of lists of road_no, index = wave_no
        self.windows = windows
        self.alarms = alarms

    @property
    def V(self):
        return len(self.penalty)

    @property
    def E(self):
        return len(self.roads)


class Dataset:
    def __init__(self, source):
        self.source = source
        self.frames = {}
        for name in NEEDED:
            self.frames[name] = self._read(name)
        self._group = {}
        for name in NEEDED[1:]:
            df = self.frames[name]
            self._group[name] = {cid: g for cid, g in df.groupby('case_id', sort=False)}
        self.cases_df = self.frames['cases'].set_index('case_id', drop=False)
        self._cache = {}

    def _read(self, name):
        if os.path.isdir(self.source):
            return pd.read_csv(os.path.join(self.source, name + '.csv'), dtype={'case_id': str, 'group_no': str, 'orig_case_id': str}, low_memory=False)
        cache = os.path.join(os.path.dirname(os.path.abspath(self.source)), '.cache_' + name + '.pkl')
        stamp = os.path.getmtime(self.source)
        if os.path.exists(cache) and os.path.getmtime(cache) >= stamp:
            return pd.read_pickle(cache)
        df = pd.read_excel(self.source, sheet_name=name, dtype={'case_id': str})
        try:
            df.to_pickle(cache)
        except OSError:
            pass
        return df

    def case_ids(self):
        return list(self.cases_df.index)

    def case(self, case_id):
        if case_id in self._cache:
            return self._cache[case_id]
        row = self.cases_df.loc[case_id]
        g = self._group
        cr = g['crates'][case_id].sort_values('crate_id')
        crates = [Crate(*map(int, r)) for r in cr[['crate_id', 'cat', 'weight', 'value', 'expiry', 'serial']].itertuples(index=False)]
        lo = g['locations'][case_id].sort_values('loc_id')
        types = list(lo['type'])
        penalty = [int(p) for p in lo['penalty']]
        rd = g['roads'][case_id].sort_values('road_no')
        roads = [Road(*map(int, r)) for r in rd[['road_no', 'u', 'v', 'minutes', 'cable']].itertuples(index=False)]
        nw = 0
        waves = []
        if case_id in g['waves']:
            wv = g['waves'][case_id]
            nw = int(wv['wave_no'].max()) + 1
            waves = [[] for _ in range(nw)]
            for w, r in zip(wv['wave_no'], wv['road_no']):
                waves[int(w)].append(int(r))
        wd = g['windows'][case_id].sort_values('window_id')
        windows = [Window(*map(int, r)) for r in wd[['window_id', 'start', 'finish', 'value']].itertuples(index=False)]
        inc = g['incidents'][case_id].sort_values('alarm_id')
        alarms = [Alarm(*map(int, r)) for r in inc[['alarm_id', 'tick', 'priority']].itertuples(index=False)]
        c = Case(case_id, row['tier'], int(row['scenario']), int(row['capacity']),
                 (int(row['target_0']), int(row['target_1']), int(row['target_2'])),
                 crates, types, penalty, roads, waves, windows, alarms)
        self._cache[case_id] = c
        return c


# ---------------------------------------------------------------- pooling (Section 4.3)
def pool_crates(cases, n):
    """Append crates of consecutive cases, renumber ids from 1, until n crates (or all used)."""
    out = []
    for c in cases:
        for cr in c.crates:
            out.append(Crate(len(out) + 1, cr.cat, cr.weight, cr.value, cr.expiry, cr.serial))
            if len(out) == n:
                return out
    return out


def pool_windows(cases, n):
    """Windows of the i-th case are shifted by 1440*i minutes; ids renumbered from 1."""
    out = []
    for i, c in enumerate(cases):
        for w in c.windows:
            out.append(Window(len(out) + 1, w.start + 1440 * i, w.finish + 1440 * i, w.value))
            if len(out) == n:
                return out
    return out


def pool_alarms(cases, n):
    """Alarm ticks are shifted past the last tick of the previous case; ids from 1."""
    out = []
    shift = 0
    for c in cases:
        last = 0
        for a in c.alarms:
            out.append(Alarm(len(out) + 1, a.tick + shift, a.priority))
            last = max(last, a.tick)
            if len(out) == n:
                return out
        shift += last + 1
    return out


def synthetic_network(V, seed, extra_ratio=1.5):
    """Connected synthetic network (Section 4.3): random spanning tree plus extra roads,
    minutes 1..60, cable 1..100, penalties from {0,1,2,4,6}. HQ penalty 0. Returns Case-like
    object with only the network fields filled."""
    rng = random.Random(seed)
    roads = []
    seen = set()
    order = list(range(1, V))
    rng.shuffle(order)
    in_tree = [0]
    for v in order:
        u = in_tree[rng.randrange(len(in_tree))]
        a, b = (u, v) if u < v else (v, u)
        seen.add((a, b))
        roads.append(Road(len(roads), a, b, rng.randint(1, 60), rng.randint(1, 100)))
        in_tree.append(v)
    extra = int(extra_ratio * V)
    tries = 0
    while extra > 0 and tries < 20 * V:
        tries += 1
        a, b = rng.randrange(V), rng.randrange(V)
        if a == b:
            continue
        if a > b:
            a, b = b, a
        if (a, b) in seen:
            continue
        seen.add((a, b))
        roads.append(Road(len(roads), a, b, rng.randint(1, 60), rng.randint(1, 100)))
        extra -= 1
    penalty = [0] + [rng.choice(PENALTIES) for _ in range(V - 1)]
    types = ['D'] + ['J'] * (V - 1)
    return Case('synthetic-%d' % V, 'X', 0, 0, (V - 1, V - 2, V - 3), [], types, penalty, roads, [], [], [])
