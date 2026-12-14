"""Figures for the case-3 (existing module) report section.
Data: ReFrame runs on 2026-12-10 (6 runs per test; Aion same_numa bandwidth: 16 runs)."""
import statistics as st
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

C_AION, C_IRIS = "#257de0", "#f47230"
TXT, TXT2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                     "axes.edgecolor": "#bdbdbd", "axes.labelcolor": TXT,
                     "xtick.color": TXT2, "ytick.color": TXT2})

PL = ["same_l3", "same_numa", "diff_numa_same_socket", "diff_socket", "diff_node"]
LABEL = {"same_l3": "Same L3\ncache", "same_numa": "Same NUMA,\nother L3*",
         "diff_numa_same_socket": "Other NUMA,\nsame socket", "diff_socket": "Other\nsocket",
         "diff_node": "Other\nnode"}
lat = {
 "aion": {"same_l3":[0.59,0.59,0.57,0.60,0.58,0.58], "same_numa":[2.26,2.24,2.24,2.27,2.25,2.25],
          "diff_numa_same_socket":[2.32,2.33,2.32,2.32,2.32,2.33], "diff_socket":[3.77,3.77,3.77,3.80,3.77,3.78],
          "diff_node":[4.27,3.87,4.26,3.89,3.88,4.28]},
 "iris": {"same_numa":[1.97,1.96,1.94,1.94,1.91,1.96], "diff_socket":[3.79,3.84,3.82,3.88,3.82,3.83],
          "diff_node":[4.36,4.36,4.33,4.32,4.40,4.34]}}
bw = {
 "aion": {"same_l3":[14960.22,15065.3,14682.68,14895.31,14742.41,14639.04],
          "same_numa":[11770.37,11765.64,11729.98,11710.84,11699.26,10464.14,
                       11720.92,11701.57,11732.04,11029.11,11218.9,11772.43,11728.32,10768.61,13610.44,11670.41],
          "diff_numa_same_socket":[12108.96,12064.56,11818.5,12074.0,12050.33,12025.96],
          "diff_socket":[9428.52,9408.42,9507.94,9488.85,9412.84,9438.96],
          "diff_node":[12328.59,12328.48,12326.1,12328.79,12328.76,12328.5]},
 "iris": {"same_numa":[20287.85,20582.0,20084.34,19875.83,20166.35,19296.5],
          "diff_socket":[19869.75,19943.64,20033.21,19952.95,19297.19,19760.69],
          "diff_node":[12116.45,12117.88,12118.44,12116.07,12110.9,12115.38]}}

