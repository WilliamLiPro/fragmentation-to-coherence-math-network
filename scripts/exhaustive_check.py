"""穷举校验：在 13 条可行候选短接上穷举全部 C(13,8)=1287 个 8 边组合，
与贪心解比较（同一目标函数：12 个工程案例所需知识点间的平均拓扑距离，再对案例取平均）。

用途：判断"是否需要把穷举写进论文"。若差距为 0，则只需一句"贪心解与穷举最优相同"（或不提）。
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


def load():
    old = json.loads((KG / "graph_data.json").read_text(encoding="utf-8"))
    V = sorted(n["id"] for n in old["nodes"] if not n["id"].startswith("APP."))
    vend = set(V)

    def edges(pairs):
        return {edge(a, b) for a, b in pairs if a in vend and b in vend and a != b}

    base = edges(G.MA_PRE + G.LA_PRE + G.PR_PRE + G.GAP_BASE + G.GAP_PRE)
    raw_cross = edges([(a, b) for a, b, _, _ in G.CROSS_EDGES])
    cands = sorted(raw_cross - base - {edge("MA.12.2", "FUN.3")})
    return V, base, cands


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


def objective(need_sets, V, es):
    src = sorted({v for s in need_sets for v in s})
    D = distances(src, V, es)
    per_case = []
    for s in need_sets:
        ps = [D[u].get(v) for u, v in itertools.combinations(sorted(s), 2)]
        ps = [p for p in ps if p is not None]
        if ps:
            per_case.append(statistics.mean(ps))
    return statistics.mean(per_case) if per_case else None


def main():
    V, base, cands = load()
    cases = [c for c in G.CASES if c["id"] != "C13"]
    req = sorted(set(G.APP_REQ))
    need_sets = [sorted({b for a, b in req if a in c["apps"]}) for c in cases]
    print("nodes=%d base_edges=%d candidates=%d cases=%d" % (len(V), len(base), len(cands), len(cases)))

    o0 = objective(need_sets, V, base)
    print("baseline objective = %.4f" % o0)

    # 贪心（与论文同口径）
    es = set(base)
    chosen = []
    for _ in range(8):
        best, best_o = None, None
        for e in cands:
            if e in es:
                continue
            o = objective(need_sets, V, es | {e})
            if best_o is None or o < best_o - 1e-12:
                best, best_o = e, o
        es |= {best}
        chosen.append(best)
    g_o = objective(need_sets, V, es)
    print("greedy objective = %.4f  chosen=%s" % (g_o, chosen))

    # 穷举
    best_o, best_sets = None, []
    n = 0
    for sub in itertools.combinations(cands, 8):
        n += 1
        o = objective(need_sets, V, base | set(sub))
        if best_o is None or o < best_o - 1e-12:
            best_o, best_sets = o, [sub]
        elif abs(o - best_o) <= 1e-12:
            best_sets.append(sub)
    print("enumerated %d subsets of size 8 (C(%d,8)=%d)" % (n, len(cands), len(list(itertools.combinations(range(len(cands)), 8)))))
    print("optimal objective = %.4f  gap(greedy-optimal) = %.6f  (%.4f%%)"
          % (best_o, g_o - best_o, 100 * (g_o - best_o) / best_o))
    print("greedy set is optimal: %s" % any(set(s) == set(chosen) for s in best_sets))
    for s in best_sets[:5]:
        print("  optimal set:", sorted((list(e) for e in s)))
    print("n_optimal_sets = %d" % len(best_sets))

    # 贪心 8 步的逐步下降 & 每步是否与"若已知最优"一致
    print("\nstep objectives (greedy):")
    es2 = set(base)
    for i, e in enumerate(chosen, 1):
        es2 |= {e}
        print("  k=%d  %.4f  %s" % (i, objective(need_sets, V, es2), list(e)))


if __name__ == "__main__":
    main()
