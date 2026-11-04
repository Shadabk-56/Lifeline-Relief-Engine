"""Builds generator/generator.ipynb and validator/validator.ipynb from the .py sources, so the notebooks and
scripts always contain the same code.   Run from the project root:  python docs/build_notebooks.py"""
import re
from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parent.parent
GEN = ROOT / "generator"
VAL = ROOT / "validator"

SETUP = '''from pathlib import Path
ROOT = Path.cwd()
if ROOT.name in ("generator", "validator"):   # notebooks live in a sub-folder of the project
    ROOT = ROOT.parent
print("project root:", ROOT)'''


def flatten(path):
    s = Path(path).read_text()
    s = re.sub(r"^from common import \([^)]*\)\n", "", s, flags=re.M)
    s = re.sub(r"^from (common|mod_\w+) import .*\n", "", s, flags=re.M)
    s = re.sub(r"^import mod_\w+ as \w+\n", "", s, flags=re.M)
    s = re.sub(r"^sys\.path\.insert.*\n", "", s, flags=re.M)
    for pre in ("MC", "MN", "MR", "MS", "MP", "MCL"):
        s = s.replace(pre + ".", "")
    return s.strip() + "\n"


def cut_main(s):
    """drop the argparse main() and the __main__ guard (a notebook calls run() instead)."""
    i = s.find("\ndef main():")
    return s[:i].rstrip() + "\n" if i != -1 else s


def nb(cells):
    n = nbf.v4.new_notebook()
    n.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    n.cells = [nbf.v4.new_markdown_cell(c) if k == "md" else nbf.v4.new_code_cell(c) for k, c in cells]
    return n


def build_generator():
    mods = [
        ("common.py", "Shared helpers",
         "Alphabet, size ranges per tier, seeded random streams (one per case and module), graph helpers "
         "(BFS, Dijkstra, fewest-roads vs cheapest route) and overlap/edit-distance helpers."),
        ("mod_crates.py", "Crates, capacity and traps 46 and 47",
         "Story quotas (food/water, medicine/tool, rare, spoilage), capacity 10-70% of total weight, exact-ratio "
         "greedy and knapsack DP helpers, dock-order trap and best-looking-crate trap."),
        ("mod_network.py", "Locations, roads, waves, targets and trap 48",
         "Per-story network shapes, penalties, wave planning (including the planted cut road of story 5) and the "
         "shortest-looks-cheapest trap."),
        ("mod_radio.py", "Radio log, patterns, reports and trap 49",
         "Story-shaped logs, patterns with overlapping counts, reports with a DP edit bound, and the near-miss trap."),
        ("mod_schedule.py", "Rescue windows and alarm stream",
         "Windows with planted touching pairs (overlap rule for story 3) and alarms with rate 1.2-1.8 per tick, bursts "
         "for story 2 and priority rules."),
        ("mod_planning.py", "Tour, pipeline, drum, sensors, safety rules, rations",
         "Planted objects that are correct by construction: nearest-neighbour + 2-opt tour, vertex cover, "
         "satisfiable 3-literal rules, subset-sum selection."),
        ("mod_claims.py", "Tier S claims by exhaustive search",
         "Brute-force optima for cargo, windows, drum, tour and vertex cover."),
    ]
    cells = [("md", "# LIFELINE - Data generator (group 31, seed 31)\n\nRun all cells from top to bottom. The last cells "
                    "write `cases.xlsx` (50 cases, 20 sheets) into the project folder. All randomness comes from the "
                    "seed and the case number, so every run gives the same workbook.\n\nRequirements: `openpyxl`, `numpy`."),
             ("code", SETUP)]
    for fname, title, desc in mods:
        cells.append(("md", f"## {title}\n\n{desc}\n\n(source: `generator/{fname}`)"))
        cells.append(("code", flatten(GEN / fname)))
    main_src = cut_main(flatten(GEN / "main.py"))
    cells.append(("md", "## Assembling the workbook\n\n`build_case` builds one case from all modules (retrying with a "
                        "new attempt number until the variety rules hold); `run` writes the 20 sheets in order."))
    cells.append(("code", main_src))
    cells.append(("md", "## Run the generator"))
    cells.append(("code", 'run(seed=31, out=str(ROOT / "cases.xlsx"))'))
    cells.append(("md", "## Quick look at the result"))
    cells.append(("code", 'from openpyxl import load_workbook\nwb = load_workbook(ROOT / "cases.xlsx", read_only=True)\n'
                          'for ws in wb.worksheets:\n    print(f"{ws.title:16s} {ws.max_row - 1:6d} rows")'))
    (GEN / "generator.ipynb").write_text(nbf.writes(nb(cells)))


