#!/usr/bin/python3
"""Select a completed EasyBuild job for the figures in results/."""

import argparse
import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

from summarize_easybuild import measurements

ROOT = Path(__file__).resolve().parents[1]


def charts(folder, *files):
    subprocess.run([sys.executable, str(ROOT / 'scripts/charts.py'),
                    '-o', str(folder), *map(str, files)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cluster', choices=['aion', 'iris'])
    parser.add_argument('job', type=int)
    args = parser.parse_args()
    run = ROOT / 'runs' / args.cluster / str(args.job)
    summary = run / 'summary.csv'
    if not summary.is_file():
        parser.error(f'No completed summary in {run}. Check {run}.log')
    with summary.open() as stream:
        rows = list(csv.DictReader(stream))
    if not rows or any(r['cluster'] != args.cluster or int(r['count']) < 3 for r in rows):
        parser.error('Select a full run with at least three repeats per case')

    report = json.loads((run / 'report/run-report-0.json').read_text())
    session = report['session_info']
    if session['num_failures'] or session['num_aborted']:
        parser.error('The job had failed or aborted tests')

    # Render locally first. An incomplete placement matrix fails here.
    charts(run, summary)
    with (run / 'samples.csv').open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['job', 'started', 'cluster', 'placement', 'metric', 'unit', 'value'])
        for key, value in measurements(report):
            writer.writerow([args.job, session['time_start'], *key, value])

    results = ROOT / 'results'
    selected = results / args.cluster
    selected.mkdir(parents=True, exist_ok=True)
    for name in ('summary.csv', 'samples.csv', 'latency.png', 'bandwidth.png', 'figures.pdf'):
        shutil.copyfile(run / name, selected / name)
    print(f'Selected {args.cluster} job {args.job} in {selected}')
    both = [results / cluster / 'summary.csv' for cluster in ('aion', 'iris')]
    if all(path.is_file() for path in both):
        charts(results / 'comparison', *both)
        print(f'Comparison charts saved in {results / "comparison"}')


if __name__ == '__main__':
    main()
