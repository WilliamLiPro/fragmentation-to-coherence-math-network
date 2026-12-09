# 复现说明（中文）

本仓库是论文 *From Fragmentation to Coherence: A Network-Topology Framework for
Cross-Course Knowledge Links in Undergraduate Mathematics for Network and
Information Engineering Programmes* 的代码与数据。

## 一句话跑通

```bash
pip install -r requirements.txt
python run_all.py
```

约 20 秒，最后会打印 `All steps passed` 与 `All checks passed`。
`python run_all.py --quick` 跳过两个穷举校验，约 12 秒。

只想知道数字对不对、不看代码：

```bash
python verify_from_csv.py     # 只读 data/*.csv，打印论文里的关键指标
python check_results.py       # 独立复算拓扑并与论文数值逐项比对
```

## 目录

| 路径 | 内容 |
|---|---|
| `knowledge_graph/graph_def.py` | 编码后的图本体（知识点、先修边、跨课程边、12 个工程问题、候选短接），**原始数据在这里** |
| `data/*.csv` | 由上一项导出的七张表，供不读代码的人核对 |
| `scripts/` | 每个分析模块一个脚本 |
| `coding_study/` | 编码信度研究：编码手册、60 对样本、三位编码者的编码、κ 计算 |
| `figs/` | 论文图 1、图 2 |

## 三个先看的数字

| 指标 | 数值 |
|---|---|
| 235 条依赖边中的跨课程边 | 34 条（14.5%） |
| 12 个工程问题的平均拓扑距离，加边前 → 加边后 | 5.2275 → 3.9788（−23.9%） |
| 单个专业诱导子图的跨课程占比 | 10.0–11.6%，低于聚合图的 14.5% |

第三行是论文的方法论要点：聚合网络比任何一位学生实际经历的网络都更连通，
因为它包含"没有任何一个专业同时要求"的课程之间的路径。

## 编码信度

```bash
python coding_study/fleiss_kappa.py
```

当前：四标签 κ = 0.707、二元 κ = 0.720、类型 κ = 0.760（n = 37），
60 对中 42 对三人一致。`sample_pairs.csv` 里是三位编码者已完成的编码；
`sample_pairs_template.csv` 是空白模板（重新编码时用，不含分层列，保证盲编）。

## 许可与引用

代码 MIT（`LICENSE`），数据与编码手册 CC BY 4.0（`LICENSE-DATA`）；
引用格式见 `CITATION.cff`。
