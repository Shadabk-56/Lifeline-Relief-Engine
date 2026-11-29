# LIFELINE - Algorithmic Relief-Command Engine (Group 31)

Design and Analysis of Algorithms, NUCES Islamabad. Members: Shadab Ahad (24I-3053-A), Muhammad Shahnawaz (24I-4087-A).
Iteration 1 (data, validator, proposal) is described in `docs/README_iteration1.md`. This file is Iteration 2.

## 1. Setup and run commands
Python 3.9+ (tested on 3.12). Dependencies: `pip install -r requirements.txt` (numpy, pandas, openpyxl, scipy, matplotlib).
Always run from the repository root.

| Purpose | Command |
|---|---|
| Unit, integration, reference tests | `python -m unittest discover -s tests -t .` |
| Fault-injection tests (6 planted bugs, all must be caught) | `python -m tests.fault_injection` |
| Seven-day campaign on five cases (readable output, saved in `results/`) | `python -m src.cli campaign --data cases.xlsx` |
| Campaign on chosen cases | `python -m src.cli campaign --data cases.xlsx --cases 31-04 31-41 31-47` |
| All experiments (full sizes; long) | `python -m src.experiments --data cases.xlsx --out results` |
| Smoke test of the experiments | `python -m src.experiments --data cases.xlsx --out results --quick` |
| Fits and plots from `results/results.csv` | `python -m src.analysis --results results/results.csv --out results` |

**Data.** All reported results use the master dataset **master_release_v1 (2026-11-12)**; `cases.csv` SHA-256 =
`9cd8989098ccac9c16d4f8031217fd298f88b9ca6dbb8c473e4a4b4c906038c4` (all 20 files verified against CHECKSUMS.txt by `make_sample`).
The full CSVs (358 MB) are not in the repository. Our sample (seed 31, positions 3, 10, 17, ... of every tier: 20 S, 60 M, 14 L, 15 X cases = 109 cases) is extracted once with
`python -m src.make_sample --master <master folder> --out <sample folder>`; its case list is `results/sample_manifest.txt`, its version is `results/master_version.txt`.
Every other command takes `--data <sample folder>`; set `$env:LIFELINE_DATA=<sample folder>` (PowerShell) before the tests. `cases.xlsx` (our own Iteration 1 file) also works as `--data`.
Experiments pool consecutive tier-M cases of the sample (Section 4.3); networks are synthetic, seed 31 + V.

Random seeds: group seed 31 everywhere (synthetic networks use 31 + V). No other randomness in `src/`.

## 2. Structure
```
src/structures.py   merge sort, binary min-heap, union-find (own code, with operation counters)
src/data_loader.py  cases.xlsx / master CSV loader, pooling and synthetic networks (pandas used for file reading only)
src/module_a.py     A  knapsack: DP (primary), greedy by exact ratio (baseline)
src/module_b.py     B  Dijkstra+binary heap (primary), Bellman-Ford and array Dijkstra (baselines), BFS fewest roads
src/module_c.py     C  earliest-finish greedy (count), weighted-interval DP with binary search (primary), O(n^2) DP (baseline)
src/module_d.py     D  binary heap (primary), list scan (baseline), bucket queue (extra), FIFO (campaign comparison)
src/module_f.py     F  Kruskal + union-find (primary), Prim with array (baseline)
src/validation.py   invariant checks run on every output (load, windows, route, release order, cable)
src/campaign.py     seven-day coordinator;  src/cli.py command line
src/experiments.py  timing/ops/memory runner;  src/analysis.py fits and plots
tests/              unit, integration, reference (tier-S claims, brute force), fault injection
results/            results.csv, fits.csv, plots/, campaign_*.txt, test_output.txt, fault_injection_report.txt
```
Libraries: pandas/openpyxl (reading the workbook/CSVs), numpy and scipy (percentiles and regression in the analysis only),
matplotlib (plots), unittest (tests). No library performs sorting, heap, shortest-path, spanning-tree, knapsack or scheduling
work inside an evaluated algorithm. Reference checks in `tests/` (brute force, Floyd-Warshall, brute-force MST) are kept apart from `src/`.

