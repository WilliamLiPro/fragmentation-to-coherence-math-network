# 编码任务说明（给三位编码者）

## 你要做什么

`sample_pairs.csv` 里有 **60 对知识点**，每对占一行。你的任务只有一件事：**对每一对，判断两者之间是什么关系，并在你自己那一列填一个标签**。

- 三位编码者分别填 `coder_1`、`coder_2`、`coder_3` 三列中的**一列**；
- 填的是**四个词中的一个**，必须逐字一致（脚本只认这四个字符串）：

| 标签 | 什么情况下用 | 判断标准 |
|---|---|---|
| `prerequisite` | 先学 A 才能学 B；B 的陈述或公式里直接引用了 A 的结论 | 去掉 A，B 的那句话读不下去 |
| `same-structure` | A 与 B 是同一个数学对象在两门课里的两种叫法/两种记号 | 认出其中一个，才能看懂另一个在做什么 |
| `tool-application` | A 是算 B 的方法（或反过来），但 B 不引用 A 也能陈述 | 一个是工具，一个是用工具去处理的对象 |
| `no-relation` | 以上都不是，包括只是名字像 | 只是都出现了"矩阵""函数"这类词不算 |

判断顺序：先测 `prerequisite` → 再 `same-structure` → 再 `tool-application` → 都不成立就是 `no-relation`。若两条同时成立，取顺序靠前的那条。

**不要**判断"是否应该建边"，也**不要**去看别人填了什么。你要给的是"这一对现在是什么关系"。分歧本身就是数据，不需要妥协。

## 工作方式（很重要）

1. 复制 `sample_pairs.csv` 一份，改名 `coder_1.csv` / `coder_2.csv` / `coder_3.csv`；
2. 只填自己那一列，**其余两列留空**；不要删行、不要改 `pair_id`；
3. 不要互相讨论，不要在同一个共享文档里同时编辑；
4. 一般 30–45 分钟能填完 60 对；填完把文件交回，由主持人合并后跑脚本；
5. 脚本跑完之后才开裁定会，只讨论分歧的对子。

## 填写示例（这只是一种可能的填法）

假设你是 1 号编码者，你的文件里应是（注意：只有 `coder_1` 有内容，行数 60 不变）：

```
pair_id,node_a,node_b,course_a,course_b,stratum,coder_1,coder_2,coder_3
13,MA.7.1,PR.3.2,Advanced Mathematics,Probability and Statistics,public-public,prerequisite,,
14,LA.6.2,MAT.3,Linear Algebra,Matrix Analysis and Applications,public-supplementary,tool-application,,
15,GRP.3,INF.5,Graph Theory and Information Theory,supplementary-supplementary,no-relation,,
```

三份文件交回后合并成一份，`coder_1..3` 三列都有值，再由脚本计算 Fleiss' κ。合并命令见下。

## 训练用示例（这 7 对**不在**样本里，可以公开讨论）

先拿这 7 对练手，把判断标准统一了再动真样本。每对后面给了参考标签与理由——参考标签不是标准答案，如果你有更好的理由，记下来在培训时讨论。

| # | 知识点 A | 知识点 B | 参考标签 | 理由 |
|---|---|---|---|---|
| T1 | LA.5.1 内积与正交化（线性代数） | MA.12.4 傅里叶级数（高等数学） | `same-structure` | 傅里叶系数就是内积；正交展开与施密特正交化是同一件事在两门课的说法 |
| T2 | MA.6.3 微元法（高等数学） | PR.4.1 数学期望（概率论） | `tool-application` | 期望用密度乘微元再积分，正是微元法；但"期望"这个概念不引用微元法也能定义 |
| T3 | NUM.7 蒙特卡洛方法（数值计算） | PR.5.2 中心极限定理（概率论） | `prerequisite` | 蒙特卡洛的误差阶与置信区间直接由中心极限定理给出，去掉它这一段读不下去 |
| T4 | MA.2.1 导数定义（高等数学） | LA.2.2 逆矩阵（线性代数） | `no-relation` | 同属数学，但既不互为前提，也不是同一结构，也不互为工具 |
| T5 | LA.3.3 线性方程组解的判定（线性代数） | PR.9.3 最小二乘估计（概率论） | `prerequisite` | 正规方程要解方程组，秩与可解性判定是它的直接前提 |
| T6 | MAT.5 矩阵范数与条件数（矩阵分析） | STO.6 鞅与停时（随机过程） | `no-relation` | 名字里都有"收敛/极限"的影子，但没有实质依赖 |
| T7 | MA.9.5 多元极值与条件极值（高等数学） | OPT.7 线性规划与单纯形法（最优化） | `same-structure`（有争议） | 都是约束优化：拉格朗日乘子与线性规划对偶是同一思想的两种形式；但也可以论证是 `prerequisite`。**这一对故意留着当"分歧样例"**：真样本里一定会有这种对子，请照实填，不要为了统一而改 |

T7 的用处：它说明为什么不能只报一个"平均一致率"。四个标签里，`same-structure` 与 `prerequisite` 的边界最模糊，κ 低通常就低在这里；如果脚本算出的 κ 偏低，我们会把分歧集中在哪个标签上报出来，而不是把数字藏起来。

## 合并三份文件

```bash
python merge_coder_files.py coder_1.csv coder_2.csv coder_3.csv
```

它按 `pair_id` 对齐，写出 `sample_pairs.csv`（覆盖前会备份为 `sample_pairs.backup.csv`），然后：

```bash
python fleiss_kappa.py
```

输出 `kappa_results.md`：κ、95% bootstrap CI、完全一致的对子比例、各标签的分布，以及可直接粘进论文 3.8 与摘要的英文句子。

## 常见错误

- 把 `same-structure` 写成 `same structure`（空格）→ 脚本会当作缺失并报出来；
- 看到"两门课都讲极限"就填 `prerequisite` → 只有当 B 的陈述真的引用 A 时才算；
- 把"应该建边"当作标签 → 我们要的是现在的关系，不是建议；
- 三个人互相看 → 这会让 κ 失去意义，比不报 κ 更糟。
