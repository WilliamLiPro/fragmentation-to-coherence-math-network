# 从碎片到连贯：数据与代码

本仓库提供论文的代码、编码数据和信度材料。论文标题：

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

仓库的核心是一张人工编码的本科数学课程知识图谱，覆盖 170 个知识点、235 条依赖关系，涉及 11 门课程、4 个专业。围绕这张图，仓库还收录了 12 个工程问题的需求子图、14 条候选跨课程连边、连边的筛选流程，以及编码者一致性检验的原始材料。

仓库里没有任何学生数据。论文中的每一个结果都能用一条命令复现。`check_results.py` 不调用分析脚本，而是直接从 CSV 出发，用自带的广度优先搜索把拓扑指标重算一遍，再与论文里的数字逐项比对。代码和论文一旦对不上，运行就会失败，不会悄悄跑过去。

建议先核对下面三个数：

| 指标 | 数值 |
|---|---|
| 235 条依赖边里的跨课程边 | 34 条，占 14.5% |
| 12 个问题的平均距离（加边前 → 加 8 条后） | 5.2275 → 3.9788，降 23.9% |
| 单个专业诱导子图的跨课程占比 | 10.0%–11.6%，低于聚合图 |

第三行是全文的方法论要点。聚合图之所以看起来更连通，是因为它把四个专业的课全并到了一起，于是出现了"从通信工程的课走到数据科学的课"这类路径；可现实中没有任何一名学生会把这两门课都修了。

<a id="quick-start"></a>
## 🚀 快速开始

```bash
python -m pip install -r requirements.txt
python run_all.py            # 完整运行，普通笔记本约 20 秒
python run_all.py --quick    # 跳过两处穷举校验，约 12 秒
```

跑完后最后两行应当出现 `All steps passed in ... s.` 和 `All checks passed.`

环境要求：Python 3.9 以上（已在 3.13 上测试）。画图需要 `matplotlib` 和 `numpy`，其余只用标准库。

<a id="usage"></a>
## 📖 使用说明

### 文件构成

| 路径 | 内容 |
|---|---|
| `knowledge_graph/graph_def.py` | 图谱本体，以 Python 字面量书写，包含知识点、先修边、跨课程边、12 个问题和候选连边。这是全仓库的数据源头，下面所有 CSV 都由它生成。 |
| `knowledge_graph/graph_data.json` | 节点属性的 JSON 版本：编号、课程、学期、中文名、类型。 |
| `data/knowledge_points.csv` | 170 个知识点，含编号、课程、学期、名称。 |
| `data/edges.csv` | 235 条依赖边，标注属于课内还是跨课程。 |
| `data/candidate_links.csv` | 14 条候选连边，标明是否入选、入选次序和留一贡献。 |
| `data/case_demands.csv` | 12 个工程问题对应的 79 个（问题，知识点）组合。 |
| `data/case_distances.csv` | 每个问题在加边前后的平均拓扑距离。 |
| `data/programme_matrix.csv` | 各专业分别修读 11 门课程中的哪几门。 |
| `data/programme_subgraphs.csv` | 各专业的诱导子图与聚合图对照：节点数、边数、跨课程占比、平均距离、直径。 |
| `scripts/` | 分析脚本，每个模块一个（见下表）。 |
| `coding_study/` | 一致性检验：编码手册、抽样对、三份编码结果、κ 计算脚本。 |
| `figs/` | 图 1（供给图叠加候选连边）和图 2（逐问题距离）。 |

### 脚本一览

| 脚本 | 产出 |
|---|---|
| `scripts/export_data.py` | 生成 `data/` 下全部文件，以及抽样用的编码表 |
| `verify_from_csv.py` | 只读 `data/`，打印论文的核心数值，供不想读代码的人核对 |
| `scripts/validate_network.py` | 对编码结果做独立审计（重建边集、随机连边对照），输出 `scripts/validation_results.json`。运行较慢，需数分钟，不在 `run_all.py` 内；结果已随仓库提交，文件缺失时 `programme_subgraphs.py` 会自动重算集群选择 |
| `scripts/programme_subgraphs.py` | 各专业诱导子图，以及专业与集群的对比 |
| `scripts/l1_all_candidates.py` | 聚合图的三种状态：加边前、加 8 条后、加满 14 条后 |
| `scripts/results_tables.py` | 逐问题距离、边际贡献、留一问题检验 |
| `scripts/semester_gap.py` | 34 条跨课程边的学期间隔 |
| `scripts/exhaustive_check.py` | 穷举 C(14,8) = 3,003 种组合 |
| `scripts/pool_check.py` | 14 条候选池与剪枝后 13 条候选池的对比 |
| `scripts/make_figures.py` | 生成 `figs/` 下的两张图 |
| `coding_study/fleiss_kappa.py` | 计算三种 Fleiss κ（四标签、二元判定、连接类型），并给出 bootstrap 置信区间 |

### 一致性检验

`coding_study/sample_pairs.csv` 里是抽出的 60 对知识点，以及三位编码者填好的结果（`coder_1` 到 `coder_3`）。这几列只写知识点编号，可读名称见 `sample_pairs_named.csv`。

```bash
python coding_study/fleiss_kappa.py      # 生成 kappa_results.md 和 .json
```

当前结果：四标签 κ = 0.707，置信区间 [0.588, 0.810]；二元判定 κ = 0.720，区间 [0.572, 0.850]；连接类型 κ = 0.760，区间 [0.587, 0.900]（只统计三位编码者都判为"有关系"的 37 对）。60 对中有 42 对三人完全一致。

如果要重新组织一轮编码，先跑 `scripts/export_data.py`，它会写出 `coding_study/sample_pairs_template.csv`。这份模板的标签列留空，也不含分层信息，编码者因此看不出某对在图中是否已经连边，只能凭判断填。每位编码者只填自己那一列。三份文件收齐后，用 `merge_coder_files.py` 按 `pair_id` 合并，遇到无法识别的标签会直接报错。若编码者更习惯看名称而不是编号，用 `make_named_pairs.py` 生成带名称的版本。

### 数据说明

- 课程代码：`MA` 高等数学、`LA` 线性代数、`PR` 概率论与数理统计、`FUN` 复变函数、`OPT` 最优化方法、`MAT` 矩阵分析与应用、`STO` 随机过程、`NUM` 数值计算方法、`GRP` 图论与网络优化、`INF` 信息论、`MLM` 人工智能数学基础。
- 每个知识点对应教材的一个小节。`name` 一列用中文，因为编码依据的本来就是中文教材；编号与语言无关，论文正文引用的都是编号。
- `MA.12.2–FUN.3` 属于定义层面的联系，不是教学层面的联系，但仍保留在 14 条候选池里。它从未入选；`scripts/pool_check.py` 表明，把它剔除既不改入选集合，也不改目标函数值。
- 所有距离都在编码边构成的无向图上计算。

<a id="license"></a>
## 📄 许可

代码采用 MIT 许可（`LICENSE`）。数据、编码手册和编码表采用 CC BY 4.0 许可（`LICENSE-DATA`）。

<a id="citation"></a>
## 📚 引用

引用条目见 `CITATION.cff`。归档快照存入 Zenodo 后会获得 DOI；在此之前，请引用仓库地址和提交哈希。
