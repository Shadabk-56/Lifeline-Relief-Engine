"""Bonus: web interface for the LIFELINE engine (standard library only).
  python -m src.ui --data "D:\\5th Semester\\ALGO\\Sample" --results results
then open http://127.0.0.1:8000 . Load a case, play the seven-day campaign, run each module on its own,
and see the experiment plots. Every request is checked; invalid input returns a readable message."""
import argparse
import csv
import json
import os
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from . import campaign, module_a, module_b, module_c, module_d, module_f, validation
from .data_loader import Dataset, Alarm

HERE = os.path.dirname(os.path.abspath(__file__))
STORY = {1: 'Delta Flood', 2: 'Mountain Earthquake', 3: 'Coastal Cyclone', 4: 'Urban Flash Flood',
         5: 'Landslide Corridor', 6: 'Outbreak Camp'}
STATE = {'ds': None, 'results': 'results', 'lock': threading.Lock()}


class BadRequest(Exception):
    pass


def get_case(cid):
    ds = STATE['ds']
    if not cid or cid not in ds.cases_df.index:
        raise BadRequest('Unknown case "%s". Choose a case from the list.' % cid)
    with STATE['lock']:
        return ds.case(cid)


def to_int(q, name, default=None, lo=None, hi=None):
    v = q.get(name, [None])[0]
    if v in (None, ''):
        if default is None:
            raise BadRequest('Missing value: %s.' % name)
        return default
    try:
        n = int(v)
    except ValueError:
        raise BadRequest('%s must be a whole number (got "%s").' % (name, v))
    if lo is not None and n < lo or hi is not None and n > hi:
        raise BadRequest('%s must be between %s and %s (got %d).' % (name, lo, hi, n))
    return n


def day_net(case, day):
    w = campaign.day_world(case, day)
    return w, module_b.Network(case.V, case.roads, case.penalty, w['blocked'], w['minutes_fn'], w['penalty_fn'])


# ---------------------------------------------------------------- API handlers
def api_cases(q):
    df = STATE['ds'].cases_df
    return [{'id': i, 'tier': r['tier'], 'story': int(r['scenario']), 'story_name': STORY[int(r['scenario'])],
             'case_no': int(r['case_no'])} for i, r in df.iterrows()]


def api_case(q):
    c = get_case(q.get('id', [None])[0])
    return {'id': c.case_id, 'tier': c.tier, 'story': c.scenario, 'story_name': STORY[c.scenario], 'V': c.V, 'E': c.E,
            'crates': len(c.crates), 'capacity': c.capacity, 'windows': len(c.windows), 'alarms': len(c.alarms),
            'waves': len(c.waves), 'targets': list(c.targets), 'types': c.types}


def api_graph(q):
    c = get_case(q.get('id', [None])[0])
    return {'V': c.V, 'edges': [[r.u, r.v, r.road_no, r.minutes] for r in c.roads], 'types': c.types,
            'penalty': c.penalty, 'waves': c.waves, 'targets': list(c.targets)}


CAMPAIGN_CACHE = {}


def api_campaign(q):
    c = get_case(q.get('id', [None])[0])
    if c.case_id in CAMPAIGN_CACHE:
        return CAMPAIGN_CACHE[c.case_id]
    out = []
    for day in range(1, 8):
        rec = campaign.play_day(c, day)
        w, net = day_net(c, day)
        level, _ = module_b.bfs_fewest(net, 0)
        dist, parent = module_b.dijkstra_heap(net, 0)
        path = module_b.route_to(parent, 0, w['dest']) if level[w['dest']] != -1 else None
        rec['map'] = {'blocked': sorted(w['blocked']), 'reachable': module_b.reachable_set(level), 'path': path, 'dest': w['dest']}
        out.append(rec)
    CAMPAIGN_CACHE[c.case_id] = {'case': api_case(q), 'days': out}
    return CAMPAIGN_CACHE[c.case_id]


def api_module_a(q):
    c = get_case(q.get('id', [None])[0])
    cap = to_int(q, 'capacity', c.capacity, 1, 10 ** 7)
    day = to_int(q, 'day', 1, 1, 7)
    w = campaign.day_world(c, day)
    vals = [x.value * w['mult'][x.cat] for x in c.crates]
    t = time.perf_counter(); d = module_a.dp_knapsack(c.crates, cap, vals); td = time.perf_counter() - t
    t = time.perf_counter(); g = module_a.greedy_knapsack(c.crates, cap, vals); tg = time.perf_counter() - t
    validation.check_load(c.crates, d['ids'], cap)
    return {'capacity': cap, 'dp': dict(d, seconds=td), 'greedy': dict(g, seconds=tg),
            'greedy_pct': round(100.0 * g['value'] / d['value'], 1) if d['value'] else 100.0, 'crates': len(c.crates),
            'note': 'Values of day %d (%s).' % (day, campaign.EVENTS[day])}


def api_module_b(q):
    c = get_case(q.get('id', [None])[0])
    day = to_int(q, 'day', 1, 1, 7)
    dest = to_int(q, 'dest', c.targets[campaign.DEST_TARGET[day]], 0, c.V - 1)
    w, net = day_net(c, day)
    dist, parent = module_b.dijkstra_heap(net, 0)
    level, bp = module_b.bfs_fewest(net, 0)
    if level[dest] == -1:
        return {'reachable': False, 'dest': dest, 'day': day, 'blocked': len(w['blocked']), 'reachable_count': len(module_b.reachable_set(level))}
    path = module_b.route_to(parent, 0, dest)
    fpath = module_b.route_to(bp, 0, dest)
    validation.check_route(net, path, 0, dest, dist[dest])
    return {'reachable': True, 'dest': dest, 'day': day, 'cost': dist[dest], 'path': path, 'fewest_path': fpath,
            'fewest_cost': module_b.route_cost(net, fpath), 'blocked': len(w['blocked']),
            'reachable_count': len(module_b.reachable_set(level))}