## 3. Problem definitions (as implemented)
- **A Relief inventory.** Input: n crates (weight w, value v of the day), capacity W. Output: set of crates with total weight <= W and maximum total value.
  DP over capacity, O(nW) time, one byte row per crate for reconstruction (O(nW) bytes). Greedy: ratio v/w compared by cross-multiplication, ties by crate_id, skip what does not fit.
- **B Route planning.** Input: V locations, E roads, today's blocked roads, source 0. Cost of step u->v = minutes + penalty(v). Output: cheapest route and cost or none,
  reachable set, a fewest-roads route (level-by-level, neighbours in ascending id).
- **C Rescue scheduling.** Input: n windows, touching windows compatible. Output: most windows (greedy by finish) or most total value (weighted DP).
- **D Emergency queue.** Input: m alarms. One alarm released per tick, the most urgent present (priority desc, tick asc, id asc). If nothing is present the clock jumps to the next arrival.
- **F Network planning.** Locations reachable from the HQ today; roads linking them with minimum total cable cost (spanning tree of the reachable set).
- **Campaign.** Seven days of Section 7.4 on one case. Each day: apply the change, check reachability, route (B), load (A, days 1-6 and only if the trip is made), windows (C, window_id + day divisible by 5 unavailable),
  alarms (D, extra priority-9 / priority-10 alarm at tick 0 on days 2 / 5), cable (F). Every output passes `src/validation.py`; every primary is compared with its baseline on the same day.

## 4. Operation counts (definitions)
`ops` in results.csv is one number per algorithm; `note` holds every counter as JSON. Preprocessing (sorting) is included in the counters and listed separately as `comparisons`.
| Module | `ops` = | Meaning |
|---|---|---|
| A dp | cells | table cells computed, sum over crates of (W - w + 1) |
| A greedy | comparisons | key comparisons of the merge sort (cross-multiplications) |
| B heap Dijkstra / Bellman-Ford | relaxations | directed steps tested for improvement (queue ops, nodes visited, edges examined also in `note`) |
| B array Dijkstra | relaxations + comparisons | steps tested + scan comparisons for the nearest unfinished node |
| C | comparisons + pred_steps | sort comparisons + predecessor-search steps (binary search or linear back-scan) |
| D | comparisons | heap key comparisons / list-scan comparisons / bucket checks |
| F kruskal | comparisons + find_steps | sort comparisons + union-find find calls (edges examined, unions in `note`) |
| F prim | comparisons + edges_examined | array scans + edges looked at |

Timing: single-threaded, one fresh process per measurement, 1 discarded warm-up then median of 5 runs with IQR (Q3-Q1), instance building and data loading excluded,
memory = peak extra bytes of one run measured with `tracemalloc`. A run above 5 minutes is killed and recorded as DNF; larger sizes of that algorithm are recorded DNF without running.
Hardware and software are written to `results/environment.txt` by every run. Growth fits: log-log least squares, slope with 95% CI (t distribution), R^2, and the relative error of predicting the largest size from the smaller ones (`results/fits.csv`).

## 5. Testing
`python -m unittest discover -s tests -t .` runs 39 tests (output in `results/test_output.txt`): random inputs against brute force (A, C, F), against Floyd-Warshall (B),
all tier-S `claims` (cargo, window count, window value), boundary cases (exact fit, nothing fits, empty input, touching windows, idle ticks, closed roads, single location),
the trap cases (47: greedy <= 60% of optimum; 48: fewest-roads route >= 1.5 x cheapest), and the campaign on S, M, L and trap cases including unreachable destinations.
**Fault injection** (`tests/fault_injection.py`, report in `results/fault_injection_report.txt`): six bugs are planted one at a time (A1 wrong boundary, A2 wrong tie rule, B1 penalty of the source,
C1 touching windows rejected, D1 wrong urgency tie rule, F1 most expensive edges first); the matching suite must fail on each. It does on all six.
**A failure we found and fixed.** The first DP capped its inner loop at the running total weight; the tests (greedy beat the "exact" DP on random inputs) exposed that values above the cap were stale. The loop now runs over the full capacity.

