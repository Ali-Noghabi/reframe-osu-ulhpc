#!/usr/bin/env python3
"""Draw slide-sized PNGs and a two-page PDF from one or two EasyBuild summaries."""

import argparse
import csv
import math
from pathlib import Path

import cairo

PLACEMENTS = {
    'same_numa': 'Same NUMA domain',
    'cross_numa_same_socket': 'Cross-NUMA, one socket',
    'cross_socket': 'Different sockets',
    'inter_node': 'Different nodes',
}
COLORS = {'aion': '007B73', 'iris': 'BF4B22'}
INK, MUTED, GRID = '132A43', '485E72', 'D6E0E7'


def draw(ctx, data, clusters, metric):
    latency = metric == 'latency'
    title = 'MPI latency' if latency else 'MPI bandwidth'
    subtitle = '8 KiB messages   /   µs   /   lower is faster' if latency else (
        '1 MiB messages   /   MB/s   /   higher is faster')
    rows = {k[:2]: v for k, v in data.items() if k[2] == metric}
    maximum = max(r[2] for r in rows.values())
    step = math.ceil(maximum / (5 if latency else 5000)) * (1 if latency else 1000)

    def color(code):
        ctx.set_source_rgb(*(v / 255 for v in bytes.fromhex(code)))

    def text(x, y, label, size, fill=INK, bold=False, align=0):
        ctx.select_font_face('DejaVu Sans', 0, int(bold))
        ctx.set_font_size(size)
        color(fill)
        ctx.move_to(x - align * ctx.text_extents(label)[4], y)
        ctx.show_text(label)

    def line(x, y, end, bottom, fill, width=1):
        color(fill)
        ctx.set_line_width(width)
        ctx.move_to(x, y)
        ctx.line_to(end, bottom)
        ctx.stroke()

    def dot(x, y, fill):
        color(fill)
        ctx.arc(x, y, 7, 0, 2 * math.pi)
        ctx.fill()

    color('FFFFFF')
    ctx.paint()
    text(40, 37, 'ULHPC    /    OSU 7.5    /    EASYBUILD    /    FOSS 2025a', 13, MUTED, True)
    text(38, 89, title, 40, bold=True)
    text(40, 122, subtitle, 18, MUTED)
    for i, cluster in enumerate(clusters):
        x = 935 - (len(clusters) - i) * 112
        dot(x, 83, COLORS[cluster])
        text(x + 16, 90, cluster.title(), 20, bold=True)

    left, right = 320, 805
    scale = (right - left) / (5 * step)
    for i in range(6):
        x = left + i * step * scale
        line(x, 164, x, 452, GRID)
        text(x, 475, f'{i * step:,}', 15, MUTED, align=.5)
    text(921, 156, 'MEAN', 13, MUTED, True, 1)
    for i, (placement, label) in enumerate(PLACEMENTS.items()):
        center = 200 + 72 * i
        text(40, center + 6, label, 17, bold=True)
        for j, cluster in enumerate(clusters):
            y = center + (j - (len(clusters) - 1) / 2) * 28
            values = rows.get((cluster, placement))
            if values is None:
                text(left + 12, y + 5, 'Unavailable on Iris', 15, MUTED)
                continue
            mean, low, high, count = values
            fill = COLORS[cluster]
            a, b = left + low * scale, left + high * scale
            line(a, y, b, y, fill, 4)
            for x in (a, b):
                line(x, y - 6, x, y + 6, fill, 2)
            dot(left + mean * scale, y, fill)
            text(921, y + 6, f'{mean:,.2f}', 18, fill, True, 1)
    line(40, 494, 921, 494, GRID)
    counts = '   /   '.join(f'{c.title()}  n = {rows[c, "same_numa"][3]}' for c in clusters)
    text(40, 522, 'Dot = mean     |     Whiskers = minimum to maximum', 15, MUTED)
    text(921, 522, counts, 15, MUTED, True, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', nargs='+', type=Path)
    parser.add_argument('-o', '--output', type=Path, required=True)
    args = parser.parse_args()
    data = {}
    for path in args.csv:
        with path.open() as stream:
            for row in csv.DictReader(stream):
                key = row['cluster'], row['placement'], row['metric']
                if key in data:
                    parser.error('Combine repeats with summarize_easybuild.py first')
                data[key] = tuple(float(row[k]) for k in ('mean', 'min', 'max')) + (int(row['count']),)
    clusters = sorted({k[0] for k in data})
    if not clusters or not set(clusters).issubset(COLORS):
        parser.error('Expected Aion or Iris measurements')
    for cluster in clusters:
        expected = {(p, m) for p in PLACEMENTS for m in ('latency', 'bandwidth')
                    if not (cluster == 'iris' and p == 'cross_numa_same_socket')}
        actual = {(p, m) for c, p, m in data if c == cluster}
        counts = {v[3] for k, v in data.items() if k[0] == cluster}
        if actual != expected or len(counts) != 1:
            parser.error(f'{cluster} needs a full two-node run with equal sample counts')
    args.output.mkdir(parents=True, exist_ok=True)
    pdf = cairo.PDFSurface(str(args.output / 'figures.pdf'), 960, 540)
    for metric in ('latency', 'bandwidth'):
        draw(cairo.Context(pdf), data, clusters, metric)
        pdf.show_page()
        image = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1920, 1080)
        ctx = cairo.Context(image)
        ctx.scale(2, 2)
        draw(ctx, data, clusters, metric)
        image.write_to_png(str(args.output / (metric + '.png')))
    pdf.finish()


if __name__ == '__main__':
    main()
