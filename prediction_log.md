# Prediction log - Group 31

## 

## Entry 1 - Module A (owner: Shadab) - knapsack\_vs\_n

* **Date/time:** 2026-11-24 / 15:00
* **Experiment:** DP knapsack vs ratio greedy, pooled crates n = 100, 200, 400, 800, 1600, W = 30% of total weight (so W grows with n).
* **Expected winner:** greedy is faster at every size (it does less work); the DP is the one that is optimal.
* **Numeric prediction:** DP cells = n\*W is about 3.2 n^2, so DP ops slope 2.0 (+-0.1) and DP time slope 2.0 (+-0.3). Greedy ops slope 1.1 (1.0 to 1.3) because the merge sort does n log n comparisons. Ratio (DP/greedy time) at n = 1600 between 50 and 500.
* **Reasoning:** the DP loop touches every capacity cell for every crate; W is proportional to n here, hence n^2. Greedy sorts and scans once. A pure-Python cell update costs about as much as one comparison, so the ratio is close to W/log n.
* **Result:** \_\_\_\_
* **What I got wrong and why:** \_\_\_\_

## Entry 2 - Module B (owner: Shadab) - shortest\_path\_vs\_V

* **Date/time:** 2026-11-24 / 15:00
* **Experiment:** heap Dijkstra vs Bellman-Ford vs array Dijkstra on synthetic connected networks, V = 250 ... 4000, E about 2.5 V.
* **Expected winner:** heap Dijkstra for V >= 1000.
* **Numeric prediction:** heap Dijkstra relaxations slope 1.0 (+-0.05); array Dijkstra comparisons+relaxations slope 2.0 (+-0.1). Bellman-Ford stops early, and on random sparse graphs the number of rounds is about the diameter (small), so I expect its slope between 1.0 and 1.5 and NOT the O(VE) = quadratic of the worst case; its time at V = 4000 is 2 to 20 times the heap Dijkstra time. At V = 250 heap and array Dijkstra are within a factor 2 of each other; crossover (heap faster) between V = 250 and V = 1000.
* **Reasoning:** random graphs have a small diameter, so Bellman-Ford needs few rounds; the O(VE) bound needs a long shortest-path tree (like trap case 48), which the random networks do not have. The hand-written Python heap has a large constant, delaying the crossover with the array version.
* **Result:** \_\_\_\_
* **What I got wrong and why:** \_\_\_\_

## Entry 3 - Module C (owner: Shadab) - scheduling\_vs\_n

* **Date/time:** 2026-11-24 / 15:00
* **Experiment:** weighted-interval DP with binary search vs with linear predecessor search, pooled windows n = 500 ... 8000.
* **Expected winner:** binary-search DP, but only by a constant factor.
* **Numeric prediction:** both slopes between 1.0 and 1.3 (not 2.0); ratio (quadratic/binary time) at n = 8000 between 1.1 and 3.
* **Reasoning:** the O(n^2) bound needs a window to look back over many others. In pooled data each case occupies its own 1440-minute day (shift 1440\*i), so a back-scan only crosses the windows of the same day (tens, not thousands). I expect the quadratic baseline to look almost linear on this data - a clash between theory and data I want to confirm and explain in the report.
* **Result:** \_\_\_\_
* **What I got wrong and why:** \_\_\_\_

## Entry 4 - Module D (owner: Shahnawaz) - queue\_vs\_m

* **Date/time:** 2026-11-24 / 15:03
* **Experiment:** heap vs unsorted-list scan vs bucket queue, pooled alarms m = 1000 ... 16000 (about 1.5 alarms per tick, one released per tick).
* **Expected winner:** heap over the list scan; the bucket queue fastest of all.
* **Numeric prediction:** the backlog grows (arrivals exceed releases), so list-scan comparisons slope 1.9 (1.7 to 2.1) and heap comparisons slope 1.1 (1.0 to 1.3). Ratio (list/heap time) at m = 16000 between 20 and 400. Bucket queue comparisons slope 1.0 (+-0.05) and time below the heap at every size.
* **Reasoning:** each tick the scan looks at the whole backlog, which is proportional to the time elapsed; the heap pays log of the backlog. The bucket queue checks at most 10 buckets.
* **Result:** \_\_\_\_
* **What I got wrong and why:** \_\_\_\_

## Entry 5 - Module F (owner: Shahnawaz) - spanning\_tree\_vs\_V

* **Date/time:** 2026-11-24 / 15:03
* **Experiment:** Kruskal with union-find vs Prim with array, synthetic networks V = 250 ... 4000, E about 2.5 V.
* **Expected winner:** Kruskal for V >= 500.
* **Numeric prediction:** Kruskal (comparisons + find steps) slope 1.1 (1.0 to 1.3); Prim ops slope 2.0 (+-0.1) because of the V scans of V nodes; time ratio (Prim/Kruskal) at V = 4000 between 4 and 60.
* **Reasoning:** the graph is sparse so sorting E edges is cheap; array Prim always pays V^2. Union-find with rank and path compression is almost constant per operation.
* **Result:** \_\_\_\_
* **What I got wrong and why:** \_\_\_\_

## Entry 6 - Whole engine / campaign (both)

* **Date/time:** 2026-11-24 / 15:03
* **Experiment:** seven-day campaign on the five default cases.
* **Numeric prediction:** the story-5 landslide cases lose the trip on at least 3 of the 7 days because the waves cut a target off; on trap 47 ratio greedy/DP is below 60% on day 1; on trap 48 the fewest-roads route costs at least 1.5 times the cheapest on day 1; DP and Dijkstra results never disagree with their baselines (0 invariant errors).
* **Reasoning:** these follow from the signature and trap rules the validator already checks.
* **Result:** \_\_\_\_
* **What I got wrong and why:** \_\_\_\_

