# -*- coding: utf-8 -*-
"""Recompute the headline numbers of the manuscript from the CSV files alone.

This script has no dependency on the original working tree: it reads only the files in data/,
so a reader of the deposit can check the reported values without installing anything.

Checks performed
  1. graph size, edge count, cross-course share
  2. mean distance, diameter, global efficiency, cyclomatic number
  3. per-problem mean distance before and after the eight selected links
  4. the aggregate effect of adding all fourteen candidates

Run:  python verify_from_csv.py
"""
from __future__ import annotations

import csv
import itertools
import statistics
from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"


def read(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def course(node):
    return node.split(".")[0]


def graph(edges):
    adj = {}
    for u, v in edges:
        adj.setdefault(u, set()).add(v)
        adj.setdefault(v, set()).add(u)
    return adj


def distances(nodes, edges):
    adj = graph(edges)
    out = {}
    for s in nodes:
        d, q = {s: 0}, deque([s])
        while q:
            x = q.popleft()
            for y in adj.get(x, ()):
                if y not in d:
                    d[y] = d[x] + 1
                    q.append(y)
        out[s] = d
    return out


def stats(nodes, edges):
    D = distances(nodes, edges)
    pairs = [(u, v) for u, v in itertools.combinations(sorted(nodes), 2) if v in D[u]]
    vals = [D[u][v] for u, v in pairs]
    eff = sum(1.0 / x for x in vals) / len(vals)
    cyc = len(edges) - len(nodes) + 1
    return {
        "nodes": len(nodes), "edges": len(edges),
        "cross": sum(1 for u, v in edges if course(u) != course(v)),
        "mean": statistics.mean(vals), "diameter": max(vals),
        "efficiency": eff, "cyclomatic": cyc,
        "share_ge6": sum(1 for x in vals if x >= 6) / len(vals),
        "pairs_ge10": sum(1 for x in vals if x >= 10), "pairs": len(vals),
    }


def main():
    points = [r["id"] for r in read("knowledge_points.csv")]
    edges = {(r["source"], r["target"]) for r in read("edges.csv")}
    cands = read("candidate_links.csv")
    selected = {(r["source"], r["target"]) for r in cands if r["selected"] == "yes"}
    all_cands = {(r["source"], r["target"]) for r in cands}
    demands = {}
    for r in read("case_demands.csv"):
        demands.setdefault(r["case_id"], []).append(r["required_point"])

    base = stats(points, edges)
    aug8 = stats(points, edges | selected)
    aug14 = stats(points, edges | all_cands)

    print(f"knowledge points: {len(points)}; csv edges: {len(edges)}; candidates: {len(cands)}; "
          f"selected: {len(selected)}")
    print(f"{'':22}{'nodes':>7}{'edges':>7}{'cross':>7}{'share%':>8}{'mean':>8}"
          f"{'diam':>6}{'eff':>8}{'cyc':>5}")
    for name, s in [("baseline", base), ("+8 selected", aug8), ("+14 candidates", aug14)]:
        print(f"{name:22}{s['nodes']:>7}{s['edges']:>7}{s['cross']:>7}"
              f"{100 * s['cross'] / s['edges']:>8.2f}{s['mean']:>8.4f}{s['diameter']:>6}"
              f"{s['efficiency']:>8.4f}{s['cyclomatic']:>5}")
    print(f"\npairs at least 6 steps apart: {base['share_ge6']:.1%} -> {aug8['share_ge6']:.1%}")
    print(f"pairs at least 10 steps apart: {base['pairs_ge10']} -> {aug8['pairs_ge10']} "
          f"(of {base['pairs']} pairs)")

    D0 = distances(points, edges)
    D1 = distances(points, edges | selected)
    print(f"\n{'case':6}{'n':>4}{'before':>9}{'after':>9}{'change':>9}")
    means = []
    for case, need in sorted(demands.items()):
        vals0 = [D0[u][v] for u, v in itertools.combinations(sorted(need), 2) if v in D0[u]]
        vals1 = [D1[u][v] for u, v in itertools.combinations(sorted(need), 2) if v in D1[u]]
        b, a = statistics.mean(vals0), statistics.mean(vals1)
        means.append((b, a))
        print(f"{case:6}{len(need):>4}{b:>9.3f}{a:>9.3f}{a - b:>+9.3f}")
    mb = statistics.mean(x for x, _ in means)
    ma = statistics.mean(y for _, y in means)
    print(f"\nmean of per-problem means: {mb:.4f} -> {ma:.4f} "
          f"({100 * (ma - mb) / mb:+.1f}%)")
    print("\nExpected (manuscript): 170 nodes, 235 edges, 34 cross, 14.5%, mean 6.368, "
          "diameter 14, efficiency 0.1953, cyclomatic 66; 5.2275 -> 3.9788 (-23.9%).")


if __name__ == "__main__":
    main()
