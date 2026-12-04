<div align="center">

# 🚑 LIFELINE
### Algorithmic Relief-Command Engine

A decision-support engine for disaster relief: **what to load, which road to drive, which rescue windows to staff, which alarm to answer first, and how to lay cable.** Every algorithm is implemented from scratch, tested against brute-force references, and measured.

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![Tests](https://img.shields.io/badge/tests-39%20passing-brightgreen)
![Fault injection](https://img.shields.io/badge/fault%20injection-6%2F6%20caught-brightgreen)
![Modules](https://img.shields.io/badge/modules-A%20B%20C%20D%20F-blue)
![Course](https://img.shields.io/badge/NUCES-Design%20%26%20Analysis%20of%20Algorithms-orange)

</div>

---

## Table of contents
1. [What is LIFELINE?](#1-what-is-lifeline)
2. [Quick start](#2-quick-start)
3. [The five modules at a glance](#3-the-five-modules-at-a-glance)
4. [Seven-day campaign](#4-seven-day-campaign)
5. [Trap cases](#5-trap-cases-46-49)
6. [Results](#6-results)
7. [Testing](#7-testing)
8. [Repository structure](#8-repository-structure)
9. [Reproducibility and data](#9-reproducibility-and-data)
10. [Recommendation (Problem N)](#10-recommendation-problem-n)
11. [Known limitations](#11-known-limitations)
12. [Bonus: web interface](#12-bonus-web-interface)
13. [Team](#13-team)

---

## 1. What is LIFELINE?

A river delta has flooded, a valley town has been hit by an earthquake, a port city by a cyclone. Roads are cut, supplies are scarce, rescue windows overlap and alarms compete for attention. LIFELINE is the relief command that has to keep the region alive until the next convoy arrives.

The project runs in two iterations:

| Iteration | What we did |
|---|---|
| **1: Data and algorithm selection** | Wrote our own generator and validator for **50 synthetic cases** (6 disaster scenarios, 4 deliberately hostile trap cases) and a two-page algorithm-selection proposal. |
| **2: Implementation and evaluation** | Implemented five decision modules from first principles, tested them, measured them against baselines, and integrated them in a **seven-day campaign**. |

No algorithm was prescribed. We inspected the data, identified the computational problem behind each decision, and justified every choice.

---

## 2. Quick start

**Requirements:** Python 3.9 or newer.

```bash
git clone <this-repository-url>
cd <repository-folder>
pip install -r requirements.txt
```

Run everything **from the repository root**.

| I want to... | Command |
|---|---|
| Play the seven-day campaign on a small case | `python -m src.cli campaign --data cases.xlsx --cases 31-04` |
| See trap 47 (greedy fails) | `python -m src.cli campaign --data cases.xlsx --cases 31-47` |
| See trap 48 (fewest roads is not cheapest) | `python -m src.cli campaign --data cases.xlsx --cases 31-48` |
| Run the default five-case campaign | `python -m src.cli campaign --data cases.xlsx` |
| Run all 39 tests | `python -m unittest discover -s tests -t .` |
| Run fault-injection tests | `python -m tests.fault_injection` |
| Quick experiment smoke test | `python -m src.experiments --data cases.xlsx --out results --quick` |
| Full experiments (long) | `python -m src.experiments --data cases.xlsx --out results` |
| Fits and plots | `python -m src.analysis --results results/results.csv --out results` |
| Open the web interface | `python -m src.ui --data cases.xlsx --results results` |

> Case ids of our own workbook look like `31-04` (group seed 31, case number 04).

---

## 3. The five modules at a glance

| Module | Decision | Primary algorithm | Baseline(s) | Why the primary wins |
|---|---|---|---|---|
| **A** Relief inventory | What to load on the truck | DP knapsack, `O(nW)` | Greedy by exact value/weight ratio | Crates are indivisible, so greedy is not optimal (trap 47) |
| **B** Route planning | Which route to drive | Dijkstra + binary heap, `O((V+E) log V)`; BFS for reachability and fewest roads | Array Dijkstra `O(V²)`, Bellman-Ford `O(VE)` | Costs are positive and maps are sparse (`E ≤ 3V`) |
| **C** Rescue scheduling | Which windows to staff | Earliest-finish greedy (count); weighted-interval DP with binary search (value), `O(n log n)` | Same DP with linear predecessor search, `O(n²)` | Greedy is optimal for count but not for value; binary search protects the worst case |
| **D** Emergency queue | Which alarm to answer first | Binary heap, `O(m log m)` | Unsorted list with linear scan `O(m²)`; FIFO for comparison | Need the most urgent alarm at every tick |
| **F** Network planning | How to lay cable | Kruskal + union-find, `O(E log E)` | Prim with array `O(V²)` | Sparse graph, and closures can split it into components |

All sorting, heaps and union-find are our own code (`src/structures.py`). No library performs the core algorithm being evaluated.

### Cost rules used throughout
- The cost of a step `u → v` is `minutes + penalty(v)`: the penalty belongs to the **destination**, so costs are directed.
- A crate's ratio is `value / weight`, always compared as an exact fraction by cross-multiplication, never as a float.
- Every ordering is total: ties are broken by id ascending, so every correct implementation gives the same output.
- Touching rescue windows (one finishes when the other starts) are compatible.

---

## 4. Seven-day campaign

The campaign plays seven days on one case. Each day the world changes and the coordinator runs the modules in order:

```
day_world ──► map (closed roads removed)
                │
        ┌───────┴────────┐
        ▼                ▼
   B: Dijkstra       B: BFS
   cheapest route    reachable set ───────► F: Kruskal (cable)
        │
   destination reachable?
     │            │
    yes           no ──► trip skipped, no loading
     │
     ▼
   A: knapsack load

   C: windows and D: alarms run independently of the roads
```

| Day | Event | Change |
|---|---|---|
| 1 | Normal | none |
| 2 | Storm | minutes × 1.5 (rounded up), tool crates ×2, extra priority-9 alarm, wave 0 closed |
| 3 | Food shortage | food crates ×2, wave 1 closed |
| 4 | Dangerous area | penalties of 2 or more doubled, wave 2 closed |
| 5 | Medical emergency | medicine crates ×3, extra priority-10 alarm, wave 3 closed |
| 6 | Flood | all waves closed |
| 7 | Evacuation | no loading, all waves closed |

Every output passes an invariant check before it is accepted (`src/validation.py`):

- Dijkstra agrees with Bellman-Ford; the route uses only open roads and its cost is recomputed
- The load respects the capacity
- Staffed windows are pairwise compatible
- One alarm per tick, always the most urgent present
- The cable layout is a spanning tree of the reachable set, and Kruskal equals Prim

An unreachable destination never crashes the engine: the trip is skipped and the other modules still run.

**Sample output** (`case 31-48`, day 1):
```
B route: cost 35 over 16 roads (fewest-roads route: 2 roads, cost 126)  <-- fewest roads is NOT cheapest
```

---

## 5. Trap cases (46-49)

Four hostile but valid cases built to break naive algorithms. Each is covered by a validator check.

| Case | Trap | What it breaks | Evidence |
|---|---|---|---|
| 46 | **Dock-order**: crate list already sorted in at least three fields | Quicksort with a fixed pivot (`O(n²)`) | Validator V8 |
| 47 | **Best-looking crate**: a tiny high-ratio crate blocks two big valuable ones | Greedy knapsack | Greedy 111 vs optimal 200 (55.5%) |
| 48 | **Shortest looks cheapest**: a 2-road shortcut costing 126 versus a 16-road route costing 35 | Treating BFS as shortest path | Fewest-roads route 3.6× the cheapest |
| 49 | **Near-miss**: a log that is 94% `A`, searched with patterns like `AAAAAAAB` | Naive string matching | Validator V8 |

---

## 6. Results

Growth is measured as operation counts and runtime on at least five geometric sizes, with a log-log least-squares fit (slope, 95% confidence interval, R², relative prediction error). Full numbers are in `results/fits.csv` and `results/results.csv`.

| Module | Measured result |
|---|---|
| A | DP time slope **2.01** (quadratic in `n` with `W ∝ n`, as predicted); greedy reaches only 55.5% of the optimum on trap 47 |
| B | Relaxation count slope **1.0005**; heap Dijkstra is **38× faster** than array Dijkstra at V = 4000 |
| C | Both DPs slope about 1.2; earliest-finish greedy reaches only **47-92%** of the best value |
| D | Heap is **28× faster** than list scan; urgent alarms wait **2.0** ticks with the heap versus **803.5** with FIFO |
| F | Operation slope **1.12** (Kruskal) versus **1.99** (array Prim); Kruskal is **20× faster** at V = 4000 |

Plots (labelled axes, legends, captions in `results/plots/captions.txt`):

| | |
|---|---|
| ![Module A](results/plots/module_A.png) | ![Module B](results/plots/module_B.png) |
| ![Module C](results/plots/module_C.png) | ![Module D](results/plots/module_D.png) |
| ![Module F](results/plots/module_F.png) | |

**Honest notes**
- For module C the `O(n²)` baseline is only 1.16× slower on pooled data, because predecessors are usually close by. We chose binary search for worst-case safety, not because the measurement forced it.
- Runs of a few milliseconds are noisy, so operation counts are the main growth evidence.

---

## 7. Testing

`python -m unittest discover -s tests -t .` runs **39 tests** (output in `results/test_output.txt`):

- Random inputs against brute force (A, C, F) and Floyd-Warshall (B)
- Every tier-S optimum recorded in the `claims` sheet
- Boundary cases: exact fit, nothing fits, empty input, touching windows, idle ticks, closed roads, single location
- Trap cases 47 and 48
- The campaign on small, medium, large and trap cases, including unreachable destinations

**Fault injection** (`tests/fault_injection.py`): six bugs are planted one at a time and the suite must fail on each. It does on all six.

| Bug | Planted fault |
|---|---|
| A1 | Wrong boundary in the knapsack |
| A2 | Wrong tie rule |
| B1 | Penalty of the source instead of the destination |
| C1 | Touching windows rejected |
| D1 | Wrong urgency tie rule |
| F1 | Most expensive edges first |

**A failure we found and fixed.** Our first DP capped its inner loop at the running total weight. The tests exposed it: greedy beat the supposedly exact DP on random inputs, because values above the cap were stale. The loop now runs over the full capacity.

---

## 8. Repository structure

```
src/
  structures.py     merge sort, binary min-heap, union-find (own code, with operation counters)
  data_loader.py    workbook / CSV loader, pooling, synthetic networks
  module_a.py       knapsack
  module_b.py       Dijkstra, BFS, Bellman-Ford, array Dijkstra
  module_c.py       interval scheduling
  module_d.py       emergency queue
  module_f.py       Kruskal, Prim
  validation.py     invariant checks on every output
  campaign.py       seven-day coordinator
  cli.py            command line
  experiments.py    timing, operation and memory runner
  analysis.py       fits and plots
  ui.py, ui/        bonus web interface
tests/              unit, integration, reference and fault-injection tests
results/            results.csv, fits.csv, plots/, campaign outputs, test output
generator/          Iteration 1: writes cases.xlsx from the group seed
validator/          Iteration 1: checks cases.xlsx and rejects broken copies
cases.xlsx          Iteration 1: the 50 generated cases
approach.md         Iteration 1: approach note
proposal.pdf        Iteration 1: algorithm-selection report
report.pdf          Iteration 2: final report
prediction_log.md   predictions written before each experiment round
```

**Libraries.** `pandas` and `openpyxl` read the workbook; `numpy` and `scipy` are used only for percentiles and regression in the analysis; `matplotlib` draws the plots. No library performs sorting, heap, shortest-path, spanning-tree, knapsack or scheduling work inside an evaluated algorithm. Reference checks in `tests/` are kept apart from `src/`.

---

## 9. Reproducibility and data

- **Seed.** Group seed `31` everywhere (synthetic networks use `31 + V`). There is no other randomness in `src/`.
- **Our data.** `cases.xlsx` is written by our own generator and works directly as `--data`.
- **Master dataset.** Reported experiment results use the course master dataset `master_release_v1 (2026-11-12)`. The full CSV files (358 MB) are course material and are **not** included in this repository. `cases.csv` SHA-256: `9cd8989098ccac9c16d4f8031217fd298f88b9ca6dbb8c473e4a4b4c906038c4`.
- **Timing method.** Single-threaded, one fresh process per measurement, one discarded warm-up, then the median of five runs with the interquartile range. Data loading is excluded. Hardware and software are written to `results/environment.txt`. A run above five minutes is recorded as DNF.
- **Cache.** The first run on `cases.xlsx` writes `.cache_*.pkl` files next to it to speed up later runs (ignored by git).

---

## 10. Recommendation (Problem N)

For the lead designer of the relief command: what to ship, on what evidence, and when the advice stops being right.

| Module | Ship | Depends on | Wrong when... | Measure |
|---|---|---|---|---|
| A | DP knapsack | Capacity `W` stays in the thousands | Capacity in grams, or `n × W` above about 10⁸ | Peak memory of the DP |
| B | Heap Dijkstra, BFS for reachability | Sparse maps, `E ≤ 3V` | Dense maps, `E/V` above about `V / log V` | Compare operation counts of the two Dijkstra versions |
| C | Binary-search DP (greedy for count) | One staffing team | Several teams or setup times | Whether overlapping windows need several teams |
| D | Bucket queue (heap if priorities may grow) | 10 priority levels, no cancellation | Alarms get cancelled or re-prioritised, or many priority levels | Number of distinct priorities in the feed |
| F | Kruskal + union-find | Sparse graph | Dense graph, `E` near `V²` | `E/V` ratio |

**Top three failure modes of the whole engine**
1. A destination cut off by closures with no fallback. Case 1-48 of the master sample lost four of seven days. *Measure:* the share of skipped days per case.
2. The knapsack table growing beyond memory. *Measure:* peak memory of the DP.
3. Alarm backlog: at 1.5 alarms per tick the queue never drains, so low-priority alarms wait thousands of ticks. *Measure:* maximum wait per priority.

---

## 11. Known limitations

- Crate expiry is not used by the campaign, because the calendar in the statement does not use it.
- The DP is pure Python with about `n × W` loop iterations; a very large `W` would not fit in memory.
- Pooled alarms have a constant arrival rate, so the backlog (and the list-scan cost) is partly a property of the pooling.
- Modules E, G, H and I are not implemented.
- Results were produced on one laptop; see `results/environment.txt`.

---

## 12. Bonus: web interface

```bash
python -m src.ui --data cases.xlsx --results results
```

Open <http://127.0.0.1:8000> (`Ctrl+C` stops the server). Built with the Python standard library only.

- **Seven-day campaign:** pick a case, press *Play the seven days*, then click a day to see the route, load, windows, alarms, cable layout and the checks that passed. The map shows closed roads dashed red, the route in green, and reachable and cut-off locations in different colours.
- **Modules:** run A, B, C, D or F alone for any day with its own inputs.
- **Experiments:** log-log plots of time and operation counts from `results/results.csv`, with the growth fits.
- Invalid input shows a readable message and long computations show a progress indicator.

---

## 13. Team

| Member | Roll number | Main areas |
|---|---|---|
| **Shadab Ahad** | 24I-3053-A | Modules B, C, F; seven-day campaign coordinator; trap cases 46-48; validator checks V5-V8 |
| **Muhammad Shahnawaz** | 24I-4087-A | Modules A, D; radio, sites, pipeline, sensors, safety and rations data; trap case 49 |

Group 31 · National University of Computer and Emerging Sciences, Islamabad · Design and Analysis of Algorithms

*Every member can explain and modify the whole project.*
