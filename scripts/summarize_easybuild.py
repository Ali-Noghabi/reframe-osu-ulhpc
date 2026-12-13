#!/usr/bin/env python3
"""Summarize successful EasyBuild measurements from ReFrame 4.x JSON reports."""

import argparse
import csv
import json
import statistics
import sys
from collections import defaultdict


def measurements(report):
    for case in report['runs'][-1]['testcases']:
        if not case['name'].startswith('osu_easybuild_'):
            continue
        if case['result'] != 'pass':
            print(case['result'], case['name'], file=sys.stderr)
            continue

        # Older reports used separate inter-node test classes.
        placement = case.get('placement', 'inter_node')
        for key, values in case['perfvalues'].items():
            metric = key.split(':')[-1]
            yield (case['system'], placement, metric, values[4]), values[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reports', nargs='+', type=argparse.FileType('r'))
    args = parser.parse_args()
    samples = defaultdict(list)
    sessions = set()
    for stream in args.reports:
        report = json.load(stream)
        session = report['session_info']['uuid']
        if session in sessions:
            parser.error('duplicate ReFrame session in ' + stream.name)
        sessions.add(session)
        for key, value in measurements(report):
            samples[key].append(value)

    if not samples:
        parser.error('no successful EasyBuild measurements')
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['cluster', 'placement', 'metric', 'unit', 'count',
                     'mean', 'min', 'max'])
    for key, values in sorted(samples.items()):
        writer.writerow([*key, len(values), round(statistics.mean(values), 2),
                         min(values), max(values)])


if __name__ == '__main__':
    main()
