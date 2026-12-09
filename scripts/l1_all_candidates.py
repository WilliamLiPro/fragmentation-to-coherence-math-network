"""L1 供给图：基线、加入全部 14 条候选、加入最终 8 条短接后的全网统计。

目的：Results 4.1 现写"thirteen candidate cross-course links ... 248 edges / 18.2% / 5.51 /
D 11 / E 0.217"，那是 13 条口径（剔除 MA.12.2–FUN.3）的数字。正文已统一为 14 条候选口径
（C(14,8)=3,003），故此处按 14 条重算，并复核 8 条短接后的 235→243 / 5.712 / 12 / 0.2111。
"""
from __future__ import annotations

import itertools
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "knowledge_graph"))
from programme_subgraphs import all_dist, edge, summarize, course  # noqa: E402
import graph_def as G  # noqa: E402

KG = ROOT / "knowledge_graph"

old = json.loads((KG / "graph_data.json").read_text(encoding="utf-8"))
V = sorted(n["id"] for n in old["nodes"] if not n["id"].startswith("APP."))
vend = set(V)


def edges(pairs):
    return {edge(a, b) for a, b in pairs if a in vend and b in vend and a != b}


base = edges(G.MA_PRE + G.LA_PRE + G.PR_PRE + G.GAP_BASE + G.GAP_PRE)
raw_cross = edges([(a, b) for a, b, _, _ in G.CROSS_EDGES])
cands13 = sorted(raw_cross - base - {edge("MA.12.2", "FUN.3")})
cands14 = sorted(raw_cross - base)

SELECTED = [
    ("LA.5.4", "PR.4.4"), ("PR.1.4", "PR.7.2"), ("NUM.7", "PR.5.2"),
    ("LA.5.1", "MA.12.4"), ("LA.5.6", "PR.4.4"), ("MA.9.5", "OPT.7"),
    ("MA.6.3", "PR.4.1"), ("MA.9.5", "OPT.6"),
]


def dist_hist(es):
    D = all_dist(V, es)
    ds = [D[u][v] for u, v in itertools.combinations(V, 2) if v in D[u]]
    return D, ds


rows = []
rows.append(("baseline", summarize(V, base)))
rows.append(("+13 candidates", summarize(V, base | set(cands13))))
rows.append(("+14 candidates", summarize(V, base | set(cands14))))
rows.append(("+selected 8", summarize(V, base | {edge(a, b) for a, b in SELECTED})))

out = {}
for name, s in rows:
    out[name] = s

_, ds0 = dist_hist(base)
_, ds8 = dist_hist(base | {edge(a, b) for a, b in SELECTED})
out["tail_baseline"] = {
    "ge6_share": round(sum(1 for d in ds0 if d >= 6) / len(ds0), 4),
    "ge10": sum(1 for d in ds0 if d >= 10),
    "pairs": len(ds0),
}
out["tail_after8"] = {
    "ge6_share": round(sum(1 for d in ds8 if d >= 6) / len(ds8), 4),
    "ge10": sum(1 for d in ds8 if d >= 10),
    "pairs": len(ds8),
}

Path(__file__).resolve().parent.joinpath("l1_all_candidates.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8"
)
print(json.dumps({k: v for k, v in out.items()}, ensure_ascii=False, indent=1)[:2500])
