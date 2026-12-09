# -*- coding: utf-8 -*-
"""Export every number used in the manuscript to plain CSV, and draw the reliability sample.

Outputs (all inside this folder):

    data/knowledge_points.csv     one row per knowledge point
    data/edges.csv                coded dependency edges of the 170-node graph
    data/candidate_links.csv      the fourteen candidate links, selection order, marginal gain
    data/case_demands.csv         the twelve engineering problems and their required points
    data/case_distances.csv       per-problem mean distance before/after the eight links
    data/programme_matrix.csv     which programme takes which course
    data/programme_subgraphs.csv  programme-level topology
    coding_study/sample_pairs.csv sixty pairs for the inter-coder reliability study (labels blank)

Run:  python export_data.py
"""
from __future__ import annotations

import csv
import itertools
import json
import os
import random
import statistics
import sys
from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                      # <repo>/scripts/.. == <repo>/
KG = ROOT / "knowledge_graph"
sys.path.insert(0, str(KG))

import graph_def as G  # noqa: E402

DATA = ROOT / "data"
COD = ROOT / "coding_study"
DATA.mkdir(exist_ok=True)
COD.mkdir(exist_ok=True)

PUBLIC = {"MA", "LA", "PR"}
PROG = {
    "Communication Engineering": {"FUN", "OPT", "MAT", "STO", "INF"},
    "Network Engineering": {"FUN", "OPT", "GRP", "STO", "NUM"},
    "Artificial Intelligence": {"OPT", "MAT", "MLM", "STO"},
    "Data Science": {"OPT", "MAT", "NUM", "STO"},
}
PROG_CN = {"通信工程": "Communication Engineering", "网络工程": "Network Engineering",
           "人工智能": "Artificial Intelligence", "数据科学": "Data Science"}
SELECTED = [
    ("LA.5.4", "PR.4.4"), ("PR.1.4", "PR.7.2"), ("NUM.7", "PR.5.2"),
    ("LA.5.1", "MA.12.4"), ("LA.5.6", "PR.4.4"), ("MA.9.5", "OPT.7"),
    ("MA.6.3", "PR.4.1"), ("MA.9.5", "OPT.6"),
]
COURSE = {
    "MA": "Advanced Mathematics", "LA": "Linear Algebra", "PR": "Probability and Statistics",
    "FUN": "Complex Analysis", "OPT": "Optimization Methods",
    "MAT": "Matrix Analysis and Applications", "STO": "Stochastic Processes",
    "NUM": "Numerical Methods", "GRP": "Graph Theory and Network Optimization",
    "INF": "Information Theory", "MLM": "Mathematical Foundations of Artificial Intelligence",
}
SEMESTER = {"MA": "1-2", "LA": "1", "PR": "4", "FUN": "3", "OPT": "3, 5, 7", "MAT": "3",
            "STO": "1-8", "NUM": "4, 6", "GRP": "3, 5, 7", "INF": "6", "MLM": "5, 7"}


def edge(a, b):
    return tuple(sorted((a, b)))


def course(n):
    return n.split(".")[0]


def load():
    old = json.loads((KG / "graph_data.json").read_text(encoding="utf-8"))
    meta = {n["id"]: n for n in old["nodes"]}
    V = sorted(n["id"] for n in old["nodes"] if not n["id"].startswith("APP."))
    vend = set(V)

    def edges(pairs):
        return {edge(a, b) for a, b in pairs if a in vend and b in vend and a != b}

    base = edges(G.MA_PRE + G.LA_PRE + G.PR_PRE + G.GAP_BASE + G.GAP_PRE)
    raw_cross = edges([(a, b) for a, b, _, _ in G.CROSS_EDGES])
    # The definitional pair MA.12.2--FUN.3 stays in the pool: it is the fourteenth candidate,
    # it is never selected, and Section 3.7 reports that removing it changes nothing.
    cands = sorted(raw_cross - base)
    return V, meta, base, cands


def all_dist(vertices, es):
    adj = {v: [] for v in vertices}
    for u, v in es:
        if u in adj and v in adj:
            adj[u].append(v)
            adj[v].append(u)
    out = {}
    for s in vertices:
        d, q = {s: 0}, deque([s])
        while q:
            x = q.popleft()
            for y in adj[x]:
                if y not in d:
                    d[y] = d[x] + 1
                    q.append(y)
        out[s] = d
    return out


def mean_pair(ids, D):
    ps = [D[u][v] for u, v in itertools.combinations(sorted(ids), 2) if v in D[u]]
    return statistics.mean(ps) if ps else None


def write_csv(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"  {path.name}: {len(rows)} rows")


