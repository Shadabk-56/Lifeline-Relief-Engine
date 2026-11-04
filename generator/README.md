# LIFELINE generator (group seed 31)

Notebook: open `generator/generator.ipynb` and run all cells (writes `cases.xlsx` in the project folder).

Reproduce `cases.xlsx` with ONE command, run from the project root:

    python generator/main.py --seed 31 --out cases.xlsx

Requirements: Python 3.9+, `openpyxl`, `numpy` (numpy is only used for the exhaustive tier-S claims).
All randomness derives from the seed and the case number (`random.Random("LIFELINE|seed|case|module|attempt")`),
so running it twice gives identical sheets. Runtime: about 15 seconds.

Files: `common.py` (ranges, graph helpers), `mod_crates.py` (crates, traps 46/47), `mod_network.py`
(locations, roads, waves, targets, trap 48), `mod_radio.py` (log, patterns, reports, trap 49),
`mod_schedule.py` (windows, alarms), `mod_planning.py` (tour, pipeline, drum, sensors, safety, rations),
`mod_claims.py` (exhaustive tier-S optima), `main.py` (assembles and writes the 20 sheets).