## 6. Changes from the Iteration 1 proposal
| Item | Proposal | Implemented | Reason |
|---|---|---|---|
| A memory | O(W) values, O(nW) to rebuild | O(W) values plus O(nW) bytes | reconstruction needs the "taken" table |
| D | binary heap vs list scan | plus bucket queue and FIFO | bucket queue was named in the proposal as the faster alternative; FIFO only for the campaign comparison |
| B baseline | Bellman-Ford (and array Dijkstra) | both measured | proposal listed both |
Modules A, B, C, D, F as proposed; H and I are not implemented.

## 7. Recommendation (Problem N)
Evidence: `results/results.csv`, `results/fits.csv`, Figures in `results/plots/` (experiments of Section 4) and `results/campaign_*.txt`.
| Module | Ship | Evidence | Assumption | Wrong when ... (measurement that tells) |
|---|---|---|---|---|
| A | DP knapsack | exact; ops slope 1.96, time slope 2.01; trap 47: greedy reaches 20% of the optimum (campaign 1-47 day 1) | W stays in the thousands (table n x W bytes, 8.2 MB at n = 1600) | capacities in grams or n x W above ~10^8 (peak `mem_bytes` of A/dp near the machine budget); then branch and bound or an approximation scheme, greedy as fallback |
| B | heap Dijkstra (+ BFS for reachability) | relaxation count slope 1.0005; 38x faster than array Dijkstra at V = 4000 (experiment B); fewest-roads route costs 6.3x the cheapest on trap 48 | sparse maps, E <= 3V | dense maps, E/V above ~V/log V (compare ops of the two Dijkstra versions) |
| C | binary-search DP (greedy for the count) | both DPs slope ~1.2; earliest-finish reaches only 47-92% of the best value in the campaign | one staffing team | several teams or setup times (interval partitioning needed); the O(n^2) baseline is only 1.16x slower on pooled data, so the choice rests on worst-case safety |
| D | bucket queue (heap if priorities may grow) | heap 28x faster than list scan, bucket 1.4x faster than heap at m = 16000; heap wait of urgent alarms 2.0 ticks vs 803.5 for FIFO on case 1-43 | 10 priority levels, no cancellation | alarms can be cancelled or re-prioritised, or many priority levels (distinct priorities in the feed > ~100) |
| F | Kruskal + union-find | ops slope 1.12 vs 1.99 for array Prim; 20x faster at V = 4000 | sparse graph, several components after closures | dense graph, E near V^2 (E/V above ~V/log V) |

Ranked failure modes of the whole engine: (1) a destination cut off by closures with no fallback (case 1-48 lost 4 of 7 days; measure the share of skipped days per case);
(2) the knapsack table growing beyond memory (peak memory of A/dp); (3) alarm backlog: 1.5 alarms per tick never drains, so low-priority alarms wait for thousands of ticks (measure maximum wait per priority).

## 8. Known limitations
- Crate expiry is not used by the campaign (the statement's calendar does not use it).
- Pure-Python DP: about n*W loop iterations; large W (grams) would not fit in memory.
- The first run of `Dataset` on `cases.xlsx` writes `.cache_*.pkl` files next to it (ignored by git) to make later runs fast.
- Pooled alarms have a constant arrival rate, so the backlog (and the list-scan cost) is a property of the pooling; see the prediction log.
- All results in `results/` were produced on the master sample stated above, on one laptop (see `results/environment.txt`); timing of runs of a few milliseconds is noisy, so operation counts are the main growth evidence.

## 9. Bonus: web interface
`python -m src.ui --data "<sample folder>" --results results` starts a local server (standard library only) and opens http://127.0.0.1:8000 in the browser (Ctrl+C stops it).
- **7-day campaign:** choose a case, press *Play the seven days*, click a day: route, load, windows, alarms, cable layout, the checks that passed, and a map (closed roads dashed red, route green, reachable and cut-off locations coloured; large maps show the route only).
- **Modules:** run A, B, C, D or F alone for any day of the calendar with its own inputs (capacity, destination, number of alarms shown).
- **Experiments:** log-log plots of time and operation counts of every module from `results/results.csv`, with the growth fits.
- Invalid input (negative capacity, unknown destination or case) shows a readable message; long computations show a progress indicator. Code: `src/ui.py` (API) and `src/ui/index.html` (page).