def api_module_c(q):
    c = get_case(q.get('id', [None])[0])
    day = to_int(q, 'day', 1, 1, 7)
    avail = [x for x in c.windows if (x.window_id + day) % 5 != 0]
    r = module_c.weighted_dp(avail)
    cnt = module_c.greedy_count(avail)
    validation.check_windows(avail, r['ids'])
    keep = set(r['ids'])
    cs = set(cnt)
    shown = avail[:150]
    return {'available': len(avail), 'best_value': r['value'], 'staffed_value': len(r['ids']), 'best_count': len(cnt),
            'windows': [{'id': x.window_id, 'start': x.start, 'finish': x.finish, 'value': x.value,
                         'in_value_plan': x.window_id in keep, 'in_count_plan': x.window_id in cs} for x in shown],
            'truncated': len(avail) > len(shown)}


def api_module_d(q):
    c = get_case(q.get('id', [None])[0])
    day = to_int(q, 'day', 1, 1, 7)
    n = to_int(q, 'first', 25, 1, 200)
    alarms = list(c.alarms)
    p = campaign.day_world(c, day)['extra_alarm_priority']
    if p:
        alarms.append(Alarm(max(a.alarm_id for a in alarms) + 1, 0, p))
    order = module_d.release_heap(alarms)
    validation.check_release(alarms, order)
    by = {a.alarm_id: a for a in alarms}
    fifo = module_d.release_fifo(alarms)

    def wait(o):
        ws = [t - by[i].tick for i, t in o if by[i].priority >= 8]
        return round(sum(ws) / len(ws), 1) if ws else 0.0
    return {'alarms': len(alarms), 'first': [{'alarm_id': i, 'priority': by[i].priority, 'arrived': by[i].tick, 'released': t} for i, t in order[:n]],
            'mean_wait_heap': wait(order), 'mean_wait_fifo': wait(fifo)}


def api_module_f(q):
    c = get_case(q.get('id', [None])[0])
    day = to_int(q, 'day', 1, 1, 7)
    w, net = day_net(c, day)
    level, _ = module_b.bfs_fewest(net, 0)
    reach = module_b.reachable_set(level)
    k = module_f.kruskal(net, reach)
    p = module_f.prim_array(net, reach)
    validation.check_cable(net, reach, k['roads'], k['cost'])
    return {'locations': len(reach), 'roads': len(k['roads']), 'cost': k['cost'], 'prim_cost': p['cost'], 'road_nos': k['roads'][:400]}


def api_experiments(q):
    d = STATE['results']
    path = os.path.join(d, 'results.csv')
    if not os.path.exists(path):
        raise BadRequest('results.csv not found in "%s". Run the experiments first.' % d)
    rows = list(csv.DictReader(open(path)))
    fits = []
    fp = os.path.join(d, 'fits.csv')
    if os.path.exists(fp):
        fits = list(csv.DictReader(open(fp)))
    return {'rows': [{k: r[k] for k in ('module', 'algorithm', 'size', 'time_s', 'time_iqr_s', 'ops', 'mem_bytes', 'status')} for r in rows], 'fits': fits}


ROUTES = {'/api/cases': api_cases, '/api/case': api_case, '/api/graph': api_graph, '/api/campaign': api_campaign,
          '/api/module/a': api_module_a, '/api/module/b': api_module_b, '/api/module/c': api_module_c,
          '/api/module/d': api_module_d, '/api/module/f': api_module_f, '/api/experiments': api_experiments}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype):
        data = body if isinstance(body, bytes) else body.encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ('/', '/index.html'):
            with open(os.path.join(HERE, 'ui', 'index.html'), 'rb') as fh:
                return self.send(200, fh.read(), 'text/html; charset=utf-8')
        fn = ROUTES.get(u.path)
        if fn is None:
            return self.send(404, json.dumps({'error': 'Not found.'}), 'application/json')
        try:
            self.send(200, json.dumps(fn(parse_qs(u.query))), 'application/json')
        except BadRequest as e:
            self.send(400, json.dumps({'error': str(e)}), 'application/json')
        except validation.InvariantError as e:
            self.send(500, json.dumps({'error': 'Invariant violated: %s' % e}), 'application/json')
        except Exception as e:   # never leave the page hanging
            self.send(500, json.dumps({'error': 'Unexpected error: %r' % (e,)}), 'application/json')


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default='cases.xlsx')
    ap.add_argument('--results', default='results')
    ap.add_argument('--port', type=int, default=8000)
    ap.add_argument('--no-browser', action='store_true')
    a = ap.parse_args(argv)
    print('loading data ...')
    STATE['ds'] = Dataset(a.data)
    STATE['results'] = a.results
    srv = ThreadingHTTPServer(('127.0.0.1', a.port), Handler)
    url = 'http://127.0.0.1:%d' % a.port
    print('LIFELINE interface running at %s  (Ctrl+C to stop)' % url)
    if not a.no_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print('stopped')


if __name__ == '__main__':
    main()