def bars(data, ylabel, title, fname, fmt, note):
    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=200)
    x = range(len(PL)); w = 0.36
    for i, (cl, col, name) in enumerate([("aion", C_AION, "Aion (AMD EPYC)"), ("iris", C_IRIS, "Iris (Intel Skylake)")]):
        off = -w/2 - 0.01 if i == 0 else w/2 + 0.01
        for j, p in enumerate(PL):
            xp = j + off
            if p not in data[cl]:
                ax.text(xp, 0, "n/a", ha="center", va="bottom", color=TXT2, fontsize=8)
                continue
            v = data[cl][p]; m = st.median(v)
            ax.bar(xp, m, w, color=col, label=name if j == 3 else None, zorder=2)
            ax.errorbar(xp, m, yerr=[[m-min(v)], [max(v)-m]], fmt="none", ecolor=TXT, elinewidth=1, capsize=3, zorder=3)
            ax.text(xp, max(v), fmt(m), ha="center", va="bottom", fontsize=8, color=TXT)
    ax.set_xticks(list(x)); ax.set_xticklabels([LABEL[p] for p in PL], fontsize=9, color=TXT)
    ax.set_ylabel(ylabel); ax.set_title(title, loc="left", fontsize=11, color=TXT, pad=10)
    ax.grid(axis="y", color=GRID, zorder=0); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    ax.set_ylim(0, ax.get_ylim()[1]*1.08)
    fig.text(0.01, 0.01, note, fontsize=7.5, color=TXT2, ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.savefig(f"figures/{fname}"); plt.close(fig)

note_tail = ("\n* On Iris one L3 cache serves the whole socket, so 'same NUMA' is also 'same L3'. "
        "n/a = placement does not exist on Iris.")
note_lat = "Bar = median of 6 ReFrame runs; whiskers = min-max. 2026-12-10, OSU 7.5 existing module." + note_tail
note_bw = ("Bar = median of 6 ReFrame runs (Aion same NUMA: 16 runs); whiskers = min-max. 2026-12-10, "
           "OSU 7.5 existing module.") + note_tail
bars(lat, "Latency (µs), lower is better", "osu_latency, 8192 bytes, by process placement",
     "fig1_latency_by_placement.png", lambda m: f"{m:.2f}", note_lat)
bars(bw, "Bandwidth (MB/s), higher is better", "osu_bw, 1 MiB messages, by process placement",
     "fig2_bandwidth_by_placement.png", lambda m: f"{m:,.0f}", note_bw)

# Fig 3: run-to-run spread relative to the reference (median), with the tolerance limits
rows = []
for cl in ("aion", "iris"):
    for p in PL:
        if p in lat[cl]: rows.append((cl, "lat", p, lat[cl][p]))
for cl in ("aion", "iris"):
    for p in PL:
        if p in bw[cl]: rows.append((cl, "bw", p, bw[cl][p]))
short = {"same_l3":"same L3", "same_numa":"same NUMA", "diff_numa_same_socket":"other NUMA",
         "diff_socket":"other socket", "diff_node":"other node"}
fig, ax = plt.subplots(figsize=(7.2, 5.6), dpi=200)
ylabels = []
for i, (cl, kind, p, v) in enumerate(rows):
    y = len(rows) - 1 - i
    m = st.median(v); dev = [100*(a-m)/m for a in v]
    col = C_AION if cl == "aion" else C_IRIS
    ax.scatter(dev, [y]*len(dev), s=22, color=col, edgecolor="white", linewidth=0.8, zorder=3)
    # tolerance: latency fails above +10 %, bandwidth fails below -10 % (-15 % for Aion same_numa)
    if kind == "lat": lim = 10
    else: lim = -15 if (cl == "aion" and p == "same_numa") else -10
    ax.plot([lim, lim], [y-0.38, y+0.38], color="#ec4647", lw=2, zorder=2)
    ylabels.append((y, f"{cl.capitalize()} · {'latency' if kind=='lat' else 'bandwidth'} · {short[p]}"))
ax.set_yticks([y for y, _ in ylabels]); ax.set_yticklabels([l for _, l in ylabels], fontsize=8.5, color=TXT)
ax.axvline(0, color="#9c9c9c", lw=1, zorder=1)
ax.set_xlim(-18, 18)
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:+.0f}%"))
ax.set_xlabel("Deviation of each run from the reference (median)")
ax.set_title("Run-to-run spread of every test vs. its failure limit", loc="left", fontsize=11, color=TXT, pad=10)
ax.grid(axis="x", color=GRID, zorder=0)
for s in ("top", "right"): ax.spines[s].set_visible(False)
from matplotlib.lines import Line2D
ax.legend(handles=[Line2D([], [], marker="o", ls="", color=C_AION, label="Aion run"),
                   Line2D([], [], marker="o", ls="", color=C_IRIS, label="Iris run"),
                   Line2D([], [], color="#ec4647", lw=2, label="Failure limit (test fails beyond it)")],
          frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.45, -0.1), ncol=3)
fig.text(0.01, 0.01, "Latency fails above +10%; bandwidth fails below -10% (Aion same-NUMA bandwidth: -15%, see text). "
         "6 runs per test (Aion same-NUMA bandwidth: 16 runs). ReFrame, 2026-12-10.",
         fontsize=7, color=TXT2, ha="left", va="bottom", wrap=True)
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig("figures/fig3_run_to_run_spread.png"); plt.close(fig)
print("done")