def write_csv_safe(path, header, rows):
    """Write via a temp file, then replace. If the target is open in Excel the replace fails,
    so fall back to a sibling name instead of dying halfway through the export."""
    tmp = path.with_name("_" + path.name + ".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    try:
        os.replace(tmp, path)
        print(f"  {path.name}: {len(rows)} rows")
        return path
    except PermissionError:
        alt = path.with_name(path.stem + "_v2" + path.suffix)
        os.replace(tmp, alt)
        print(f"  !! {path.name} is locked (close it in Excel); wrote {alt.name} instead")
        return alt


def main():
    V, meta, base, cands = load()
    case_list = [c for c in G.CASES if c["id"] != "C13"]
    req = sorted(set(G.APP_REQ))
    case_set = {c["id"]: sorted({b for a, b in req if a in c["apps"]}) for c in case_list}
    aug8 = base | {edge(u, v) for u, v in SELECTED}

    print("exporting data ...")
    write_csv(DATA / "knowledge_points.csv",
              ["id", "course", "course_name", "semester", "name", "kind"],
              [[v, course(v), COURSE[course(v)], SEMESTER[course(v)],
                meta[v]["name"], meta[v].get("kind", "")] for v in V])

    write_csv(DATA / "edges.csv", ["source", "target", "kind"],
              [[u, v, "cross-course" if course(u) != course(v) else "course-internal"]
               for u, v in sorted(base) if u in metadata_guard(V)])

    # candidate links with greedy order and marginal contribution
    D0 = all_dist(V, base)

    def J(es):
        D = all_dist(V, es)
        vals = [mean_pair(case_set[c["id"]], D) for c in case_list]
        vals = [x for x in vals if x is not None]
        return statistics.mean(vals)

    chosen, cur, order = [], J(base), []
    for step in range(1, 9):
        best, best_es = None, None
        for c in cands:
            if c in chosen:
                continue
            es = base | set(chosen) | {c}
            val = J(es)
            if best is None or val < best:
                best, best_es = val, c
        chosen.append(best_es)
        order.append((best_es, step, cur - best))
        cur = best

    # Table 6 reports leave-one-out contributions of the final set; these are a different
    # quantity from the per-step gains along the greedy path.
    j_final = J(aug8)
    loo = {e: J(aug8 - {e}) - j_final for e in aug8}

    rank = {edge(*e): st for e, st, _m in order}
    rows = []
    for c in cands:
        st = rank.get(c, "")
        m = loo.get(c)
        note = "definitional, never selected" if c == edge("MA.12.2", "FUN.3") else ""
        rows.append([c[0], c[1], "yes" if c in {edge(*q) for q in SELECTED} else "no",
                     st, f"{m:.4f}" if m is not None else "", note])
    rows.sort(key=lambda r: (r[3] == "", r[3]))
    write_csv(DATA / "candidate_links.csv",
              ["source", "target", "selected", "selection_step", "loo_gain", "note"], rows)

    # case demands and distances
    Dr, Da = all_dist(V, base), all_dist(V, aug8)
    demand_rows, dist_rows = [], []
    for c in case_list:
        need = case_set[c["id"]]
        for n in need:
            demand_rows.append([c["id"], c["name"], PROG_CN.get(c["prof"], c["prof"]), n,
                                COURSE[course(n)]])
        b, a = mean_pair(need, Dr), mean_pair(need, Da)
        dist_rows.append([c["id"], c["name"], c["prof"], len(need),
                          f"{b:.3f}" if b else "", f"{a:.3f}" if a else "",
                          f"{a - b:.3f}" if (a and b) else ""])
    write_csv(DATA / "case_demands.csv",
              ["case_id", "case_name", "programme", "required_point", "course"], demand_rows)
    write_csv(DATA / "case_distances.csv",
              ["case_id", "case_name", "programme", "n_required", "before", "after", "change"],
              dist_rows)

    # programme-by-course matrix
    courses = ["MA", "LA", "PR", "FUN", "OPT", "MAT", "STO", "NUM", "GRP", "INF", "MLM"]
    mat = []
    for c in courses:
        row = [c, COURSE[c], SEMESTER[c]]
        for p in PROG:
            row.append("yes" if c in PUBLIC | PROG[p] else "")
        mat.append(row)
    write_csv(DATA / "programme_matrix.csv",
              ["course", "course_name", "semester"] + list(PROG), mat)

    # programme sub-graph topology
    rows = []
    for p, extra in PROG.items():
        vs = [v for v in V if course(v) in PUBLIC | extra]
        eb = {e for e in base if e[0] in set(vs) and e[1] in set(vs)}
        D = all_dist(sorted(vs), eb)
        pairs = [(u, v) for u, v in itertools.combinations(sorted(vs), 2) if v in D[u]]
        mean = statistics.mean(D[u][v] for u, v in pairs)
        diam = max(D[u][v] for u, v in pairs)
        cross = sum(1 for u, v in eb if course(u) != course(v))
        rows.append([p, len(vs), len(eb), cross, f"{cross / len(eb) * 100:.1f}", f"{mean:.3f}", diam])
    vs = V
    D = all_dist(vs, base)
    pairs = [(u, v) for u, v in itertools.combinations(vs, 2) if v in D[u]]
    cross = sum(1 for u, v in base if course(u) != course(v))
    rows.append(["All four (aggregate)", len(vs), len(base), cross,
                 f"{cross / len(base) * 100:.1f}",
                 f"{statistics.mean(D[u][v] for u, v in pairs):.3f}",
                 max(D[u][v] for u, v in pairs)])
    write_csv(DATA / "programme_subgraphs.csv",
              ["programme", "nodes", "edges", "cross_course_edges",
               "cross_course_share_pct", "mean_distance", "diameter"], rows)

    # ---- reliability sample
    # The coding rule being tested is "does a connection of this kind exist between these two
    # knowledge points?", so the sample must contain pairs that CAN carry a non-trivial label.
    # A sample drawn from all 14,365 node pairs would be 98% non-edges, every rater would write
    # no-relation, raw agreement would look excellent and kappa would carry no information.
    # Frames are therefore conditioned on what the graph currently asserts, and raters are blind
    # to the frame: sample_pairs.csv carries no frame column, sample_frames.csv keeps it.
    print("drawing the reliability sample ...")
    # Seven worked examples are used to align the raters before they code (training_examples.md).
    # They must never appear in the reliability sample itself, otherwise the kappa is contaminated
    # by pairs whose labels were agreed collectively.
    TRAINING = {edge(u, v) for u, v in [
        ("LA.5.1", "MA.12.4"), ("MA.6.3", "PR.4.1"), ("NUM.7", "PR.5.2"),
        ("MA.2.1", "LA.2.2"), ("LA.3.3", "PR.9.3"), ("MAT.5", "STO.6"),
        ("MA.9.5", "OPT.7"),
    ]}
    D0_full = all_dist(V, base)
    rng = random.Random(20261209)
    existing = sorted(e for e in base if e not in TRAINING)
    frames = {
        "existing_cross": [(u, v) for u, v in existing if course(u) != course(v)],
        "existing_internal": [(u, v) for u, v in existing if course(u) == course(v)],
        "candidate_link": sorted(e for e in cands if e not in TRAINING),
        "near_miss": [(u, v) for u, v in itertools.combinations(V, 2)
                      if edge(u, v) not in base and edge(u, v) not in set(cands)
                      and edge(u, v) not in TRAINING
                      and course(u) != course(v) and D0_full[u].get(v, 99) <= 2],
        "random_non_edge": [(u, v) for u, v in itertools.combinations(V, 2)
                            if edge(u, v) not in base and edge(u, v) not in set(cands)
                            and edge(u, v) not in TRAINING],
    }
    quota = {"existing_cross": 16, "existing_internal": 14, "candidate_link": 8,
             "near_miss": 14, "random_non_edge": 8}
    sample, frames_of = [], {}
    for k, q in quota.items():
        pool = frames[k][:]
        rng.shuffle(pool)
        if len(pool) < q:
            raise SystemExit(f"frame {k} has only {len(pool)} pairs, quota is {q}")
        for a, b in pool[:q]:
            key = edge(a, b)
            if key in frames_of:
                continue
            frames_of[key] = k
            sample.append((a, b))
    if len(sample) != 60:
        raise SystemExit(f"sample has {len(sample)} pairs, expected 60 (overlaps between frames)")
    sample.sort()

    write_csv_safe(COD / "sample_pairs_template.csv",
                   ["pair_id", "node_a", "node_b", "course_a", "course_b",
                    "coder_1", "coder_2", "coder_3"],
                   [[i + 1, a, b, COURSE[course(a)], COURSE[course(b)], "", "", ""]
                    for i, (a, b) in enumerate(sample)])
    write_csv_safe(COD / "sample_frames.csv",
                   ["pair_id", "node_a", "node_b", "frame"],
                   [[i + 1, a, b, frames_of[edge(a, b)]] for i, (a, b) in enumerate(sample)])

    json.dump({"n_pairs": len(sample), "seed": 20261209,
               "labels": ["prerequisite", "same-structure", "tool-application", "no-relation"],
               "frames": quota,
               "blinding": "raters see pair_id, both knowledge points and their courses only",
               "note": "frames are conditioned on the current graph so that non-trivial labels can occur"},
              (COD / "sample_meta.json").open("w", encoding="utf-8"), indent=2)


def metadata_guard(V):
    return set(V)


if __name__ == "__main__":
    main()
