#!/usr/bin/env python3
"""Turn several ReFrame JSON reports into ready-to-paste REFERENCES entries.

Usage (run in the folder that holds the reports):

    python3 references_creator.py                        # reads report_*.json
    python3 references_creator.py 'report_AION_*.json'   # explicit pattern

Reports are written by:  reframe -c test_AION.py -r --exec-policy=serial --report-file=report_AION_<N>.json

For every (benchmark, placement) it prints   mean, bounds   and the number of
runs n. The bounds are one-sided because only one direction is a regression:
    latency    -> (mean, None, tol)   fails only if latency rises by > tol
    bandwidth  -> (mean, -tol, None)  fails only if bandwidth drops by > tol
tol = max(10 %, 2 x half-range of the runs / mean), so a noisy test gets a
wider band and a quiet one never gets less than 10 %.

"""
import glob
import json
import statistics as st
import sys
from collections import defaultdict

pattern = sys.argv[1] if len(sys.argv) > 1 else 'report_*.json'
files = sorted(glob.glob(pattern))
print(f'# pattern {pattern!r}: {len(files)} file(s) found')

data = defaultdict(list)
nodes = set()
for fn in files:
    with open(fn) as f:
        report = json.load(f)
    for run in report.get('runs', []):
        for tc in run.get('testcases', []):
            perf = tc.get('perfvalues') or {}
            if not perf or tc.get('result') != 'pass':
                continue
            name = tc.get('display_name') or tc.get('name', '')
            if '%placement=' not in name:
                continue
            placement = name.split('%placement=')[1].split()[0]
            nodes.add(str(tc.get('job_nodelist')))
            for key, entry in perf.items():
                metric = key.split(':')[-1]          # "latency" / "bandwidth"
                bench = 'osu_latency' if metric == 'latency' else 'osu_bw'
                data[(bench, placement)].append(float(entry[0]))

if not data:
    sys.exit('# No performance values found (wrong pattern, failed runs, or a different report layout).')

print('# nodes used:', ', '.join(sorted(nodes)))
for (bench, placement), vals in sorted(data.items()):
    mean = st.mean(vals)
    spread = (max(vals) - min(vals)) / 2 / mean      # half-range, fraction
    tol = max(0.10, round(2 * spread, 2))
    bounds = f'None, {tol}' if bench == 'osu_latency' else f'-{tol}, None'
    print(f"    ('{bench}', '{placement}'): ({mean:.2f}, {bounds}),"
          f"   # n={len(vals)}")
