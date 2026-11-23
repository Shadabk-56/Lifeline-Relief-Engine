"""Step 1b - find OUR group's sample of cases, using the rule of the project statement (Section 4.3).

Rule: for a tier, list the cases of that tier in master order (the order of rows in cases.csv).
Our sample takes the cases at positions s mod 7, s mod 7 + 7, s mod 7 + 14, ... where s is the group seed.

Usage:   python sample_cases.py "D:\\5th Semester\\ALGO\\master" 31
It prints the sample and also writes it to results/sample_ids.txt
"""
import csv
import sys
from pathlib import Path


def main():
    if len(sys.argv) != 3:
        print('Usage: python sample_cases.py "path\\to\\master\\folder" 31')
        sys.exit(2)
    folder, seed = Path(sys.argv[1]), int(sys.argv[2])
    start = seed % 7                                  # for seed 31 this is 3
    by_tier = {"S": [], "M": [], "L": [], "X": []}
    with open(folder / "cases.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            by_tier[row["tier"]].append(row["case_id"])
    lines = [f"seed s = {seed}, s mod 7 = {start}  (positions {start}, {start + 7}, {start + 14}, ...)"]
    for tier in ("S", "M", "L", "X"):
        ids = by_tier[tier]
        sample = ids[start::7]                        # Python slice: start, start+7, start+14, ...
        lines.append(f"tier {tier}: {len(ids)} cases in the master, {len(sample)} in our sample")
        lines.append("   first 10: " + ", ".join(sample[:10]))
    text = "\n".join(lines)
    print(text)
    Path("results").mkdir(exist_ok=True)
    Path("results/sample_ids.txt").write_text(text + "\n")


if __name__ == "__main__":
    main()
