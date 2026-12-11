# From Fragmentation to Coherence

Code, coded data and reliability materials for

> **From Fragmentation to Coherence: A Network-Topology Framework for Cross-Course
> Knowledge Links in Undergraduate Mathematics for Network and Information
> Engineering Programmes**

<a id="contents"></a>
## 📋 Contents

- [From Fragmentation to Coherence](#from-fragmentation-to-coherence)
  - [📋 Contents](#-contents)
  - [🔍 Overview](#-overview)
  - [🚀 Quick start](#-quick-start)
  - [📖 Usage](#-usage)
    - [What is here](#what-is-here)
    - [Scripts](#scripts)
    - [Reliability study](#reliability-study)
    - [Data notes](#data-notes)
  - [📄 License](#-license)
  - [📚 Citation](#-citation)

<a id="overview"></a>
## 🔍 Overview

The repository holds one expert-coded knowledge graph of an undergraduate
mathematics provision — 170 knowledge points, 235 dependency links, 11 courses,
4 programmes — together with the twelve engineering problems used as demand
sub-graphs, the fourteen candidate cross-course links, the selection procedure and
the inter-coder reliability study.

Nothing here is student data. Everything reported in the paper is reproduced by a
single command, and `check_results.py` re-derives the topology from the CSVs with
its own breadth-first search, so a silent drift between code and paper fails the
run instead of passing quietly.

Three numbers are worth checking first:

| Quantity | Value |
|---|---|
| Cross-course share of the 235 dependency links | 34 (14.5%) |
| Mean distance over the twelve problems, before → after eight links | 5.2275 → 3.9788 (−23.9%) |
| Cross-course share within a single programme's induced sub-graph | 10.0–11.6%, below the aggregate |

The third row is the paper's methodological point: the aggregate network is better
connected than any student's network, because it contains paths through courses
that no single programme requires together.

<a id="quick-start"></a>
## 🚀 Quick start

```bash
python -m pip install -r requirements.txt
python run_all.py            # full run, about 20 s on a laptop
python run_all.py --quick    # skips the two exhaustive checks, about 12 s
```

Expected final lines: `All steps passed in ... s.` and, from `check_results.py`,
`All checks passed.`

Requirements: Python 3.9+ (tested on 3.13), `matplotlib` and `numpy` for the
figures. Everything else is the standard library.

<a id="usage"></a>
## 📖 Usage

### What is here

| Path | Contents |
|---|---|
| `knowledge_graph/graph_def.py` | The coded graph as Python literals: knowledge points, prerequisite edges, cross-course edges, the twelve problems, the candidate links. Primary source; every CSV below is generated from it. |
| `knowledge_graph/graph_data.json` | Node metadata in JSON form (id, course, semester, Chinese name, kind). |
| `data/knowledge_points.csv` | 170 knowledge points: id, course, semester, name. |
| `data/edges.csv` | 235 coded dependency edges with their type (within-course / cross-course). |
| `data/candidate_links.csv` | The 14 candidate links, whether selected, selection step, leave-one-out contribution. |
| `data/case_demands.csv` | The 79 (problem, knowledge point) pairs behind the twelve engineering problems. |
| `data/case_distances.csv` | Per-problem mean topological distance before and after the eight selected links. |
| `data/programme_matrix.csv` | Which programme takes which of the eleven courses. |
| `data/programme_subgraphs.csv` | Programme-induced sub-graphs plus the aggregate: nodes, edges, cross-course share, mean distance, diameter. |
| `scripts/` | One script per analysis block (map below). |
| `coding_study/` | Reliability study: codebook, sampled pairs, three code sets, κ script. |
| `figs/` | Figure 1 (supply graph with candidates overlaid) and Figure 2 (per-problem distances). |

### Scripts

| Script | Produces |
|---|---|
| `scripts/export_data.py` | every file in `data/`, and the reliability sample |
| `verify_from_csv.py` | prints the headline numbers from `data/` alone, for a reader who does not want to read code |
| `scripts/validate_network.py` | independent audit of the coding (edge-set reconstruction, random-link controls); writes `scripts/validation_results.json`. Slow (several minutes), not part of `run_all.py`; its output is committed, and `programme_subgraphs.py` recomputes the cluster selection if the file is absent |
| `scripts/programme_subgraphs.py` | programme-induced sub-graphs and the cluster-versus-programme comparison |
| `scripts/l1_all_candidates.py` | the aggregate graph before any link, after the eight, and after all fourteen |
| `scripts/results_tables.py` | per-case distances, marginal contributions, leave-one-problem-out |
| `scripts/semester_gap.py` | semester separation of the 34 cross-course edges |
| `scripts/exhaustive_check.py` | exhaustive enumeration of all C(14,8) = 3,003 subsets |
| `scripts/pool_check.py` | the candidate pool of 14 versus the pruned pool of 13 |
| `scripts/make_figures.py` | `figs/*.png` |
| `coding_study/fleiss_kappa.py` | Fleiss' κ for the four labels, the binary decision and the kind of connection, with bootstrap confidence intervals |

### Reliability study

`coding_study/sample_pairs.csv` holds the 60 sampled pairs with the three
completed code sets (`coder_1` … `coder_3`). The columns carry knowledge-point ids
only; `sample_pairs_named.csv` adds the readable labels.

```bash
python coding_study/fleiss_kappa.py      # writes kappa_results.md and .json
```

Current values: four labels κ = 0.707 [0.588, 0.810]; binary κ = 0.720
[0.572, 0.850]; kind of connection κ = 0.760 [0.587, 0.900] on the 37 pairs all
three coders called related; 42 of 60 pairs unanimous.

To collect a fresh round, `scripts/export_data.py` writes
`coding_study/sample_pairs_template.csv` — labels blank, no frame column, so that
coders cannot see whether the graph already contains the edge. Each coder fills
only their own column. `merge_coder_files.py` merges three separate files by
`pair_id` and refuses unknown labels; `make_named_pairs.py` adds readable names for
coders who prefer titles to ids.

### Data notes

- Course codes: `MA` Advanced Mathematics, `LA` Linear Algebra, `PR` Probability
  and Statistics, `FUN` Complex Analysis, `OPT` Optimization, `MAT` Matrix
  Analysis, `STO` Stochastic Processes, `NUM` Numerical Methods, `GRP` Graph Theory
  and Network Optimization, `INF` Information Theory, `MLM` Mathematical
  Foundations of Artificial Intelligence.
- Knowledge points are textbook sections. `name` is in Chinese because the coded
  material is; the ids are language-neutral and are what the paper refers to.
- `MA.12.2–FUN.3` is retained in the fourteen-candidate pool as a definitional
  rather than instructional link. It is never selected, and
  `scripts/pool_check.py` shows that removing it changes neither the selected set
  nor the objective.
- Distances are computed on the undirected graph induced by the coded edges.

<a id="license"></a>
## 📄 License

Code: MIT (`LICENSE`). Data, codebook and coding sheets: CC BY 4.0
(`LICENSE-DATA`).

<a id="citation"></a>
## 📚 Citation

See `CITATION.cff`. The archived snapshot receives a DOI on deposit; until then,
cite the repository URL and the commit hash.
