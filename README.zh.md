# 从碎片到连贯 —— 数据与代码

论文代码、编码数据与信度材料，对应

> **From Fragmentation to Coherence: A Network-Topology Framework for Cross-Course
> Knowledge Links in Undergraduate Mathematics for Network and Information
> Engineering Programmes**

<a id="contents"></a>
## 📋 目录

- [🔍 概述](#overview)
- [🚀 快速开始](#quick-start)
- [📖 使用说明](#usage)
- [📄 许可](#license)
- [📚 引用](#citation)

<a id="overview"></a>
## 🔍 概述

本仓库保存一份专家编码的本科数学课程知识图谱——170 个知识点、235 条依赖边、
11 门课程、4 个专业——以及作为需求子图的 12 个工程问题、14 条候选跨课程连边、
连边选择流程和编码者信度研究。

仓库内没有学生数据。论文中的全部结果由一条命令复现；`check_results.py` 不调用
分析脚本，而是用自带的广度优先搜索从 CSV 重新推导拓扑量，因此代码与论文一旦
悄悄偏离，运行就会失败，而不是默默通过。

先核对三个数：

| 量 | 数值 |
|---|---|
| 235 条依赖边中跨课程的占比 | 34 条（14.5%） |
| 12 个问题的平均距离，加边前 → 加 8 条后 | 5.2275 → 3.9788（−23.9%） |
| 单个专业诱导子图内的跨课程占比 | 10.0–11.6%，低于聚合图 |

第三行是本文的方法论要点：聚合网络比任何一名学生实际经历的网络都更连通，因为它
包含穿越"没有任何单一专业会同时要求"的课程对的路径。

<a id="quick-start"></a>
## 🚀 快速开始

```bash
python -m pip install -r requirements.txt
python run_all.py            # 完整运行，笔记本上约 20 秒
python run_all.py --quick    # 跳过两处穷举校验，约 12 秒
```

预期最后两行为 `All steps passed in ... s.` 与 `check_results.py` 输出的
`All checks passed.`

环境要求：Python 3.9 及以上（已在 3.13 上测试），画图需 `matplotlib` 与 `numpy`，
其余均为标准库。

<a id="usage"></a>
## 📖 使用说明

### 文件构成

| 路径 | 内容 |
|---|---|
| `knowledge_graph/graph_def.py` | 图谱本体，以 Python 字面量写出：知识点、先修边、跨课程边、12 个问题、候选连边。这是首要来源，下方每张 CSV 均由它生成。 |
| `knowledge_graph/graph_data.json` | 节点元数据的 JSON 形式（编号、课程、学期、中文名、类型）。 |
| `data/knowledge_points.csv` | 170 个知识点：编号、课程、学期、名称。 |
| `data/edges.csv` | 235 条编码依赖边及其类型（课内 / 跨课程）。 |
| `data/candidate_links.csv` | 14 条候选连边、是否入选、入选次序、留一贡献。 |
| `data/case_demands.csv` | 12 个工程问题背后的 79 个（问题, 知识点）对。 |
| `data/case_distances.csv` | 每个问题在选中 8 条连边前后的平均拓扑距离。 |
| `data/programme_matrix.csv` | 各专业修读 11 门课程中的哪几门。 |
| `data/programme_subgraphs.csv` | 各专业诱导子图与聚合图：节点数、边数、跨课程占比、平均距离、直径。 |
| `scripts/` | 每个分析模块一个脚本（见下表）。 |
| `coding_study/` | 信度研究：编码手册、抽样对、三份编码、κ 脚本。 |
| `figs/` | 图 1（供给图叠加候选连边）与图 2（逐问题距离）。 |

### 脚本对照

| 脚本 | 产出 |
|---|---|
| `scripts/export_data.py` | `data/` 下全部文件，以及信度抽样 |
| `verify_from_csv.py` | 仅凭 `data/` 打印核心数值，供不想读代码的读者核对 |
| `scripts/validate_network.py` | 编码的独立审计（边集重建、随机连边对照），写 `scripts/validation_results.json`。较慢（数分钟），不在 `run_all.py` 内；其输出已提交，若文件缺失，`programme_subgraphs.py` 会重算集群选择 |
| `scripts/programme_subgraphs.py` | 各专业诱导子图与"专业 vs 集群"比较 |
| `scripts/l1_all_candidates.py` | 聚合图在加边前、加 8 条后、加全部 14 条后的三种状态 |
| `scripts/results_tables.py` | 逐问题距离、边际贡献、留一问题法 |
| `scripts/semester_gap.py` | 34 条跨课程边的学期间隔 |
| `scripts/exhaustive_check.py` | 穷举全部 C(14,8) = 3,003 个子集 |
| `scripts/pool_check.py` | 14 条候选池与剪枝后 13 条池的对照 |
| `scripts/make_figures.py` | 生成 `figs/*.png` |
| `coding_study/fleiss_kappa.py` | 四标签、二元判定、连接类型三种 Fleiss κ，含 bootstrap 置信区间 |

### 信度研究

`coding_study/sample_pairs.csv` 保存抽样的 60 对及三份完成的编码
（`coder_1` … `coder_3`）。这几列只含知识点编号；可读名称见
`sample_pairs_named.csv`。

```bash
python coding_study/fleiss_kappa.py      # 写出 kappa_results.md 与 .json
```

当前取值：四标签 κ = 0.707 [0.588, 0.810]；二元 κ = 0.720 [0.572, 0.850]；
连接类型 κ = 0.760 [0.587, 0.900]（限三位编码者一致判为"有关系"的 37 对）；
60 对中 42 对完全一致。

若要重新采集，`scripts/export_data.py` 会写出
`coding_study/sample_pairs_template.csv`——标签留空、不含分层列，编码者因此看不出
图谱中是否已存在该边。每位编码者只填自己那一列。`merge_coder_files.py` 按
`pair_id` 合并三份独立文件并拒绝未知标签；`make_named_pairs.py` 为偏好名称而非
编号的编码者补上可读标签。

### 数据说明

- 课程代码：`MA` 高等数学、`LA` 线性代数、`PR` 概率论与数理统计、`FUN` 复变函数、
  `OPT` 最优化方法、`MAT` 矩阵分析与应用、`STO` 随机过程、`NUM` 数值计算方法、
  `GRP` 图论与网络优化、`INF` 信息论、`MLM` 人工智能数学基础。
- 知识点是教材小节。`name` 用中文，因为编码所依据的材料是中文教材；编号与语言无关，
  论文正文引用的是编号。
- `MA.12.2–FUN.3` 作为"定义性"而非"教学性"连边保留在 14 条候选池中。它从未入选，
  `scripts/pool_check.py` 表明剔除它既不改入选集合也不改目标函数值。
- 距离在编码边诱导的无向图上计算。

<a id="license"></a>
## 📄 许可

代码：MIT（`LICENSE`）。数据、编码手册与编码表：CC BY 4.0（`LICENSE-DATA`）。

<a id="citation"></a>
## 📚 引用

引用条目见 `CITATION.cff`。归档快照在存缴后获得 DOI；在此之前请引用仓库地址与
提交哈希。
