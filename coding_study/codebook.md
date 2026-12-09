# Coding manual (full version)

This is the complete coding manual for the knowledge-point network. Appendix A of the manuscript
reproduces an excerpt; this file is the version used in training the coders and in the reliability
study.

## 1. Unit of analysis

A **knowledge point** is the smallest unit that can be taught in a single class session and assessed
by a single exercise:

- a definition together with its immediate properties,
- a theorem together with its hypothesis,
- a procedure together with its conditions of application.

Not knowledge points: chapter headings, whole sections, worked examples, exercises. Where a
textbook treats the same object twice under different names, one node is created and both labels are
recorded as aliases.

The graph is built on eleven courses: three compulsory mathematics courses (Advanced Mathematics,
semesters 1–2; Linear Algebra, semester 1; Probability and Statistics, semester 4) and eight
supplementary courses (Complex Analysis, Optimization Methods, Matrix Analysis, Stochastic
Processes, Numerical Methods, Graph Theory, Information Theory, Mathematical Foundations of
Artificial Intelligence). 170 knowledge points, 235 edges.

## 2. Edge conditions

An edge is recorded between two knowledge points if and only if at least one of the following holds,
and the condition used is recorded with the edge:

1. **Prerequisite.** The syllabus or textbook states that one is required before the other, or the
   exposition of the later one explicitly invokes the result of the earlier one.
2. **Same structure.** The two denote the same mathematical structure in two courses, so that
   recognising one is necessary for understanding the other. Example: the inner-product structure
   behind both Gram–Schmidt orthogonalisation and Fourier coefficients.
3. **Requirement** (labelled *tool–application* below). At least one of the twelve engineering
   problems requires both, and the instructors confirmed that the later of the two is not taught
   before the earlier.

Excluded: edges that express only a resemblance of names; duplicates already implied by another edge
(Fourier series and Fourier transform are connected once, at the level of the courses in which each
is introduced).

## 3. Labels for the reliability study

Each sampled pair receives exactly one label. Use these strings verbatim in `sample_pairs.csv`:

| Label | Meaning | Corresponds to |
|---|---|---|
| `prerequisite` | One must be learned before the other; the later one invokes the earlier result. | condition 1 |
| `same-structure` | Same mathematical object in two courses, two vocabularies. | condition 2 |
| `tool-application` | An engineering problem uses both, and the order is fixed by the timetable. | condition 3 |
| `no-relation` | None of the above. Includes mere notational resemblance. | — |

Decision order: test conditions 1 → 2 → 3; the first that holds determines the label. If two hold,
record the one with the lower number (prerequisite dominates). If the pair is an existing edge, the
label must reproduce the condition recorded for that edge; a mismatch is itself a finding and is
logged, not silently corrected.

## 4. Procedure

1. Draw the sample: `python ../export_data.py` writes `sample_pairs.csv` (60 pairs, stratified by
   course-pair type, seed 20261209). Any redraw changes the sample; report the seed used.
2. Each coder fills `coder_1`, `coder_2`, `coder_3` **independently**, without seeing the other
   columns. The file must not be stored on a shared drive until all three are complete.
3. Disagreements are listed and resolved in a single joint session. The adjudicated label is the one
   carried into the graph, and the disagreement log is kept, so the pre-adjudication agreement can
   be recomputed.
4. Compute agreement: `python fleiss_kappa.py`. It writes `kappa_results.md` with the statistic, a
   95% bootstrap CI (5000 resamples over pairs) and paste-ready sentences for Section 3.8 and the
   abstract.
5. Paste the numbers. Do not round up, and do not redraw the sample if the value is low: a low
   kappa is reported with the labels that diverge, and its consequence is discussed in the
   Limitations.

## 5. Worked boundary decisions

- **Included, condition 2.** "Eigenvalue" in Linear Algebra and "characteristic root of a difference
  equation" in Numerical Methods: one structure, two vocabularies, and the second is unintelligible
  without the first.
- **Included, condition 1.** Taylor expansion in Advanced Mathematics and truncation-error analysis
  in Numerical Methods.
- **Excluded.** "Matrix" in Linear Algebra and "channel matrix" in Information Theory as such: the
  shared word does not make the second unintelligible without the first; the edge that matters runs
  from matrix decomposition to channel capacity, not from the word.
- **Excluded.** Two chapters of the same course connected only by the order of the textbook.
