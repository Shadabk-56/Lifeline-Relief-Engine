"""Step 1a - check that the master dataset is complete and not damaged.

Usage:   python verify_data.py "D:\\5th Semester\\ALGO\\master"

CHECKSUMS.txt lists a SHA-256 value for every CSV. We recompute each value from the file and compare.
If one differs, the file is damaged or incomplete and you must download/unzip it again.
"""
import hashlib
import sys
from pathlib import Path


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            block = f.read(1024 * 1024)      # read 1 MB at a time: the files are too big to load at once
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def main():
    if len(sys.argv) != 2:
        print('Usage: python verify_data.py "path\\to\\master\\folder"')
        sys.exit(2)
    folder = Path(sys.argv[1])
    checksum_file = folder / "CHECKSUMS.txt"
    if not checksum_file.exists():
        print("CHECKSUMS.txt not found in", folder)
        sys.exit(1)
    problems = 0
    for line in checksum_file.read_text().replace("\r", "").splitlines():
        if not line.strip():
            continue
        expected, name = line.split(None, 1)
        name = name.strip()
        path = folder / name
        if not path.exists():
            print(f"MISSING   {name}")
            problems += 1
        elif sha256_of(path) == expected:
            print(f"OK        {name}")
        else:
            print(f"DAMAGED   {name}")
            problems += 1
    print()
    print("Dataset is complete (master_release_v1)." if problems == 0 else f"{problems} problem(s) found.")
    sys.exit(0 if problems == 0 else 1)


if __name__ == "__main__":
    main()
