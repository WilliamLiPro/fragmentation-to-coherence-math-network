"""生成 Results 4.x 需要的表格数据：

1) 12 个案例的加边前/后平均拓扑距离；
2) 8 条选中短接的逐条边际贡献（去掉该条后的目标值差）；
3) 留一问题法（leave-one-problem-out）：删掉任一案例后重跑贪心 8 步，看 8 条里保留了几条。

口径与 exhaustive_check.py 完全一致。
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


def distances(sources, V, es):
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


def per_case(need_sets, V, es):
    src = sorted({v for s in need_sets for v in s})
    D = distances(src, V, es)
    out = []
    for s in need_sets:
        ps = [D[u].get(v) for u, v in itertools.combinations(sorted(s), 2)]
        ps = [p for p in ps if p is not None]
        out.append(statistics.mean(ps) if ps else None)
    return out


def objective(need_sets, V, es):
    vals = [v for v in per_case(need_sets, V, es) if v is not None]
    return statistics.mean(vals) if vals else None


def greedy(need_sets, V, base, cands, k=8):
    es, chosen = set(base), []
    for _ in range(k):
        best, best_o = None, None
        for e in cands:
            if e in es:
                continue
            o = objective(need_sets, V, es | {e})
            if best_o is None or o < best_o - 1e-12:
                best, best_o = e, o
        if best is None:
            break
        es |= {best}
        chosen.append(best)
    return chosen


def main():
    old = json.loads((KG / "graph_data.json").read_text(encoding="utf-8"))
    V = sorted(n["id"] for n in old["nodes"] if not n["id"].startswith("APP."))
    vend = set(V)

    def edges(pairs):
        return {edge(a, b) for a, b in pairs if a in vend and b in vend and a != b}

    base = edges(G.MA_PRE + G.LA_PRE + G.PR_PRE + G.GAP_BASE + G.GAP_PRE)
    raw_cross = edges([(a, b) for a, b, _, _ in G.CROSS_EDGES])
    cands = sorted(raw_cross - base - {edge("MA.12.2", "FUN.3")})
    cases = [c for c in G.CASES if c["id"] != "C13"]
    req = sorted(set(G.APP_REQ))
    need_sets = [sorted({b for a, b in req if a in c["apps"]}) for c in cases]

    chosen = greedy(need_sets, V, base, cands, 8)
    es8 = base | set(chosen)

    before = per_case(need_sets, V, base)
    after = per_case(need_sets, V, es8)

    print("=== 1) 逐案例（加边前 → 后）===")
    print("%-4s %-22s %4s %7s %7s %7s" % ("id", "title", "pts", "before", "after", "delta"))
    for c, b, a in zip(cases, before, after):
        ns = need_sets[cases.index(c)]
        print("%-4s %-22s %4d %7.3f %7.3f %+7.3f"
              % (c["id"], c.get("title", "")[:22], len(ns), b, a, a - b))
    print("mean before=%.4f  after=%.4f  reduction=%.1f%%"
          % (statistics.mean(before), statistics.mean(after),
             100 * (statistics.mean(before) - statistics.mean(after)) / statistics.mean(before)))

    print("\n=== 2) 逐条边际贡献（去掉该条后的目标值）===")
    o8 = objective(need_sets, V, es8)
    rows = []
    for e in chosen:
        o7 = objective(need_sets, V, es8 - {e})
        rows.append((o7 - o8, e, o7))
    for d, e, o7 in sorted(rows, reverse=True):
        print("  %-26s 去掉后 %.4f  边际 %+.4f" % ("%s-%s" % e, o7, d))

    print("\n=== 3) 留一问题法（删一个案例重跑贪心 8 步）===")
    for i, c in enumerate(cases):
        sub = [ns for j, ns in enumerate(need_sets) if j != i]
        ch = greedy(sub, V, base, cands, 8)
        keep = len(set(ch) & set(chosen))
        print("  去掉 %-3s 仍选 %d 条相同（共 %d 条），新目标 %.4f vs 原 %.4f"
              % (c["id"], keep, len(ch), objective(sub, V, base | set(ch)), objective(sub, V, es8)))


if __name__ == "__main__":
    main()
