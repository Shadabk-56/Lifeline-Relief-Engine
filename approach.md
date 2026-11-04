# LIFELINE Iteration 1 - Approach Note (Group 31, seed 31)

Every random choice comes from `random.Random("LIFELINE|31|case|module|attempt")`, so each case and module has its own stream and the workbook is reproduced exactly (checked by generating twice). Conventions the statement leaves open: `wave_no` and `tour.step` start at 0, `rule_no` starts at 1, `part` starts at 1; the nearest-neighbour tour uses lowest site number on ties and the validator also tests the highest-number tie rule.

## 1. From story to numbers

| Story | Main choices and the sentence that justifies them |
|---|---|
| 1 Delta Flood | Tree built by attaching each village to one of the last six (long thin delta), then local extra roads; E = 1.2-1.5 V ("small villages joined by raised roads"). Penalties weighted to 65% of 2/4/6, then topped up to 45% ("roads go under water"). 3-5 waves. Food/water quota 55% plus a random 0-10% extra ("food and water matter most"). |
| 2 Mountain Earthquake | Near-tree: E = V to 1.3 V with extras only within 5 positions ("few roads, almost no alternatives"). Medicine/tool quota 45%. Alarm ticks are drawn 60% around burst centres with exponential spread ("bursts after each aftershock"); priorities skewed high, mean forced above 6.2. |
| 3 Coastal Cyclone | Hub-biased attachment (a port); shelters = 25% + 1 of locations. Windows 5-90/120 min, squeezed into a short horizon on tier S until the mean overlap is at least 2.1 ("short and overlapping"). 20% of log symbols are random noise and every missing symbol is inserted, giving 38 of 38 symbols ("radio full of noise"). |
| 4 Urban Flash Flood | Random attachment plus random extras, E at least 1.75 V ("dense city, many alternative routes"). Alarm rate 1.5-1.8 per tick on every tier. Rare crates: quota 10% plus 0-10% extra. |
| 5 Landslide Corridor | A spine road 0-1-...-(V-1) with at most 0.2 V chords of span 2-4 and degree capped at 4 ("single highway along a gorge"). The generator removes one road, tests that the far side still holds a shelter or hospital, and plants that road in a wave, so one target is cut off. |
| 6 Outbreak Camp | Only 3 beacon words in the log, then 30% of the positions overwritten with one symbol ("beacons repeat"); medicine/water quota 55%; 55% of crates expire in 0-300 ("supplies spoil"). |

Other sizes are uniform inside the tier ranges. Crate value is weight x U(2,6) plus noise, so value and weight are correlated and ratios are close together (this makes knapsack harder than random data). Safety rules per switch are assigned to the 26 M and L cases as 7 low (2.5-3.4), 9 middle (3.6-4.7), 10 high (4.9-6.0).

## 2. Planted objects and claims

- **Tour:** nearest-neighbour tour from site 0; on tiers L and X, 2-opt improves it and the generator asserts the length is not above either nearest-neighbour variant. `tour_length` is computed, never typed.
- **Sensor cover:** the cover of k nodes is chosen first; every non-cover node gets an edge to a cover node, and every extra edge has a cover endpoint, so the cover touches all edges by construction.
- **Safety rules:** a planted 0/1 assignment is chosen first; each rule picks three different switches with random signs and, if no literal is true, one literal is flipped. The rule count is chosen inside its band.
- **Rations:** a random subset is chosen, its sum becomes the target, the other items are random.
- **Radio:** patterns of lengths 2 and 4 (and sometimes 8) are copied from the log; longer ones are copies with one symbol changed; counts use overlapping search. A rule forces at least two occurring and one absent pattern. `edit_bound` is the true DP distance plus 0-5 slack, capped at the sum of lengths.
- **Windows:** two to three touching pairs are planted by moving the start of one window to the finish of another.
- **Claims (tier S):** the generator uses exhaustive search (all crate subsets with numpy, recursion over all compatible window sets, all drum compositions, all 8! tours, all vertex subsets). The validator recomputes them with different methods (knapsack DP, weighted-interval DP, rod DP, Held-Karp, subset enumeration by size).
- **Variety:** the greedy-fails and route-gap properties are re-drawn with a new attempt number until they hold; 17 of 20 tier-S cases defeat the ratio greedy and 11 of 20 have a fewest-roads route that is not cheapest (5 required).

## 3. The traps

- **46 Dock-order:** 1,500-3,000 crates whose weight, expiry and serial are each sorted ascending and value sorted descending, so four fields are monotone. Sort routines that choose the first or last element as pivot degrade to O(n^2), and insertion-style code looks deceptively fast. Validator: V8, counts monotone fields including the exact value/weight ratio.
- **47 Best-looking-crate:** one 1 kg crate (value 11, ratio 11) plus two 10 kg crates (value 100 each, ratio 10) and 10-14 kg low-ratio fillers, capacity 20. Greedy takes the small crate first and blocks the two good ones: 111 against the optimum 200 (55.5%). Validator: V8, recomputes the greedy and a DP, requires greedy at most 60%.
- **48 Shortest-looks-cheapest:** a path of 1,500-3,000 locations with cheap local chords, plus a hub at position 60 joined to HQ and to the target at position 20 by two 60-minute roads. The only 2-road route costs 126, the cheapest costs 35 (ratio 3.6), and the longest distance is far above 500 roads. Validator: V8, runs Dijkstra, a layered fewest-road search, and a double-sweep BFS.
- **49 Near-miss:** 94% of the log is the one-symbol block `A`, then a noisy tail without `B`. Patterns of length 8-40 are `A...AB` (never occur), so a naive scan matches nearly all symbols at almost every position before failing. Validator: V8, longest periodic run for every block length up to 8 and the near-miss position count.

## 4. What will be hard

| Story | Two hardest decisions and the data property behind them |
|---|---|
| 1 | Routing: many penalty-2+ locations make fewest-roads differ from cheapest. Loading: food/water crates have similar ratios, so greedy loses to DP. |
| 2 | Routing: near-tree map, so one closed road disconnects a target. Alarm queue: bursts create backlogs of high priorities. |
| 3 | Rescue scheduling: dense overlaps make greedy choices interact. Radio: noisy log uses all 38 symbols, so compression gains are small. |
| 4 | Alarm queue: 1.5-1.8 alarms per tick against one release per tick, so a large backlog. Loading: 10%+ rare, high-value crates. |
| 5 | Routing: a bridge in the highway is in a wave, so the target is unreachable and the campaign must skip it. Network planning: a spanning forest of the cut map. |
| 6 | Loading: half of the crates expire early and medicine/water dominate. Radio search: one symbol is at least 25% of the log, so many false starts. |
