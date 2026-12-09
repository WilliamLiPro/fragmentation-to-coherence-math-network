# -*- coding: utf-8 -*-
"""Produce a coder-facing copy of sample_pairs.csv with knowledge-point names filled in.

Outputs
    coding_study/sample_pairs_named.csv   same 60 rows, same order, names filled, labels blank
    coding_study/sample_pairs_named.md    the same table as Markdown

The frame each pair came from is deliberately NOT shown here: raters must not know whether the
graph currently asserts a connection. Frames live in sample_frames.csv for analysis only.
"""
from __future__ import annotations

import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
KP_CSV = ROOT / "data" / "knowledge_points.csv"
PAIRS_CSV = HERE / "sample_pairs.csv"
FRAMES_CSV = HERE / "sample_frames.csv"

ZH = {
    "MA": "高等数学", "LA": "线性代数", "PR": "概率论与数理统计",
    "FUN": "复变函数", "OPT": "最优化方法", "MAT": "矩阵分析与应用",
    "STO": "随机过程", "NUM": "数值计算方法", "GRP": "图论与网络优化",
    "INF": "信息论", "MLM": "人工智能数学基础",
}


def main():
    kp = {r["id"]: r for r in csv.DictReader(KP_CSV.open(encoding="utf-8-sig"))}
    rows = list(csv.DictReader(PAIRS_CSV.open(encoding="utf-8-sig")))
    frames = {}
    if FRAMES_CSV.exists():
        frames = {r["pair_id"]: r["frame"] for r in
                  csv.DictReader(FRAMES_CSV.open(encoding="utf-8-sig"))}

    out, missing = [], []
    for r in rows:
        a, b = r["node_a"], r["node_b"]
        for k in (a, b):
            if k not in kp:
                missing.append(k)

    out_rows = []
    for r in rows:
        a, b = r["node_a"], r["node_b"]
        ca, cb = a.split(".")[0], b.split(".")[0]
        out_rows.append({
            "pair_id": r["pair_id"],
            "node_a": a,
            "name_a": kp[a]["name"] if a in kp else "",
            "course_a": ZH.get(ca, ca),
            "node_b": b,
            "name_b": kp[b]["name"] if b in kp else "",
            "course_b": ZH.get(cb, cb),
            "coder_1": r.get("coder_1", ""),
            "coder_2": r.get("coder_2", ""),
            "coder_3": r.get("coder_3", ""),
        })

    fields = ["pair_id", "node_a", "name_a", "course_a", "node_b", "name_b",
              "course_b", "coder_1", "coder_2", "coder_3"]
    with (HERE / "sample_pairs_named.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(out_rows)

    lines = ["# 编码样本：60 对知识点（与原 sample_pairs.csv 同序）", "",
             "分层信息不在本表显示，避免影响判断。", "",
             "| # | 知识点 A（课程） | 知识点 B（课程） |", "|---|---|---|"]
    for r in out_rows:
        lines.append(f"| {r['pair_id']} | {r['name_a']}（{r['course_a']}，{r['node_a']}） "
                     f"| {r['name_b']}（{r['course_b']}，{r['node_b']}） |")
    (HERE / "sample_pairs_named.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"{len(out_rows)} rows -> sample_pairs_named.csv / .md")
    if missing:
        print("WARNING missing ids:", sorted(set(missing)))
    else:
        print("all 60 pairs resolved to names")
    if frames:
        from collections import Counter
        print("frame composition (not shown to raters):", dict(Counter(frames.values())))


if __name__ == "__main__":
    main()
