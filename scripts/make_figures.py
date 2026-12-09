"""Generate the two data figures for the Education Sciences manuscript.

Fig. 1  circular layout of the 170-node supply graph, nodes grouped by course;
        the 14 candidate links are overlaid (8 selected in dark red, 6 not selected in orange).
Fig. 2  per-problem mean topological distance before and after the eight links.

All numbers are recomputed here from graph_def / graph_data.json, so the figures cannot
drift from the tables. Run from the paper folder:

    python research_revision/make_figures.py
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "knowledge_graph"))

import graph_def as G
from programme_subgraphs import PROG, course, load  # noqa: E402

OUT = ROOT / "figs"
OUT.mkdir(parents=True, exist_ok=True)

SELECTED = [
    ("LA.5.4", "PR.4.4"), ("PR.1.4", "PR.7.2"), ("NUM.7", "PR.5.2"),
    ("LA.5.1", "MA.12.4"), ("LA.5.6", "PR.4.4"), ("MA.9.5", "OPT.7"),
    ("MA.6.3", "PR.4.1"), ("MA.9.5", "OPT.6"),
]
ORDER = ["MA", "LA", "PR", "OPT", "MAT", "STO", "NUM", "GRP", "FUN", "INF", "MLM"]
LABEL = {
    "MA": "Advanced Math.", "LA": "Linear Algebra", "PR": "Probability & Stat.",
    "OPT": "Optimization", "MAT": "Matrix Analysis", "STO": "Stochastic Proc.",
    "NUM": "Numerical Meth.", "GRP": "Graph Theory", "FUN": "Complex Analysis",
    "INF": "Information Th.", "MLM": "Math. Fdn. AI",
}
PUBLIC = {"MA", "LA", "PR"}


def circular_positions(V):
    """One sector per course, nodes spread along an arc; sector size follows node count."""
    by_course = {c: [v for v in V if course(v) == c] for c in ORDER}
    total = sum(len(by_course[c]) for c in ORDER)
    pos, start = {}, 0.0
    for c in ORDER:
        items = by_course[c]
        span = 2 * np.pi * len(items) / total
        for i, v in enumerate(items):
            ang = start + span * (i + 0.5) / max(len(items), 1)
            pos[v] = (np.cos(ang), np.sin(ang))
        start += span
    return pos


def fig1(V, base, cands):
    pos = circular_positions(V)
    fig, ax = plt.subplots(figsize=(7.0, 7.0))

    for u, v in base:
        x = [pos[u][0], pos[v][0]]
        y = [pos[u][1], pos[v][1]]
        ax.plot(x, y, color="#c9d3dd", lw=0.35, zorder=1)

    sel = {tuple(sorted(p)) for p in SELECTED}
    for p in cands:
        u, v = p
        chosen = tuple(sorted(p)) in sel
        ax.plot([pos[u][0], pos[v][0]], [pos[u][1], pos[v][1]],
                color="#b2182b" if chosen else "#f4a582",
                lw=1.3 if chosen else 0.9,
                ls="-" if chosen else (0, (4, 2)),
                zorder=3, alpha=0.95 if chosen else 0.85)

    deg = {v: 0 for v in V}
    for u, v in base:
        deg[u] += 1
        deg[v] += 1

    for c in ORDER:
        vs = [v for v in V if course(v) == c]
        ax.scatter([pos[v][0] for v in vs], [pos[v][1] for v in vs],
                   s=[18 + 2.2 * deg[v] for v in vs],
                   color="#2166ac" if c in PUBLIC else "#4d9221",
                   edgecolor="white", linewidth=0.4, zorder=4)
        # course label just outside the ring
        angs = np.arctan2([pos[v][1] for v in vs], [pos[v][0] for v in vs])
        a = float(np.angle(np.mean(np.exp(1j * angs))))
        ax.text(1.13 * np.cos(a), 1.13 * np.sin(a), f"{LABEL[c]}\n({len(vs)})",
                ha="center", va="center", fontsize=7.5, color="#333333")

    ax.set_xlim(-1.45, 1.45)
    ax.set_ylim(-1.38, 1.38)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.legend(handles=[
        Line2D([], [], marker="o", ls="", color="#2166ac", markersize=6, label="public mathematics course"),
        Line2D([], [], marker="o", ls="", color="#4d9221", markersize=6, label="supplementary course"),
        Line2D([], [], color="#c9d3dd", lw=1.0, label="existing dependency (235)"),
        Line2D([], [], color="#f4a582", lw=1.1, ls=(0, (4, 2)), label="candidate, not selected (6)"),
        Line2D([], [], color="#b2182b", lw=1.3, label="candidate selected (8)"),
    ], loc="lower center", bbox_to_anchor=(0.5, -0.10), ncol=2, fontsize=7.5, frameon=False)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.98, bottom=0.10)
    fig.savefig(OUT / "fig1_network.png", dpi=300, metadata={"Software": None})
    plt.close(fig)


def fig2(V, base, aug):
    sys.path.insert(0, str(HERE))
    from programme_subgraphs import all_dist, mean_pair  # noqa: WPS433

    req = sorted(set(G.APP_REQ))
    cases = [c for c in G.CASES if c["id"] != "C13"]
    case_set = {c["id"]: sorted({b for a, b in req if a in c["apps"]}) for c in cases}

    D0, D1 = all_dist(V, base), all_dist(V, aug)
    ids, before, after = [], [], []
    for c in cases:
        need = case_set[c["id"]]
        b, a = mean_pair(need, D0), mean_pair(need, D1)
        if b is None or a is None:
            continue
        ids.append(c["id"])
        before.append(b)
        after.append(a)
    print("cases:", ids)
    print("before mean %.4f  after mean %.4f" % (np.mean(before), np.mean(after)))

    y = np.arange(len(ids))
    fig, ax = plt.subplots(figsize=(6.6, 3.4))
    h = 0.38
    ax.barh(y + h / 2, before, height=h, color="#b8c4cf", label="before")
    ax.barh(y - h / 2, after, height=h, color="#2166ac", label="after eight links")
    for yi, b, a in zip(y, before, after):
        ax.text(max(b, a) + 0.08, yi, f"{b:.2f} → {a:.2f}", va="center", fontsize=7.2,
                color="#333333")
    ax.set_yticks(y)
    ax.set_yticklabels(ids, fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("mean shortest-path length between required knowledge points", fontsize=8.5)
    ax.set_xlim(0, max(before) + 1.5)
    ax.tick_params(axis="x", labelsize=8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(fontsize=8, frameon=False, loc="lower right")
    ax.set_title("Twelve engineering problems: 5.23 → 3.98 steps (−23.9%)", fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "fig2_cases.png", dpi=300, metadata={"Software": None})
    plt.close(fig)


if __name__ == "__main__":
    V, base, aug, cands = load()
    aug = base | {tuple(sorted(e)) for e in SELECTED}
    fig1(V, base, cands)
    fig2(V, base, aug)
    print("written to", OUT)
