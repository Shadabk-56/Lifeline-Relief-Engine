# Prediction log - Group 31

## 

## Entry 1 - Module A (owner: Shadab) - knapsack\_vs\_n

* **Date/time:** 2026-11-24 / 15:00
* **Experiment:** DP knapsack vs ratio greedy, pooled crates n = 100, 200, 400, 800, 1600, W = 30% of total weight (so W grows with n).
* **Expected winner:** greedy is faster at every size (it does less work); the DP is the one that is optimal.
* **Numeric prediction:** DP cells = n\*W is about 3.2 n^2, so DP ops slope 2.0 (+-0.1) and DP time slope 2.0 (+-0.3). Greedy ops slope 1.1 (1.0 to 1.3) because the merge sort does n log n comparisons. Ratio (DP/greedy time) at n = 1600 between 50 and 500.
* **Reasoning:** the DP loop touches every capacity cell for every crate; W is proportional to n here, hence n^2. Greedy sorts and scans once. A pure-Python cell update costs about as much as one comparison, so the ratio is close to W/log n.
* **Result:** DP ops slope 1.96 (95% CI 1.95-1.98), DP time slope 2.01 (R2 0.9997), greedy ops slope 1.20, DP/greedy time ratio at n=1600 is 109x. Greedy was faster at every size.
* **What I got wrong and why:** Nothing outside tolerance. The greedy ops slope (1.20) is above 1.0 because the merge sort does n log n comparisons, so the local slope on log-log axes is slightly above 1.

## Entry 2 - Module B (owner: Shadab) - shortest\_path\_vs\_V

* **Date/time:** 2026-11-24 / 15:00
* **Experiment:** heap Dijkstra vs Bellman-Ford vs array Dijkstra on synthetic connected networks, V = 250 ... 4000, E about 2.5 V.
* **Expected winner:** heap Dijkstra for V >= 1000.
* **Numeric prediction:** heap Dijkstra relaxations slope 1.0 (+-0.05); array Dijkstra comparisons+relaxations slope 2.0 (+-0.1). Bellman-Ford stops early, and on random sparse graphs the number of rounds is about the diameter (small), so I expect its slope between 1.0 and 1.5 and NOT the O(VE) = quadratic of the worst case; its time at V = 4000 is 2 to 20 times the heap Dijkstra time. At V = 250 heap and array Dijkstra are within a factor 2 of each other; crossover (heap faster) between V = 250 and V = 1000.
* **Reasoning:** random graphs have a small diameter, so Bellman-Ford needs few rounds; the O(VE) bound needs a long shortest-path tree (like trap case 48), which the random networks do not have. The hand-written Python heap has a large constant, delaying the crossover with the array version.
* **Result:** heap Dijkstra relaxations slope 1.0005, array Dijkstra ops slope 1.994, Bellman-Ford ops slope 1.07 and time slope 1.13 (CI 0.51-1.75, R2 0.92, noisy). At V=4000 Bellman-Ford took 1.29x the heap Dijkstra time. At V=250 array Dijkstra took 5.0x the heap time.
* **What I got wrong and why:** Two predictions missed. (1) I expected Bellman-Ford to be 2-20x slower than heap Dijkstra at V=4000; it was only 1.3x. Bellman-Ford needed about 8-9 rounds at every size (ops 39,984 / 79,984 / 179,982 divided by 2E arcs), because random sparse graphs have a small diameter, so its cost stayed close to linear and my hand-written Python heap has a large constant. (2) I expected heap and array Dijkstra to be within a factor 2 at V=250 with a crossover before V=1000. Array Dijkstra was already 5x slower at V=250 (63,748 counted operations against 1,248 relaxations), so there is no crossover in the tested range; I overestimated the constant of the Python heap.

## Entry 3 - Module C (owner: Shadab) - scheduling\_vs\_n

* **Date/time:** 2026-11-24 / 15:00
* **Experiment:** weighted-interval DP with binary search vs with linear predecessor search, pooled windows n = 500 ... 8000.
* **Expected winner:** binary-search DP, but only by a constant factor.
* **Numeric prediction:** both slopes between 1.0 and 1.3 (not 2.0); ratio (quadratic/binary time) at n = 8000 between 1.1 and 3.
* **Reasoning:** the O(n^2) bound needs a window to look back over many others. In pooled data each case occupies its own 1440-minute day (shift 1440\*i), so a back-scan only crosses the windows of the same day (tens, not thousands). I expect the quadratic baseline to look almost linear on this data - a clash between theory and data I want to confirm and explain in the report.
* **Result:** binary-search DP time slope 1.18, quadratic DP time slope 1.16, ops slopes 1.13 and 1.09, quadratic/binary-search time ratio at n=8000 is 1.16.
* **What I got wrong and why:** Nothing outside tolerance, the ratio (1.16) is just above my lower bound of 1.1. The result confirms the clash between theory and data I expected: the O(n^2) bound does not appear because pooled windows are spread over separate days, so the back-scan crosses only a few dozen windows (269,294 against 165,069 counted operations at n=8000).

