"""Growth fits and plots from results.csv.
  python -m src.analysis --results results/results.csv --out results
Fit: least squares of log2(median time) on log2(size) (log-log, polynomial growth): slope, 95% CI
(t distribution, n-2 dof), R^2, and the relative error of predicting the LARGEST size from a fit
on the smaller sizes. Same fit for the main operation count."""
import argparse
import csv
import os
from collections import defaultdict

import numpy as np
from scipy import stats

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

TITLES = {'A': 'A  Relief inventory (0/1 knapsack)', 'B': 'B  Route planning (shortest paths)',
          'C': 'C  Rescue scheduling (weighted intervals)', 'D': 'D  Emergency queue',
          'F': 'F  Network planning (spanning tree)'}
XLABEL = {'A': 'number of crates n', 'B': 'number of locations V', 'C': 'number of windows n',
          'D': 'number of alarms m', 'F': 'number of locations V'}


def loglog_fit(x, y):
    lx, ly = np.log2(np.array(x, float)), np.log2(np.array(y, float))
    n = len(lx)
    if n < 3:
        return None
    res = stats.linregress(lx, ly)
    tcrit = stats.t.ppf(0.975, n - 2)
    ci = tcrit * res.stderr
    out = {'slope': res.slope, 'ci_low': res.slope - ci, 'ci_high': res.slope + ci,
           'r2': res.rvalue ** 2, 'n_points': n}
    if n >= 4:                                        # predict the largest size from the others
        r2 = stats.linregress(lx[:-1], ly[:-1])
        pred = 2 ** (r2.intercept + r2.slope * lx[-1])
        out['pred_rel_err_largest'] = abs(pred - 2 ** ly[-1]) / 2 ** ly[-1]
    return out


def read(path):
    rows = list(csv.DictReader(open(path)))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--results', default='results/results.csv')
    ap.add_argument('--out', default='results')
    a = ap.parse_args(argv)
    rows = read(a.results)
    os.makedirs(os.path.join(a.out, 'plots'), exist_ok=True)
    series = defaultdict(list)
    for r in rows:
        series[(r['module'], r['algorithm'])].append(r)
    fits = []
    for (m, algo), rs in sorted(series.items()):
        ok = [r for r in rs if r['status'] == 'OK' and r['time_s'] and float(r['time_s']) > 0]
        dnf = [r for r in rs if r['status'] == 'DNF']
        for what, col in (('time_s', 'time_s'), ('ops', 'ops')):
            xs = [int(r['size']) for r in ok if r[col] and float(r[col]) > 0]
            ys = [float(r[col]) for r in ok if r[col] and float(r[col]) > 0]
            f = loglog_fit(xs, ys) if len(xs) >= 3 else None
            if f:
                fits.append({'module': m, 'algorithm': algo, 'quantity': what, 'largest_size_finished': max(xs),
                             'dnf_sizes': ';'.join(r['size'] for r in dnf), **f})
    with open(os.path.join(a.out, 'fits.csv'), 'w', newline='') as fh:
        cols = ['module', 'algorithm', 'quantity', 'n_points', 'slope', 'ci_low', 'ci_high', 'r2',
                'pred_rel_err_largest', 'largest_size_finished', 'dnf_sizes']
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for f in fits:
            w.writerow({k: ('%.4f' % v if isinstance(v, float) else v) for k, v in f.items() if k in cols})
    captions = []
    for fig_no, m in enumerate(sorted({k[0] for k in series}), 1):
        fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
        for ax, col, ylabel in ((axes[0], 'time_s', 'median run time (seconds)'),
                                (axes[1], 'ops', 'main operation count (see README)')):
            for (mm, algo), rs in sorted(series.items()):
                if mm != m:
                    continue
                pts = [(int(r['size']), float(r[col]), float(r['time_iqr_s'] or 0) if col == 'time_s' else 0)
                       for r in rs if r['status'] == 'OK' and r[col] and float(r[col]) > 0]
                if not pts:
                    continue
                x, y, e = zip(*pts)
                ax.errorbar(x, y, yerr=e if col == 'time_s' else None, marker='o', capsize=3, label=algo)
            ax.set_xscale('log', base=2)
            ax.set_yscale('log')
            ax.set_xlabel(XLABEL[m])
            ax.set_ylabel(ylabel)
            ax.grid(True, which='both', alpha=0.3)
            ax.legend()
        cap = 'Figure %d. %s: median time of 5 runs (bars: interquartile range) and main operation count against input size, log-log axes.' % (fig_no, TITLES[m])
        fig.suptitle(TITLES[m])
        fig.text(0.5, 0.005, cap, ha='center', fontsize=8, wrap=True)
        fig.tight_layout(rect=(0, 0.04, 1, 0.95))
        fig.savefig(os.path.join(a.out, 'plots', 'module_%s.png' % m), dpi=150)
        plt.close(fig)
        captions.append(cap)
    with open(os.path.join(a.out, 'plots', 'captions.txt'), 'w') as fh:
        fh.write('\n'.join(captions) + '\n')
    print('fits.csv and %d plots written to %s' % (len(captions), a.out))


if __name__ == '__main__':
    main()
