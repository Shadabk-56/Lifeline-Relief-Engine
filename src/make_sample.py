"""Extract OUR sample from the master dataset (Section 4.3: cases of a tier at positions
s mod 7, s mod 7 + 7, s mod 7 + 14, ... in master order) into a small CSV folder.
The full master CSVs are ~360 MB; every later command (tests, experiments, campaign) runs on the sample.

  python -m src.make_sample --master D:\\master --out D:\\sample
  verifies CHECKSUMS.txt first (use --skip-checksums to skip), then writes the sample folder,
  sample_manifest.txt (chosen case ids) and master_version.txt (release name + SHA-256 of cases.csv)."""
import argparse
import hashlib
import os
import sys

import pandas as pd

SEED = 31
TABLES = ['cases', 'crates', 'locations', 'roads', 'waves', 'windows', 'incidents', 'claims']
N_PER_TIER = {'S': 20, 'M': 60, 'L': 14, 'X': 12}   # first N of the sample of each tier
CHUNK = 400000


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for block in iter(lambda: fh.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def verify(master):
    path = os.path.join(master, 'CHECKSUMS.txt')
    if not os.path.exists(path):
        print('no CHECKSUMS.txt found, skipping verification')
        return True
    ok = True
    for line in open(path):
        parts = line.split()
        if len(parts) != 2:
            continue
        digest, name = parts
        good = sha256(os.path.join(master, name)) == digest
        ok &= good
        print('  %-22s %s' % (name, 'OK' if good else 'MISMATCH'))
    return ok


def sample_ids(cases, seed=SEED):
    """Per tier: rows at positions seed mod 7, +7, +14, ... of that tier in master order."""
    chosen = []
    for tier, n in N_PER_TIER.items():
        t = cases[cases['tier'] == tier]
        idx = list(range(seed % 7, len(t), 7))[:n]
        chosen += list(t.iloc[idx]['case_id'])
    # one extra case of every trap type (46..49) so that every trap is testable
    for k in (46, 47, 48, 49):
        t = cases[cases['case_no'] == k]
        if len(t) and t.iloc[0]['case_id'] not in chosen:
            chosen.append(t.iloc[0]['case_id'])
    order = {c: i for i, c in enumerate(cases['case_id'])}
    return sorted(set(chosen), key=order.get)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--master', required=True, help='folder with the master CSV files')
    ap.add_argument('--out', default='sample')
    ap.add_argument('--skip-checksums', action='store_true')
    a = ap.parse_args(argv)
    if not a.skip_checksums:
        print('verifying checksums ...')
        if not verify(a.master):
            print('CHECKSUM MISMATCH: download the master dataset again')
            return 1
    cases = pd.read_csv(os.path.join(a.master, 'cases.csv'), dtype={'case_id': str})
    ids = sample_ids(cases)
    keep = set(ids)
    os.makedirs(a.out, exist_ok=True)
    for t in TABLES:
        src, dst = os.path.join(a.master, t + '.csv'), os.path.join(a.out, t + '.csv')
        first = True
        rows = 0
        for chunk in pd.read_csv(src, dtype={'case_id': str, 'group_no': str, 'orig_case_id': str}, chunksize=CHUNK):
            part = chunk[chunk['case_id'].isin(keep)]
            rows += len(part)
            part.to_csv(dst, mode='w' if first else 'a', header=first, index=False)
            first = False
        if first:                                             # empty table: still write the header
            pd.read_csv(src, nrows=0).to_csv(dst, index=False)
        print('%-10s %8d rows' % (t, rows))
    with open(os.path.join(a.out, 'sample_manifest.txt'), 'w') as fh:
        fh.write('seed %d; positions seed mod 7 + 7j per tier; %s\n' % (SEED, N_PER_TIER))
        fh.write('\n'.join(ids) + '\n')
    readme = os.path.join(a.master, 'README.md')
    release = 'master_release_v1'
    if os.path.exists(readme):
        for line in open(readme, encoding='utf-8'):
            if 'release' in line.lower() and line.startswith('#'):
                release = line.strip('# \r\n')
                break
    with open(os.path.join(a.out, 'master_version.txt'), 'w') as fh:
        fh.write('%s\ncases.csv sha256 %s\n' % (release, sha256(os.path.join(a.master, 'cases.csv'))))
    print('sample: %d cases written to %s' % (len(ids), a.out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
