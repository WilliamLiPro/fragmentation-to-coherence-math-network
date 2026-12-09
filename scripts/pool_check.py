"""候选池口径核对：

论文（表4）列 14 条候选（22 对 - 8 对已有先修边），穷举规模应为 C(14,8)=3003。
此前 results_tables.py / exhaustive_check.py 额外剔除了 MA.12.2-FUN.3，得 13 条、C(13,8)=1287。

本脚本在同一目标函数下比较两种候选池，并检验论文式(3)的"求和"口径是否与论文表3的数值自洽。
"""
from __future__ import annotations

import itertools
import json
import statistics
import sys
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KG = ROOT / "knowledge_graph"
sys.path.insert(0, str(KG))
import graph_def as G  # noqa: E402


def edge(a, b):
    return tuple(sorted((a, b)))


old = json.loads((KG / "graph_data.json").read_text(encoding="utf-8"))
V = sorted(n["id"] for n in old["nodes"] if not n["id"].startswith("APP."))
vend = set(V)


def edges(pairs):
    return {edge(a, b) for a, b in pairs if a in vend and b in vend and a != b}


base = edges(G.MA_PRE + G.LA_PRE + G.PR_PRE + G.GAP_BASE + G.GAP_PRE)
raw_cross = {edge(a, b) for a, b, _, _ in G.CROSS_EDGES if a in vend and b in vend and a != b}
pool_full = sorted(raw_cross - base)                      # 论文口径
pool_pruned = sorted(set(pool_full) - {edge("MA.12.2", "FUN.3")})

cases = [c for c in G.CASES if c["id"] != "C13"]
req = sorted(set(G.APP_REQ))
need_sets = [sorted({b for a, b in req if a in c["apps"]}) for c in cases]


def all_dist(sources, es):
    adj = {v: [] for v in V}
    for u, v in es:
        adj[u].append(v)
        adj[v].append(u)
    out = {}
    for s in sources:
        d = {s: 0}
        q = deque([s])
        while q:
            x = q.popleft()
            for y in adj[x]:
                if y not in d:
                    d[y] = d[x] + 1
                    q.append(y)
        out[s] = d
    return out


def per_case_sums_and_means(es):
    src = sorted({v for s in need_sets for v in s})
    D = all_dist(src, es)
    sums, means = [], []
    for s in need_sets:
        ps = [D[u].get(v) for u, v in itertools.combinations(sorted(s), 2)]
        ps = [p for p in ps if p is not None]
        sums.append(sum(ps))
        means.append(statistics.mean(ps) if ps else 0.0)
    return sums, means


def obj(es, mode):
    sums, means = per_case_sums_and_means(es)
    return statistics.mean(sums if mode == "sum" else means)


def greedy(pool, es0, mode, k=8):
    es, chosen = set(es0), []
    for _ in range(k):
        best, best_o = None, None
        for e in pool:
            if e in es:
                continue
            o = obj(es | {e}, mode)
            if best_o is None or o < best_o - 1e-12:
                best, best_o = e, o
        if best is None:
            break
        es |= {best}
        chosen.append(best)
    return chosen


print("pool sizes: full=%d  pruned=%d" % (len(pool_full), len(pool_pruned)))
print("baseline mean-of-means = %.4f" % obj(base, "mean"))
print("baseline mean-of-sums  = %.2f" % obj(base, "sum"))

for name, pool in (("full14", pool_full), ("pruned13", pool_pruned)):
    g = greedy(pool, base, "mean", 8)
    print("\n[%s] greedy(mean) = %s   J=%.4f" % (name, ["%s-%s" % e for e in g], obj(base | set(g), "mean")))
    n = 0
    best_o, best_sets = None, []
    for sub in itertools.combinations(pool, 8):
        n += 1
        o = obj(base | set(sub), "mean")
        if best_o is None or o < best_o - 1e-12:
            best_o, best_sets = o, [sub]
        elif abs(o - best_o) <= 1e-12:
            best_sets.append(sub)
    ok = any(set(s) == set(g) for s in best_sets)
    print("   enumerated C(%d,8)=%d ; optimal J=%.4f ; greedy optimal=%s ; n_opt=%d"
          % (len(pool), n, best_o, ok, len(best_sets)))

# 论文式(3)口径：按案例"求和"再平均
g_sum = greedy(pool_full, base, "sum", 8)
print("\n[sanity] greedy(sum objective, pool14) = %s" % ["%s-%s" % e for e in g_sum])
print("[sanity] greedy(mean objective, pool14) = %s" % ["%s-%s" % e for e in greedy(pool_full, base, "mean", 8)])
