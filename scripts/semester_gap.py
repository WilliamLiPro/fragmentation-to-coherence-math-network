"""学期分布与跨课程边的时间跨度。

输入：用户提供的开课学期（2026-12-09）。
  MA 高等数学 1-2；LA 线性代数 1；PR 概率论与数理统计 4；
  FUN 复变函数 3；OPT 最优化 3/5/7；MAT 矩阵分析 3；
  STO 随机过程 不限时间；NUM 数值计算方法 4/6；GRP 图论 3/5/7；INF 信息论 6。
  MLM 机器学习数学基础 —— 学期未知（本脚本按"未知"单列，不参与统计）。

输出：
 1) 每门课的交付区间；
 2) 235 条边中跨课程边的"最小时间间隔"分布（同一学期=0）；
 3) 全部跨课程边的间隔分桶；
 4) 论文选中的 8 条短接各自的间隔（含方向可行性提示）。
"""
from __future__ import annotations

import itertools
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KG = ROOT / "knowledge_graph"
sys.path.insert(0, str(KG))
import graph_def as G  # noqa: E402

SEM = {
    "MA": [1, 2], "LA": [1], "PR": [4],
    "FUN": [3], "OPT": [3, 5, 7], "MAT": [3],
    "STO": [1, 2, 3, 4, 5, 6, 7, 8],          # 不限时间
    "NUM": [4, 6], "GRP": [3, 5, 7], "INF": [6],
    "MLM": [5, 7],                             # 人工智能数学基础（用户 2026-12-09 更正）
}
FLEX = {"OPT", "GRP", "NUM", "STO", "MLM"}
NAME = {"MA": "高等数学", "LA": "线性代数", "PR": "概率论与数理统计", "FUN": "复变函数",
        "OPT": "最优化", "MAT": "矩阵分析", "STO": "随机过程", "NUM": "数值计算方法",
        "GRP": "图论", "INF": "信息论", "MLM": "人工智能数学基础"}


def edge(a, b):
    return tuple(sorted((a, b)))


def course(n):
    return n.split(".")[0]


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


def sep(c1, c2):
    """两门课的最小时间间隔（学期数）；无法判定返回 None。

    只取"有先后"的组合算 b-a（a<b），再与 |a-b| 取最小；
    这样同一学期并开（如 FUN 与 OPT 都在第 3 学期）间隔为 0。
    """
    s1, s2 = SEM.get(c1), SEM.get(c2)
    if not s1 or not s2:
        return None
    vals = []
    for a in s1:
        for b in s2:
            vals.append(abs(b - a))
    return min(vals)


def ordered_sep(c_pre, c_post):
    """已知方向的间隔：c_post 最早学期 − c_pre 最晚学期，负数表示时间上倒置。"""
    s1, s2 = SEM.get(c_pre), SEM.get(c_post)
    if not s1 or not s2:
        return None
    return min(s2) - max(s1)


def bucket(g):
    if g is None:
        return "unknown"
    if g == 0:
        return "0 (同学期)"
    if g <= 2:
        return "1-2"
    return ">=3"


def main():
    V, base, cands = load()
    print("== 课程交付窗口 ==")
    for c in ["MA", "LA", "PR", "FUN", "OPT", "MAT", "STO", "NUM", "GRP", "INF", "MLM"]:
        s = SEM.get(c)
        print("  %-4s %-10s %s%s" % (c, NAME[c], "未知" if s is None else s,
                                     "  (选修, 灵活)" if c in FLEX else ""))

    cross = [e for e in base if course(e[0]) != course(e[1])]
    print("\n== 跨课程边 %d 条（占 %d 条的 %.1f%%）==" % (len(cross), len(base), 100 * len(cross) / len(base)))
    gaps = [(e, sep(course(e[0]), course(e[1]))) for e in cross]
    dist = Counter(bucket(g) for _, g in gaps)
    for k in ["0 (同学期)", "1-2", ">=3", "unknown"]:
        if dist.get(k):
            print("  gap %-10s %d 条 (%.1f%%)" % (k, dist[k], 100 * dist[k] / len(cross)))
    known = [g for _, g in gaps if g is not None]
    print("  可判定 %d 条：中位 %s 学期，均值 %.2f，最大 %d"
          % (len(known), statistics.median(known), statistics.mean(known), max(known)))

    print("\n== 跨课程边明细（按间隔降序）==")
    for (a, b), g in sorted(gaps, key=lambda x: (-(x[1] if x[1] is not None else -1))):
        print("  gap=%-5s %-16s %-16s (%s %s → %s %s)"
              % (g, a, b, course(a), SEM.get(course(a)), course(b), SEM.get(course(b))))

    print("\n== 选中的 8 条短接（论文 greedy 解）==")
    chosen = [("LA.5.4", "PR.4.4"), ("PR.1.4", "PR.7.2"), ("NUM.7", "PR.5.2"),
              ("LA.5.1", "MA.12.4"), ("LA.5.6", "PR.4.4"), ("MA.9.5", "OPT.7"),
              ("MA.6.3", "PR.4.1"), ("MA.9.5", "OPT.6")]
    for a, b in chosen:
        ca, cb = course(a), course(b)
        g = sep(ca, cb)
        fwd = ordered_sep(ca, cb)
        bwd = ordered_sep(cb, ca)
        note = ""
        if g is not None and g == 0:
            note = "同学期，须确认课内排课先后"
        if fwd is not None and bwd is not None:
            note += " | 最早可行顺序: %s→%s 需 %+d 学期; 反向需 %+d" % (ca, cb, fwd, bwd)
        print("  %-14s %-16s gap=%-5s %s" % ("%s-%s" % (a, b), "", g, note))

    print("\n== 候选 13 条的间隔分布 ==")
    cg = Counter(bucket(sep(course(a), course(b))) for a, b in cands)
    print("  " + ", ".join("%s: %d" % (k, v) for k, v in sorted(cg.items())))


if __name__ == "__main__":
    main()
