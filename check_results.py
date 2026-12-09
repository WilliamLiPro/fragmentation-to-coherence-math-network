#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Independent checks on the released artefacts.

Nothing here imports the analysis scripts: the topology is recomputed from
data/edges.csv with its own breadth-first search, and the reliability figures
are read from the JSON that coding_study/fleiss_kappa.py writes. The point is to
catch the failure mode where a script runs cleanly but the numbers in the paper
no longer follow from the released data.

Exit code 0: every check passed.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"

FAILS: list[str] = []
LINES: list[str] = []


def check(name: str, got, expected, tol=1e-3) -> None:
    ok = (abs(got - expected) <= tol) if isinstance(expected, float) else (got == expected)
    mark = "PASS" if ok else "FAIL"
    LINES.append(f"  [{mark}] {name}: {got} (expected {expected})")
    if not ok:
        FAILS.append(name)


def check_true(name: str, cond: bool, detail: str = "") -> None:
    mark = "PASS" if cond else "FAIL"
    LINES.append(f"  [{mark}] {name}{': ' + detail if detail else ''}")
    if not cond:
        FAILS.append(name)


def read_csv(name: str) -> list[dict]:
    with (DATA / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def topology(nodes: dict[str, str], edges: list[tuple[str, str]]):
    adj = {u: set() for u in nodes}
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)

    def bfs(src: str) -> dict[str, int]:
        dist = {src: 0}
        q = deque([src])
        while q:
            u = q.popleft()
            for w in adj[u]:
                if w not in dist:
                    dist[w] = dist[u] + 1
                    q.append(w)
        return dist

    all_dist = {u: bfs(u) for u in nodes}
    n = len(nodes)
    total = 0
    pairs = 0
    far6 = 0
    far10 = 0
    diameter = 0
    for u, du in all_dist.items():
        for v, d in du.items():
            if u >= v:
                continue
            total += d
            pairs += 1
            diameter = max(diameter, d)
            far6 += d >= 6
            far10 += d >= 10
    m = len(edges)
    return {
        "n": n,
        "m": m,
        "mean": total / pairs,
        "diameter": diameter,
        "share_far6": far6 / pairs,
        "n_far10": far10,
        "pairs": pairs,
        "cycle_rank": m - n + 1,
        "all_dist": all_dist,
    }


def main() -> None:
    print("== graph ==")
    pts = read_csv("knowledge_points.csv")
    edges_csv = read_csv("edges.csv")
    course = {r["id"]: r["course"] for r in pts}
    edges = [(r["source"], r["target"]) for r in edges_csv]
    cross = sum(1 for r in edges_csv if course[r["source"]] != course[r["target"]])

    check("knowledge points", len(pts), 170)
    check("edges", len(edges), 235)
    check("cross-course edges", cross, 34)
    check("cross-course share", round(cross / len(edges), 4), 0.1447, tol=1e-4)

    base = topology(course, edges)
    check("mean shortest-path length", round(base["mean"], 4), 6.3682)
    check("diameter", base["diameter"], 14)
    check("cycle rank", base["cycle_rank"], 66)
    check("share of pairs at least 6 steps", round(base["share_far6"], 3), 0.641)
    check("pairs at least 10 steps", base["n_far10"], 1295)

    print("== intervention ==")
    sel = [r for r in read_csv("candidate_links.csv") if r["selected"] == "yes"]
    check("candidate links in the pool", len(read_csv("candidate_links.csv")), 14)
    check("selected links", len(sel), 8)
    add = [(r["source"], r["target"]) for r in sel]
    after = topology(course, edges + add)
    check("edges after the eight links", after["m"], 243)
    check("mean distance after", round(after["mean"], 4), 5.7117)
    check("diameter after", after["diameter"], 12)
    check("pairs at least 10 steps after", after["n_far10"], 288)

    print("== engineering problems ==")
    dist_rows = read_csv("case_distances.csv")
    before = sum(float(r["before"]) for r in dist_rows) / len(dist_rows)
    aftr = sum(float(r["after"]) for r in dist_rows) / len(dist_rows)
    check("cases", len(dist_rows), 12)
    check("mean over cases, before", round(before, 4), 5.2275)
    check("mean over cases, after", round(aftr, 4), 3.9788)
    check("reduction (%)", round(100 * (before - aftr) / before, 1), 23.9, tol=0.05)

    print("== programme sub-graphs ==")
    subs = {r["programme"]: r for r in read_csv("programme_subgraphs.csv")}
    induced = {k: v for k, v in subs.items() if not k.startswith("All four")}
    check("induced sub-graphs", len(induced), 4)
    check("aggregate row present", len(subs) - len(induced), 1)
    shares = [float(r["cross_course_share_pct"]) for r in induced.values()]
    agg_share = float(subs["All four (aggregate)"]["cross_course_share_pct"])
    check_true("every induced share is below the aggregate",
               all(s < agg_share for s in shares),
               f"induced {min(shares):.1f}-{max(shares):.1f}% vs aggregate {agg_share:.1f}%")
    check_true("aggregate understates mean distance in at least one programme",
               max(float(r["mean_distance"]) for r in induced.values())
               > float(subs["All four (aggregate)"]["mean_distance"]),
               "Communication 6.87 / AI 6.75 vs aggregate 6.37")

    print("== reliability ==")
    kappa_path = ROOT / "coding_study" / "kappa_results.json"
    check_true("kappa_results.json exists", kappa_path.exists())
    if kappa_path.exists():
        k = json.loads(kappa_path.read_text(encoding="utf-8"))
        check("pairs coded", k["n_pairs"], 60)
        check("four-label kappa", round(k["kappa_four_label"], 3), 0.707)
        check("binary kappa", round(k["kappa_binary"], 3), 0.720)
        check("kind kappa", round(k["kappa_kind"], 3), 0.760)
        check("unanimous pairs", k["unanimous"], 42)

    print("== figures ==")
    for name in ("fig1_network.png", "fig2_cases.png"):
        p = ROOT / "figs" / name
        check_true(name, p.exists() and p.stat().st_size > 20_000,
                   f"{p.stat().st_size // 1024} kB" if p.exists() else "missing")

    print("\n".join(LINES))
    print()
    if FAILS:
        print(f"{len(FAILS)} check(s) failed: {', '.join(FAILS)}")
        sys.exit(1)
    print("All checks passed.")


if __name__ == "__main__":
    main()