def build_validator():
    val = cut_main((VAL / "validate.py").read_text())
    val = val.replace("import argparse\n", "")
    mk = (VAL / "make_broken.py").read_text()
    mk = mk.replace('SRC = sys.argv[1] if len(sys.argv) > 1 else "cases.xlsx"', 'SRC = str(ROOT / "cases.xlsx")')
    mk = mk.replace('OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tests")',
                    'OUT = str(ROOT / "validator" / "tests")')
    report = '''import glob, io, contextlib

def run_quiet(path, partial):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = run(path, 31, partial)
    return rc, buf.getvalue().strip()

lines = ["=" * 78, "PART 1 - full validation of cases.xlsx (all 50 cases, all rules V1-V8)", "=" * 78]
rc, txt = run_quiet(str(ROOT / "cases.xlsx"), False)
lines += [txt, f"RESULT: {'PASS' if rc == 0 else 'FAIL'}"]
ok_all = rc == 0
lines += ["", "=" * 78, "PART 2 - validator tests (valid copies must PASS, broken copies must be REJECTED)", "=" * 78]
rejected = passed = 0
files = sorted(glob.glob(str(ROOT / "validator" / "tests" / "*.xlsx")))
for f in files:
    name = Path(f).name
    rc, txt = run_quiet(f, True)
    if name.startswith("broken_"):
        status = "REJECTED (as expected)" if rc != 0 else "NOT REJECTED  <-- validator bug"
        rejected += rc != 0
        ok_all &= rc != 0
    else:
        status = "PASS (as expected)" if rc == 0 else "FAILED  <-- validator bug"
        passed += rc == 0
        ok_all &= rc == 0
    lines.append(f"\\n[{name}] -> {status}")
    lines += ["   " + l for l in txt.splitlines() if l.strip() and not l.startswith("SUMMARY")]
nb_ = sum(1 for f in files if Path(f).name.startswith("broken_"))
lines += ["", f"TEST SUMMARY: {passed} valid copies passed, {rejected}/{nb_} broken copies rejected.",
          f"OVERALL: {'ALL CHECKS BEHAVED AS EXPECTED' if ok_all else 'PROBLEMS FOUND'}"]
(ROOT / "validation_report.txt").write_text("\\n".join(lines) + "\\n")
print("\\n".join(lines[-3:]))'''
    cells = [
        ("md", "# LIFELINE - Validator (group 31)\n\nRe-reads `cases.xlsx` and recomputes everything; it never uses "
               "generator code. Checks V1-V8: sheets/headers, ranges, ids and references, connectivity and waves, "
               "pattern counts/edit bounds/claims, planted objects, signature and variety rules, trap rules.\n\n"
               "Run the cells in order. Run `generator.ipynb` first so `cases.xlsx` exists."),
        ("code", SETUP),
        ("md", "## Validator code\n\n(source: `validator/validate.py`; `--partial` skips the 50-case and cross-case "
               "rules and is used only on the single-case test workbooks.)"),
        ("code", val),
        ("md", "## Validate all 50 cases"),
        ("code", 'rc = run(str(ROOT / "cases.xlsx"), seed=31)\nprint("exit code:", rc)'),
        ("md", "## Build the test workbooks (2 valid copies, each broken in many different ways)\n\n"
               "(source: `validator/make_broken.py`)"),
        ("code", mk),
        ("md", "## Check that every broken copy is rejected, and write `validation_report.txt`"),
        ("code", report),
    ]
    (VAL / "validator.ipynb").write_text(nbf.writes(nb(cells)))


if __name__ == "__main__":
    build_generator()
    build_validator()
    print("notebooks written")
