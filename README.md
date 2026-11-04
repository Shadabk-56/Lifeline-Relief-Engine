<div align="center">

# 🚑 LIFELINE
### Algorithmic Relief-Command Engine

**Design and Analysis of Algorithms · BS Data Science & AI · NUCES Islamabad**

![Group](https://img.shields.io/badge/Group-31-1f3b5c?style=for-the-badge)
![Section](https://img.shields.io/badge/Section-A-1f3b5c?style=for-the-badge)
![Phase](https://img.shields.io/badge/Phase-Iteration%201-orange?style=for-the-badge)
![Validation](https://img.shields.io/badge/Validator-50%2F50%20PASS-brightgreen?style=for-the-badge)
![Tests](https://img.shields.io/badge/Broken%20copies%20rejected-33%2F33-brightgreen?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Jupyter](https://img.shields.io/badge/Jupyter-Notebooks-F37626?style=for-the-badge&logo=jupyter&logoColor=white)

*A disaster-relief world where every operational decision hides a classic algorithm problem.*

[Overview](#-overview) · [Quick start](#-quick-start) · [The data](#-the-data) · [Validator](#-the-validator) · [Algorithms](#-selected-algorithms) · [Structure](#-repository-structure) · [Team](#-team)

</div>

---

## 📖 Overview

**Operation LIFELINE** is the relief command after a flood, earthquake or cyclone. Roads are damaged, supplies are scarce, rescue windows overlap and alarms compete for attention. Our job as its engineering team is to:

1. **Generate** a synthetic, reproducible dataset of 50 disaster cases from six case studies,
2. **Validate** it with an independent checker that rejects bad data,
3. **Select and justify** the algorithms that will solve each decision in Iteration 2.

This repository holds **Iteration 1: data generation, validation and algorithm selection**. Iteration 2 (implementation, experiments, seven-day campaign) will be added here later.

```mermaid
flowchart LR
    A[Group seed 31] --> B[Generator notebook]
    B --> C[(cases.xlsx<br/>50 cases · 20 sheets)]
    C --> D[Validator notebook]
    D --> E{All rules V1-V8}
    E -->|PASS| F[validation_report.txt]
    E -->|FAIL| B
    G[35 test workbooks<br/>2 valid · 33 broken] --> D
    C --> H[Proposal: algorithm selection]
```

---

## 🚀 Quick start

> **Requirements:** Python 3.9+, Jupyter, and `pip install openpyxl numpy`

| Step | What to do | Result |
|---|---|---|
| 1 | Clone this repository | Local copy |
| 2 | Open `generator/generator.ipynb` → **Kernel → Restart & Run All** | `cases.xlsx` is written (about 15 seconds) |
| 3 | Open `validator/validator.ipynb` → **Kernel → Restart & Run All** | Prints `50/50 cases PASS`, rebuilds the tests, writes `validation_report.txt` |

```bash
git clone https://github.com/Shadabk-56/24I-3053-A_24I-4087-A.git
cd 24I-3053-A_24I-4087-A
pip install openpyxl numpy jupyter
jupyter notebook
```

Everything is **deterministic**: all randomness comes from the group seed (31) and the case number, so a rerun produces an identical workbook.

---

## 🗃️ The data

`cases.xlsx` contains **exactly 50 cases** in **20 sheets**, written only by the generator (never edited by hand).

| Tier | Cases | Size | Purpose |
|---|---|---|---|
| **S** | 00 – 19 | small | exhaustive search is possible, so tier S has verified optimal answers (`claims`) |
| **M** | 20 – 39 | medium | realistic mid-size instances |
| **L** | 40 – 45 | large | up to ~2,000 locations, 5,000 alarms |
| **X** | 46 – 49 | trap cases | deliberately hostile but valid |

### 🌍 Six case studies

Case `k` belongs to story `(k mod 6) + 1`.

| # | Story | What makes it special |
|---|---|---|
| 1 | 🌊 **Delta Flood** | flat delta, roads under water in waves, food and water matter most |
| 2 | 🏔️ **Mountain Earthquake** | near-tree road map, urgent medical needs, bursts of alarms |
| 3 | 🌀 **Coastal Cyclone** | many shelters, short overlapping rescue windows, noisy radio using all 38 symbols |
| 4 | 🏙️ **Urban Flash Flood** | dense network, more than 1.5 alarms per tick, rare crates |
| 5 | ⛰️ **Landslide Corridor** | single mountain highway, a collapse cuts a target off |
| 6 | 🏕️ **Outbreak Camp** | perishable supplies, one beacon symbol dominates the radio log |

### 🪤 The four trap cases

<details>
<summary><b>46 · Dock-order trap</b> — click to expand</summary>

1,500–3,000 crates whose weight, expiry and serial are sorted ascending and value is sorted descending. Sorting routines that pick the first or last element as pivot degrade to quadratic time.
</details>

<details>
<summary><b>47 · Best-looking-crate trap</b> — click to expand</summary>

One tiny crate with the best value per kg blocks two crates that would fill the truck. Greedy by value per kg reaches only **111 of the optimum 200 (55.5%)**.
</details>

<details>
<summary><b>48 · Shortest-looks-cheapest trap</b> — click to expand</summary>

A path of 1,500–3,000 locations with a two-road shortcut. The fewest-roads route costs **126** while the cheapest route costs **35** (3.6 times more).
</details>

<details>
<summary><b>49 · Near-miss trap</b> — click to expand</summary>

94% of a 50,000–100,000 symbol log is one repeated symbol, and the long patterns differ only in their last symbol. Naive matching comes close to a match at almost every position before failing.
</details>

### 📊 Dataset at a glance

| Fact | Value |
|---|---|
| Cases | 50 (20 S · 20 M · 6 L · 4 X) |
| Sheets | 20 (exact headers and order) |
| Tier S where value-per-kg greedy is not optimal | 17 of 20 (5 required) |
| Tier S where the fewest-roads route is not the cheapest | 11 of 20 (5 required) |
| Largest case | 1,961 locations · 4,803 alarms · 2,792 windows |
| File size | about 3.6 MB |

---

## ✅ The validator

The validator **never imports the generator**. It re-reads `cases.xlsx` and recomputes everything: counts, lengths, connectivity, planted objects, claims (with different algorithms from the generator), signature rules, variety rules and trap rules.

| Check | What it covers |
|---|---|
| **V1** | exactly 20 sheets with the right headers, 50 case ids, correct tier and scenario |
| **V2** | every size and value is inside its range |
| **V3** | identifiers are unique and consecutive, every reference exists |
| **V4** | network is connected before closures, waves are disjoint and within their size limit |
| **V5** | pattern counts, edit bounds, log parts, tier S claims |
| **V6** | planted objects: tour, vertex cover, safety assignment, ration selection |
| **V7** | signature rules of each story and the variety rules across cases |
| **V8** | the four trap rules |

It also **rejects bad data**. `validator/tests/` holds 2 valid single-case workbooks and 33 deliberately broken copies (disconnected network, duplicate crate id, wrong pattern count, invalid tour, out-of-range weight, broken safety assignment, and more). `validation_report.txt` shows every one being rejected.

<details>
<summary><b>Latest result</b> — click to expand</summary>

```text
SUMMARY: 50/50 cases PASS, 0 workbook-level problems
TEST SUMMARY: 2 valid copies passed, 33/33 broken copies rejected.
OVERALL: ALL CHECKS BEHAVED AS EXPECTED
```
</details>

---

## 🧠 Selected algorithms

Full justification, including when each choice would fail, is in [`proposal.pdf`](proposal.pdf).

| Module | Decision | Primary | Baseline |
|---|---|---|---|
| **A** Relief inventory | what to load on the truck | dynamic programming, O(nW) | greedy by exact value per weight |
| **B** Route planning | which route to drive | Dijkstra with heap, O((V+E) log V); BFS for fewest roads | Bellman-Ford |
| **C** Rescue scheduling | which windows to staff | earliest-finish greedy for count; weighted-interval DP for value | O(n²) DP |
| **D** Emergency queue | which alarm first | binary heap | unsorted list with scan |
| **F** Network planning | how to lay cable | Kruskal with union-find | Prim with array |

---

## 📁 Repository structure

```text
24I-3053-A_24I-4087-A/
├── cases.xlsx               # the 50-case dataset (written by the generator)
├── generator/
│   ├── generator.ipynb      # data generator (run top to bottom)
│   └── README.md
├── validator/
│   ├── validator.ipynb      # validator, test builder and report writer
│   ├── tests/               # 2 valid + 33 broken workbooks
│   └── README.md
├── validation_report.txt    # validator output: 50 PASS + every broken copy rejected
├── approach.md / .pdf       # approach note (4 parts)
├── proposal.pdf             # two-page algorithm-selection report + work division
├── docs/                    # proposal build script, commit note
├── members.txt
└── repository.txt
```

---

## 🛣️ Project progress

- [x] Group seed and private repository set up
- [x] Generator for all 20 sheets
- [x] Four trap cases built and checked
- [x] Tier S claims by exhaustive search
- [x] Independent validator (V1 to V8)
- [x] 35 test workbooks and validation report
- [x] Approach note
- [x] Algorithm-selection proposal
- [ ] **Iteration 2:** implement algorithms A, B, C, D, F from scratch
- [ ] Unit, integration and fault-injection tests
- [ ] Experiments with timing, operation counts and growth fits
- [ ] Seven-day campaign
- [ ] Recommendation and final report

---

## 👥 Team

| Member | Roll number | Section |
|---|---|---|
| **Shadab Ahad** | 24I-3053 | A |
| **Muhammad Shahnawaz** | 24I-4087 | A |

This is a two-member group with the instructor's permission. For Iteration 1 all commits were pushed from one account with the instructor's permission (see [`docs/commit_note.md`](docs/commit_note.md)); from Iteration 2 each member commits from his own account.

---

## 📝 Notes and honesty statement

- **Conventions the statement leaves open:** `wave_no` and `tour.step` start at 0; `rule_no` and `part` start at 1. The nearest-neighbour tour is checked with both tie rules.
- **AI assistance:** AI tools were used to help build the generator, validator and documents. Both members are responsible for every submitted line and must be able to explain it.
- All data is synthetic. Results are reproducible from the group seed.

<div align="center">

*Course: Design and Analysis of Algorithms · NUCES Islamabad · Group 31*

</div>
