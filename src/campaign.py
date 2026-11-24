"""Seven-day campaign coordinator. Modules A (load), B (route), C (windows), D (alarms) and
F (cable) work together; the calendar of Section 7.4 changes the world every day.
Every decision is checked by the validation layer and compared with the baseline."""
import time

from . import module_a, module_b, module_c, module_d, module_f, validation
from .data_loader import Alarm

EVENTS = {1: 'Normal', 2: 'Storm', 3: 'Food shortage', 4: 'Dangerous area',
          5: 'Medical emergency', 6: 'Flood', 7: 'Evacuation'}
DEST_TARGET = {1: 0, 2: 1, 3: 2, 4: 0, 5: 1, 6: 2, 7: 0}
WAVE_OF_DAY = {2: 0, 3: 1, 4: 2, 5: 3}


def day_world(case, day):
    """All changes of the day as plain data."""
    nw = len(case.waves)
    if day == 1:
        blocked = set()
    elif day in WAVE_OF_DAY:
        blocked = set(case.waves[WAVE_OF_DAY[day] % nw]) if nw else set()
    else:                                              # days 6 and 7: union of all waves
        blocked = set(r for w in case.waves for r in w)
    mult = {0: 1, 1: 1, 2: 1, 3: 1, 4: 1}
    if day == 2:
        mult[3] = 2
    if day == 3:
        mult[0] = 2
    if day == 5:
        mult[2] = 3
    return {
        'blocked': blocked,
        'minutes_fn': (lambda m: (3 * m + 1) // 2) if day == 2 else None,      # ceil(1.5 m)
        'penalty_fn': (lambda p: 2 * p if p >= 2 else p) if day == 4 else None,
        'mult': mult,
        'dest': case.targets[DEST_TARGET[day]],
        'extra_alarm_priority': {2: 9, 5: 10}.get(day),
        'loading': day <= 6,
    }


def _timed(fn, *args, **kw):
    t = time.perf_counter()
    r = fn(*args, **kw)
    return r, time.perf_counter() - t


def play_day(case, day):
    w = day_world(case, day)
    rec = {'day': day, 'event': EVENTS[day], 'dest': w['dest'], 'blocked_roads': len(w['blocked']),
           'checks': []}
    net = module_b.Network(case.V, case.roads, case.penalty, w['blocked'], w['minutes_fn'], w['penalty_fn'])

    # ---- B: reachability, cheapest route, fewest-roads route
    ob, obf = {}, {}
    (dist, parent), tb = _timed(module_b.dijkstra_heap, net, 0, ob)
    (dist_bf, _p), tbf = _timed(module_b.bellman_ford, net, 0, obf)
    level, bparent = module_b.bfs_fewest(net, 0)
    reach = module_b.reachable_set(level)
    rec['reachable'] = len(reach)
    if dist != dist_bf:
        raise validation.InvariantError('Dijkstra and Bellman-Ford disagree on day %d' % day)
    rec['checks'].append('Dijkstra == Bellman-Ford on all %d locations' % case.V)
    reachable = level[w['dest']] != -1
    rec['trip_made'] = reachable
    if reachable:
        path = module_b.route_to(parent, 0, w['dest'])
        validation.check_route(net, path, 0, w['dest'], dist[w['dest']])
        fpath = module_b.route_to(bparent, 0, w['dest'])
        fcost = validation.check_route(net, fpath, 0, w['dest'], module_b.route_cost(net, fpath))
        rec['route'] = {'cost': dist[w['dest']], 'roads': len(path) - 1,
                        'fewest_roads': len(fpath) - 1, 'fewest_roads_cost': fcost,
                        'bf_relaxations': obf.get('relaxations'), 'heap_relaxations': ob.get('relaxations'),
                        'path': path if len(path) <= 12 else path[:5] + ['...'] + path[-4:]}
        rec['checks'].append('route uses only open roads and its cost is recomputed')
    else:
        rec['route'] = None
        rec['note'] = 'destination unreachable: trip skipped, no load'

    # ---- A: load the truck with today's values (days 1-6, only if the trip is made)
    if w['loading'] and reachable:
        vals = [c.value * w['mult'][c.cat] for c in case.crates]
        oa, og = {}, {}
        res, ta = _timed(module_a.dp_knapsack, case.crates, case.capacity, vals, oa)
        gres, tg = _timed(module_a.greedy_knapsack, case.crates, case.capacity, vals, og)
        used = validation.check_load(case.crates, res['ids'], case.capacity)
        validation.check_load(case.crates, gres['ids'], case.capacity)
        if gres['value'] > res['value']:
            raise validation.InvariantError('greedy beat the exact DP: DP is wrong')
        rec['load'] = {'crates': len(res['ids']), 'weight': used, 'capacity': case.capacity,
                       'value_dp': res['value'], 'value_greedy': gres['value'],
                       'greedy_pct_of_opt': round(100.0 * gres['value'] / res['value'], 1) if res['value'] else 100.0,
                       'dp_cells': oa.get('cells'), 'dp_s': round(ta, 4), 'greedy_s': round(tg, 4)}
        rec['checks'].append('load weight %d <= capacity %d' % (used, case.capacity))
    else:
        rec['load'] = None

    # ---- C: windows (window_id + day divisible by 5 are unavailable)
    avail = [x for x in case.windows if (x.window_id + day) % 5 != 0]
    oc, oq = {}, {}
    wres, tc = _timed(module_c.weighted_dp, avail, oc)
    qres, tq = _timed(module_c.weighted_dp_quadratic, avail, oq)
    cnt = module_c.greedy_count(avail)
    gv = sum({x.window_id: x.value for x in avail}[i] for i in module_c.greedy_count(avail))
    if wres['value'] != qres['value']:
        raise validation.InvariantError('window DPs disagree')
    validation.check_windows(avail, wres['ids'])
    validation.check_windows(avail, cnt)
    rec['windows'] = {'available': len(avail), 'best_count': len(cnt), 'best_value': wres['value'],
                      'staffed_for_value': len(wres['ids']), 'earliest_finish_value': gv,
                      'dp_pred_steps': oc.get('pred_steps'), 'quad_pred_steps': oq.get('pred_steps')}
    rec['checks'].append('staffed windows are pairwise compatible (touching allowed)')

    # ---- D: alarms
    alarms = list(case.alarms)
    if w['extra_alarm_priority']:
        alarms.append(Alarm(max(a.alarm_id for a in alarms) + 1, 0, w['extra_alarm_priority']))
    od, ol = {}, {}
    order, td = _timed(module_d.release_heap, alarms, od)
    lorder, tl = _timed(module_d.release_list_scan, alarms, ol)
    if order != lorder:
        raise validation.InvariantError('heap and list-scan release orders differ')
    validation.check_release(alarms, order)
    fifo = module_d.release_fifo(alarms)
    by_id = {a.alarm_id: a for a in alarms}

    def avg_wait(o, minp=8):
        ws = [t - by_id[i].tick for i, t in o if by_id[i].priority >= minp]
        return round(sum(ws) / len(ws), 1) if ws else 0.0

    rec['alarms'] = {'count': len(alarms), 'first_released': [i for i, _ in order[:5]],
                     'last_tick': order[-1][1] if order else None,
                     'avg_wait_p8plus_heap': avg_wait(order), 'avg_wait_p8plus_fifo': avg_wait(fifo),
                     'heap_comparisons': od.get('comparisons'), 'scan_comparisons': ol.get('comparisons')}
    rec['checks'].append('one alarm per tick, always the most urgent present')

    # ---- F: cable layout over the reachable locations
    ok_, op_ = {}, {}
    kres, tk = _timed(module_f.kruskal, net, reach, ok_)
    pres, tp = _timed(module_f.prim_array, net, reach, op_)
    if kres['cost'] != pres['cost']:
        raise validation.InvariantError('Kruskal and Prim disagree on total cable cost')
    validation.check_cable(net, reach, kres['roads'], kres['cost'])
    rec['cable'] = {'locations': len(reach), 'roads': len(kres['roads']), 'cost': kres['cost']}
    rec['checks'].append('cable layout is a spanning tree of the reachable set; Kruskal == Prim')
    return rec


def play_campaign(case):
    return [play_day(case, d) for d in range(1, 8)]


def format_campaign(case, days):
    L = []
    L.append('=' * 78)
    L.append('CASE %s  tier %s  story %d  V=%d E=%d crates=%d capacity=%d windows=%d alarms=%d waves=%d' % (
        case.case_id, case.tier, case.scenario, case.V, case.E, len(case.crates), case.capacity,
        len(case.windows), len(case.alarms), len(case.waves)))
    L.append('=' * 78)
    for r in days:
        L.append('')
        L.append('DAY %d - %s | destination %d | closed roads %d | reachable %d/%d' % (
            r['day'], r['event'], r['dest'], r['blocked_roads'], r['reachable'], case.V))
        if r['route']:
            q = r['route']
            L.append('  B route: cost %d over %d roads (fewest-roads route: %d roads, cost %d)%s' % (
                q['cost'], q['roads'], q['fewest_roads'], q['fewest_roads_cost'],
                '  <-- fewest roads is NOT cheapest' if q['fewest_roads_cost'] > q['cost'] else ''))
        else:
            L.append('  B route: NONE - destination unreachable, trip skipped')
        if r['load']:
            a = r['load']
            L.append('  A load : %d crates, weight %d/%d, value DP %d vs greedy %d (greedy = %.1f%% of optimum)' % (
                a['crates'], a['weight'], a['capacity'], a['value_dp'], a['value_greedy'], a['greedy_pct_of_opt']))
        else:
            L.append('  A load : no loading today' if r['day'] == 7 else '  A load : skipped (no trip)')
        c = r['windows']
        L.append('  C windows: %d available; most windows %d; best value %d (earliest-finish greedy gets value %d)' % (
            c['available'], c['best_count'], c['best_value'], c['earliest_finish_value']))
        d = r['alarms']
        L.append('  D alarms: %d alarms, first released %s, last tick %s; mean wait of priority>=8: heap %.1f vs FIFO %.1f' % (
            d['count'], d['first_released'], d['last_tick'], d['avg_wait_p8plus_heap'], d['avg_wait_p8plus_fifo']))
        f = r['cable']
        L.append('  F cable : %d locations linked by %d roads, total cable cost %d' % (f['locations'], f['roads'], f['cost']))
        L.append('  checks  : ' + '; '.join(r['checks']))
        if r.get('note'):
            L.append('  note    : ' + r['note'])
    return '\n'.join(L)
