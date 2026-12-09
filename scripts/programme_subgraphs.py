"""按专业拆分数学知识网络的诱导子图（L2），并在各专业子图上重跑短接贪心（L3）。

科学问题：170 节点/235 边的网络是四个专业（通信工程、网络工程、人工智能、数据科学）
选修课集合的并集。若某条路径经过 A 专业独有的课程再到 B 专业独有的课程，它不对应任何
一名学生的真实学习路径。本脚本分三层回答：

  L2  专业诱导子图 G_m = 公共课 ∪ 专业 m 的补充课：节点、边、跨课程边占比、平均距离、
      直径、全局效率、连通性，以及各案例在该子图内的距离（含被剔出子图的缺口知识点）。
  L3  短接归因：在每个 G_m 上跑同一目标函数的贪心，看每条候选短接被哪些专业选中，
      分成 common-core / shared / programme-specific。
  L1  供给总图：全图统计 + 聚合口径的边界（无共同专业的节点对；L1 距离相对各专业
      子图距离的低估幅度）。

口径来源：knowledge_graph/graph_def.py（边集与案例）、
         knowledge_graph/06_缺口分析与补充课程知识划分.md §6（专业→补充课矩阵）。
"""
from __future__ import annotations

import itertools
import json
import statistics
import sys
from collections import Counter, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KG = ROOT / "knowledge_graph"
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(KG))

import graph_def as G  # noqa: E402

PUBLIC = {"MA", "LA", "PR"}
PROG = {                      # §6 的"最小集 + 增强集"，即该专业实际会修的全部补充课
    "通信工程": {"FUN", "OPT", "MAT", "STO", "INF"},
    "网络工程": {"FUN", "OPT", "GRP", "STO", "NUM"},
    "人工智能": {"OPT", "MAT", "MLM", "STO"},
    "数据科学": {"OPT", "MAT", "NUM", "STO"},
}


# ---------------------------------------------------------------- 图工具
def edge(a, b):
    return tuple(sorted((a, b)))


def load():
    """返回 (节点, 基线边, 增强边, 候选短接)。与 validate_network.py 完全一致。"""
    old = json.loads((KG / "graph_data.json").read_text(encoding="utf-8"))
    V = sorted(n["id"] for n in old["nodes"] if not n["id"].startswith("APP."))
    vend = set(V)

    def edges(pairs):
        return {edge(a, b) for a, b in pairs if a in vend and b in vend and a != b}

    base = edges(G.MA_PRE + G.LA_PRE + G.PR_PRE + G.GAP_BASE + G.GAP_PRE)
    raw_cross = edges([(a, b) for a, b, _, _ in G.CROSS_EDGES])
    rejected = {edge("MA.12.2", "FUN.3")}
    cands = sorted(raw_cross - base - rejected)
    return V, base, base | set(cands), cands


def course(n):
    return n.split(".")[0]


def all_dist(vertices, es):
    a = {v: [] for v in vertices}
    for u, v in es:
        if u in a and v in a:
            a[u].append(v)
            a[v].append(u)
    out = {}
    for s in vertices:
        d = {s: 0}
        q = deque([s])
        while q:
            x = q.popleft()
            for y in a[x]:
                if y not in d:
                    d[y] = d[x] + 1
                    q.append(y)
        out[s] = d
    return out


