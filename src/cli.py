"""Command-line interface.
  python -m src.cli campaign --data cases.xlsx --cases 31-04 31-23 31-41 31-47
  python -m src.cli list --data cases.xlsx"""
import argparse
import os
import sys

from .data_loader import Dataset, default_source
from . import campaign



def auto_cases(ds):
    """Five cases: a tier-S landslide case (story 5: a target gets cut off), a tier-M case,
    a tier-L case and two trap cases (47 best-looking-crate, 48 shortest-looks-cheapest)."""
    df = ds.cases_df
    picks = []
    def first(mask):
        sel = df[mask]
        return sel.index[0] if len(sel) else None
    for mask in ((df['tier'] == 'S') & (df['scenario'] == 5), df['tier'] == 'M', df['tier'] == 'L',
                 df['case_no'] == 47, df['case_no'] == 48):
        c = first(mask)
        if c is not None and c not in picks:
            picks.append(c)
    return picks


def main(argv=None):
    ap = argparse.ArgumentParser(prog='lifeline')
    ap.add_argument('command', choices=['campaign', 'list'])
    ap.add_argument('--data', default=default_source(), help='data/sample (default), cases.xlsx or a folder of master CSV files')
    ap.add_argument('--cases', nargs='*', default=None, help='case ids; default: five cases chosen automatically')
    ap.add_argument('--out', default='results', help='folder for the campaign text files')
    a = ap.parse_args(argv)
    ds = Dataset(a.data)
    if a.command == 'list':
        print(ds.cases_df[['case_id', 'tier', 'scenario', 'capacity']].to_string(index=False))
        return 0
    os.makedirs(a.out, exist_ok=True)
    for cid in (a.cases or auto_cases(ds)):
        case = ds.case(cid)
        days = campaign.play_campaign(case)
        text = campaign.format_campaign(case, days)
        print(text)
        with open(os.path.join(a.out, 'campaign_%s.txt' % cid), 'w') as fh:
            fh.write(text + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