## Entry 4 - Module D (owner: Shahnawaz) - queue\_vs\_m

* **Date/time:** 2026-11-24 / 15:03
* **Experiment:** heap vs unsorted-list scan vs bucket queue, pooled alarms m = 1000 ... 16000 (about 1.5 alarms per tick, one released per tick).
* **Expected winner:** heap over the list scan; the bucket queue fastest of all.
* **Numeric prediction:** the backlog grows (arrivals exceed releases), so list-scan comparisons slope 1.9 (1.7 to 2.1) and heap comparisons slope 1.1 (1.0 to 1.3). Ratio (list/heap time) at m = 16000 between 20 and 400. Bucket queue comparisons slope 1.0 (+-0.05) and time below the heap at every size.
* **Reasoning:** each tick the scan looks at the whole backlog, which is proportional to the time elapsed; the heap pays log of the backlog. The bucket queue checks at most 10 buckets.
* **Result:** list-scan ops slope 1.995, heap ops slope 1.161, bucket ops slope 1.034. List/heap time ratio at m=16000 is 28.5x. The bucket queue was faster than the heap at every size.
* **What I got wrong and why:** All numeric predictions held. One thing I did not predict: list-scan time slope was 2.14 with a wide CI (1.61-2.66) and the step from m=4000 to 8000 took 9x the time while counted operations grew only 4.3x. That is measurement noise (large IQR), so the operation counts are the reliable evidence.

## Entry 5 - Module F (owner: Shahnawaz) - spanning\_tree\_vs\_V

* **Date/time:** 2026-11-24 / 15:03
* **Experiment:** Kruskal with union-find vs Prim with array, synthetic networks V = 250 ... 4000, E about 2.5 V.
* **Expected winner:** Kruskal for V >= 500.
* **Numeric prediction:** Kruskal (comparisons + find steps) slope 1.1 (1.0 to 1.3); Prim ops slope 2.0 (+-0.1) because of the V scans of V nodes; time ratio (Prim/Kruskal) at V = 4000 between 4 and 60.
* **Reasoning:** the graph is sparse so sorting E edges is cheap; array Prim always pays V^2. Union-find with rank and path compression is almost constant per operation.
* **Result:** Kruskal ops slope 1.12, Prim ops slope 1.994, Prim/Kruskal time ratio at V=4000 is 20.3x.
* **What I got wrong and why:** Nothing outside tolerance. Kruskal’s time slope (1.24) is higher than its ops slope (1.12) because of timing noise at small sizes (R2 0.99, wide CI).

## Entry 6 - Whole engine / campaign (both)

* **Date/time:** 2026-11-24 / 15:03
* **Experiment:** seven-day campaign on the five default cases.
* **Numeric prediction:** the story-5 landslide cases lose the trip on at least 3 of the 7 days because the waves cut a target off; on trap 47 ratio greedy/DP is below 60% on day 1; on trap 48 the fewest-roads route costs at least 1.5 times the cheapest on day 1; DP and Dijkstra results never disagree with their baselines (0 invariant errors).
* **Reasoning:** these follow from the signature and trap rules the validator already checks.
* **Result:** Campaign ran on 5 cases from our sample (1-10 tier S story 5, 1-23 tier M, 1-43 tier L, 1-47 trap 47, 1-48 trap 48) with no invariant error on any day. Trap 47, day 1: greedy loaded value 20 against DP value 100 (20.0% of optimum; 13.3% on day 5). Trap 48, day 1: the fewest-roads route cost 66,883 against 10,612 for the cheapest route (6.3 times). The story-5 case 1-10 lost the trip on 2 of 7 days (days 4 and 7).
* **What I got wrong and why:** I predicted at least 3 lost days for the story-5 case; it lost only 2. Case 1-10 has just 3 waves, and day 6 (all waves closed) still left target\_2 reachable because it sits one road from the HQ. Trips were lost on days when the closed roads cut off the day’s target, so the number of lost days depends on which target is the day’s destination and where it sits, not on the story. Case 1-48 lost the trip on 4 of 7 days, more than the landslide case.