def summarize(vertices, es, D=None):
    V = sorted(vertices)
    D = D or all_dist(V, es)
    ds, unreach = [], 0
    for u, v in itertools.combinations(V, 2):
        d = D[u].get(v)
        if d is None:
            unreach += 1
        else:
            ds.append(d)
    eff = statistics.mean(1.0 / D[u][v] for u, v in itertools.combinations(V, 2) if v in D[u]) if ds else 0.0
    comps, seen = [], set()
    for v in V:
        if v in seen:
            continue
        seen |= set(D[v])
        comps.append(len(D[v]))
    comps.sort(reverse=True)
    return {
        "n_nodes": len(V),
        "n_edges": sum(1 for u, v in es if u in vertices and v in vertices),
        "n_cross": sum(1 for u, v in es if u in vertices and v in vertices and course(u) != course(v)),
        "cross_share": round(sum(1 for u, v in es if u in vertices and v in vertices
                                 and course(u) != course(v))
                             / max(1, sum(1 for u, v in es if u in vertices and v in vertices)), 4),
        "pairs": len(V) * (len(V) - 1) // 2,
        "unreachable_pairs": unreach,
        "unreachable_share": round(unreach / max(1, len(V) * (len(V) - 1) // 2), 4),
        "mean_dist": round(statistics.mean(ds), 4) if ds else None,
        "median_dist": statistics.median(ds) if ds else None,
        "diameter": max(ds) if ds else None,
        "efficiency": round(eff, 4),
        "components": comps,
        "largest_component_share": round(comps[0] / len(V), 4),
    }


def mean_pair(ids, D):
    ps = [D[u][v] for u, v in itertools.combinations(sorted(ids), 2) if v in D[u]]
    return statistics.mean(ps) if ps else None


# ---------------------------------------------------------------- 主流程
def main():
    V, base, aug, cands = load()
    all_dist_l1 = all_dist(V, base)
    all_dist_l1_aug = all_dist(V, aug)
    cases = [c for c in G.CASES if c["id"] != "C13"]        # C13 已在 revision 中剔除
    req = sorted(set(G.APP_REQ))
    case_set = {c["id"]: sorted({b for a, b in req if a in c["apps"]}) for c in cases}

    def progs_of(c):
        return [p for p in PROG if p in c["prof"].replace("／", "/").split("/")]

    verts_p = {p: {v for v in V if course(v) in PUBLIC | extra} for p, extra in PROG.items()}
    D_p = {}
    D_p_aug = {}
    for p, vs in verts_p.items():
        eb = {e for e in base if e[0] in vs and e[1] in vs}
        ea = {e for e in aug if e[0] in vs and e[1] in vs}
        D_p[p] = all_dist(sorted(vs), eb)
        D_p_aug[p] = all_dist(sorted(vs), ea)

    # ---- L2：专业诱导子图
    L2 = {}
    for p, vs in verts_p.items():
        eb = {e for e in base if e[0] in vs and e[1] in vs}
        ea = {e for e in aug if e[0] in vs and e[1] in vs}
        cov = {}
        for c in cases:
            if p not in progs_of(c):
                continue
            need = case_set[c["id"]]
            inside = [x for x in need if x in vs]
            cov[c["id"]] = {
                "need_total": len(need), "need_inside": len(inside),
                "excluded": sorted(set(need) - set(inside)),
                "mean_before": round(mean_pair(inside, D_p[p]), 4) if len(inside) > 1 else None,
                "mean_after": round(mean_pair(inside, D_p_aug[p]), 4) if len(inside) > 1 else None,
            }
        mb = [v["mean_before"] for v in cov.values() if v["mean_before"]]
        ma = [v["mean_after"] for v in cov.values() if v["mean_after"]]
        L2[p] = {
            "supplements": sorted(PROG[p]),
            "courses": sorted(PUBLIC | PROG[p]),
            "before": summarize(vs, eb, D_p[p]),
            "after": summarize(vs, ea, D_p_aug[p]),
            "share_of_base_edges": round(len(eb & base) / len(base), 4),
            "case_cover": cov,
            "mean_case_before": round(statistics.mean(mb), 4) if mb else None,
            "mean_case_after": round(statistics.mean(ma), 4) if ma else None,
        }

    # ---- L3：各专业重跑贪心（目标：该专业案例集合内的平均拓扑距离）
    def greedy(p, k=8):
        vs = verts_p[p]
        es = {e for e in base if e[0] in vs and e[1] in vs}
        cl = [e for e in cands if e[0] in vs and e[1] in vs]
        cids = [c["id"] for c in cases if p in progs_of(c)]
        D = all_dist(sorted(vs), es)
        obj = statistics.mean(mean_pair([x for x in case_set[c] if x in vs], D) for c in cids)
        chosen = [{"k": 0, "objective": round(obj, 4), "edge": None}]
        for step in range(1, k + 1):
            best, best_obj, best_D = None, obj, None
            for e in cl:
                if e in es:
                    continue
                D2 = all_dist(sorted(vs), es | {e})
                o = statistics.mean(mean_pair([x for x in case_set[c] if x in vs], D2) for c in cids)
                if o < best_obj - 1e-12:
                    best, best_obj, best_D = e, o, D2
            if best is None:
                break
            es |= {best}
            chosen.append({"k": step, "objective": round(best_obj, 4), "edge": list(best)})
            D, obj = best_D, best_obj
        return {"feasible_candidates": len(cl), "cases": cids, "chosen": chosen,
                "objective_start": chosen[0]["objective"], "objective_end": round(obj, 4)}

    def _cluster_greedy(k=8):
        """Greedy over the whole cluster: candidates against all twelve cases."""
        vs = sorted(V)
        es = set(base)
        D = all_dist(vs, es)
        obj = statistics.mean(
            mean_pair(case_set[c["id"]], D) for c in cases if len(case_set[c["id"]]) > 1)
        chosen = [{"k": 0, "objective": round(obj, 4), "edge": None}]
        for step in range(1, k + 1):
            best, best_obj, best_D = None, obj, None
            for e in cands:
                if e in es:
                    continue
                D2 = all_dist(vs, es | {e})
                o = statistics.mean(
                    mean_pair(case_set[c["id"]], D2) for c in cases if len(case_set[c["id"]]) > 1)
                if o < best_obj - 1e-12:
                    best, best_obj, best_D = e, o, D2
            if best is None:
                break
            es |= {best}
            chosen.append({"k": step, "objective": round(best_obj, 4), "edge": list(best)})
            D, obj = best_D, best_obj
        return chosen

    L3 = {p: greedy(p) for p in PROG}

    # ---- L4：把"专业群层面选出的 8 条短接"投影到各专业子图，看一套方案能否服务全部专业
    # validation_results.json 由 scripts/validate_network.py 写出（该脚本较慢，默认不在 run_all 中）。
    # 文件缺失时退回用本脚本自带的贪心重算集群层面的 8 条，结果应与存缴的版本一致。
    vr_path = OUT / "validation_results.json"
    if vr_path.exists():
        vr = json.loads(vr_path.read_text(encoding="utf-8"))
        cluster8 = [tuple(r["edge"]) for r in vr["greedy"] if r.get("edge")][:8]
    else:
        print("[note] validation_results.json 缺失，改用本脚本贪心重算集群 8 条短接")
        cluster8 = [tuple(r["edge"]) for r in _cluster_greedy(8) if r["edge"]]
    L4 = {}
    for p, vs in verts_p.items():
        eb = {e for e in base if e[0] in vs and e[1] in vs}
        inside = [e for e in cluster8 if e[0] in vs and e[1] in vs]
        D9 = all_dist(sorted(vs), eb | set(inside))
        cids = [c["id"] for c in cases if p in progs_of(c)]
        L4[p] = {
            "cluster_links_total": len(cluster8),
            "cluster_links_inside": len(inside),
            "mean_case_before": round(statistics.mean(
                mean_pair([x for x in case_set[c] if x in vs], D_p[p]) for c in cids), 4),
            "mean_case_cluster8": round(statistics.mean(
                mean_pair([x for x in case_set[c] if x in vs], D9) for c in cids), 4),
            "mean_case_own_greedy": L3[p]["objective_end"],
        }

    names = {}
    for src in ("MA_NODES", "LA_NODES", "PR_NODES", "GAP_NODES"):
        for n in getattr(G, src, []):
            if isinstance(n, (list, tuple)):
                names[n[0]] = n[1]
            elif isinstance(n, dict):
                names[n.get("id")] = n.get("name")

    tally = Counter()
    for p, d in L3.items():
        for row in d["chosen"]:
            if row["edge"]:
                tally[tuple(row["edge"])] += 1
    attrib = [{"edge": list(e), "n_programmes": n,
               "programmes": [p for p in PROG if list(e) in
                              [tuple(r["edge"]) for r in L3[p]["chosen"] if r["edge"]]],
               "class": "common-core" if n == 4 else ("shared" if n >= 2 else "programme-specific"),
               "from": names.get(e[0], e[0]), "to": names.get(e[1], e[1])}
              for e, n in tally.most_common()]

    # ---- L1：聚合口径的边界
    scopes = {v: {p for p in PROG if v in verts_p[p]} for v in V}
    no_common = sum(1 for u, v in itertools.combinations(V, 2) if not (scopes[u] & scopes[v]))
    understated, gaps = 0, []
    for u, v in itertools.combinations(V, 2):
        both = scopes[u] & scopes[v]
        if not both:
            continue
        d1 = all_dist_l1[u].get(v)
        worst = [D_p[p][u].get(v) for p in both if v in D_p[p][u]]
        if d1 is None or not worst:
            continue
        m = max(worst)
        if m > d1:
            understated += 1
            gaps.append(m - d1)
    L1 = {
        "nodes": len(V), "edges": len(base), "augmented_edges": len(aug),
        "stats_base": summarize(V, base, all_dist_l1),
        "stats_aug": summarize(V, aug, all_dist_l1_aug),
        "nodes_in_no_programme": sum(1 for v in V if not scopes[v]),
        "pairs_no_common_programme": no_common,
        "pairs_no_common_programme_share": round(no_common / (len(V) * (len(V) - 1) // 2), 4),
        "pairs_l1_understates_some_programme": understated,
        "pairs_l1_understates_share_of_comparable": round(understated / max(1, len(V) * (len(V) - 1) // 2 - no_common), 4),
        "median_gap_steps": statistics.median(gaps) if gaps else None,
        "mean_gap_steps": round(statistics.mean(gaps), 4) if gaps else None,
    }

    result = {"config": {"public": sorted(PUBLIC),
                         "programmes": {k: sorted(v) for k, v in PROG.items()},
                         "n_candidates": len(cands),
                         "cases": [c["id"] for c in cases]},
              "L1": L1, "L2": L2, "L3": L3, "L4": L4, "attribution": attrib}
    (OUT / "programme_subgraphs.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print("== L1 ==")
    print(" base E=%d mean=%s diam=%s | aug E=%d mean=%s diam=%s"
          % (L1["edges"], L1["stats_base"]["mean_dist"], L1["stats_base"]["diameter"],
             L1["augmented_edges"], L1["stats_aug"]["mean_dist"], L1["stats_aug"]["diameter"]))
    print(" pairs with no common programme: %d (%.1f%%)"
          % (no_common, 100 * L1["pairs_no_common_programme_share"]))
    print(" L1 understates some programme for %d pairs (%.1f%%), median gap %s steps"
          % (understated, 100 * L1["pairs_l1_understates_share_of_comparable"], L1["median_gap_steps"]))
    print("== L2 ==")
    for p in PROG:
        b, a = L2[p]["before"], L2[p]["after"]
        print(" %-6s N=%3d E=%3d cross=%2d(%.1f%%) mean=%s->%s diam=%s->%s gcc=%.2f cases=%s->%s"
              % (p, b["n_nodes"], b["n_edges"], b["n_cross"], 100 * b["cross_share"],
                 b["mean_dist"], a["mean_dist"], b["diameter"], a["diameter"],
                 b["largest_component_share"], L2[p]["mean_case_before"], L2[p]["mean_case_after"]))
    print("== L3 ==")
    for p, d in L3.items():
        print(" %-6s cand=%d cases=%d %.3f -> %.3f, picked %d"
              % (p, d["feasible_candidates"], len(d["cases"]),
                 d["objective_start"], d["objective_end"], len([r for r in d["chosen"] if r["edge"]])))
    print("== attribution ==")
    for a in attrib:
        print("  %-14s %-6s %d/4  %s -> %s" % (a["edge"], a["class"], a["n_programmes"], a["from"], a["to"]))
    print("== L4 projection of the cluster's 8 links ==")
    for p, v in L4.items():
        print(" %-6s inside %d/8  cases %.3f -> %.3f (cluster8) / %.3f (own greedy)"
              % (p, v["cluster_links_inside"], v["mean_case_before"],
                 v["mean_case_cluster8"], v["mean_case_own_greedy"]))


if __name__ == "__main__":
    main()
