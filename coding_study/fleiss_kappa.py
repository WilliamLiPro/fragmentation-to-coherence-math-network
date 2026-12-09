# -*- coding: utf-8 -*-
"""Reliability of the knowledge-point coding rule, with bootstrap confidence intervals.

Input : sample_pairs.csv   -- 60 pairs, columns coder_1..coder_3 filled in independently
        sample_frames.csv  -- which frame each pair was drawn from (analysis only; raters never
                              saw it, so the coding is blind to what the graph already asserts)
Output: kappa_results.md / kappa_results.json -- paste-ready sentences for Section 3.8 and the
        abstract, plus three statistics rather than one:

        (1) kappa over the four labels                      -- how well the full rule reproduces
        (2) kappa over related vs no-relation (binary)        -- the decision that builds the graph
        (3) kappa over the three related labels, restricted   -- how well coders separate the kinds
            to pairs all three called related                    once they agree something is there

Statistic (3) matters because the graph needs the *kind* of a connection to justify a link; a
high (2) with a low (3) would mean coders agree a connection exists but not what it is.

Run:  python fleiss_kappa.py
"""
from __future__ import annotations

import csv
import json
import random
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
LABELS = ["prerequisite", "same-structure", "tool-application", "no-relation"]
RELATED = ["prerequisite", "same-structure", "tool-application"]
CODER_COLS = ["coder_1", "coder_2", "coder_3"]
B = 5000
SEED = 20261209

BANDS = [(0.81, "almost perfect"), (0.61, "substantial"), (0.41, "moderate"),
         (0.21, "fair"), (0.00, "slight")]


def fleiss(rows, labels):
    """rows: list of per-subject label lists. Returns (kappa, p_bar, p_e, counts, p_j)."""
    K = len(labels)
    n = len(rows[0])
    N = len(rows)
    counts = [[r.count(l) for l in labels] for r in rows]
    P = [(sum(c * c for c in row) - n) / (n * (n - 1)) for row in counts]
    p_bar = sum(P) / N
    totals = [sum(row[j] for row in counts) for j in range(K)]
    p_j = [t / (N * n) for t in totals]
    p_e = sum(x * x for x in p_j)
    if p_e == 1:
        return None, p_bar, p_e, counts, p_j
    return (p_bar - p_e) / (1 - p_e), p_bar, p_e, counts, p_j


def boot_ci(rows, labels, rng):
    N = len(rows)
    boot = []
    for _ in range(B):
        s = [rows[rng.randrange(N)] for _ in range(N)]
        k, *_ = fleiss(s, labels)
        if k is not None:
            boot.append(k)
    boot.sort()
    if not boot:
        return float("nan"), float("nan")
    return boot[int(0.025 * len(boot))], boot[max(int(0.975 * len(boot)) - 1, 0)]


def main():
    src = HERE / "sample_pairs.csv"
    if not src.exists():
        raise SystemExit(f"{src.name} not found; run ../export_data.py first")

    recs, dropped = [], []
    with src.open(encoding="utf-8-sig", newline="") as f:
        for rec in csv.DictReader(f):
            labels = [rec.get(c, "").strip() for c in CODER_COLS]
            if all(l in LABELS for l in labels):
                recs.append({"pair_id": rec["pair_id"], "labels": labels})
            else:
                dropped.append(rec.get("pair_id", "?"))

    if not recs:
        raise SystemExit("No fully labelled rows. Fill coder_1..coder_3 for each pair with one "
                         "of: " + ", ".join(LABELS))

    rows4 = [r["labels"] for r in recs]
    N = len(rows4)
    rng = random.Random(SEED)

    k4, pb4, pe4, c4, pj4 = fleiss(rows4, LABELS)
    lo4, hi4 = boot_ci(rows4, LABELS, rng)

    rows2 = [["rel" if l in RELATED else "none" for l in r["labels"]] for r in recs]
    k2, pb2, pe2, c2, pj2 = fleiss(rows2, ["rel", "none"])
    lo2, hi2 = boot_ci(rows2, ["rel", "none"], rng)
    pabak = 2 * pb4 - 1

    # (3) kind-of-connection, restricted to pairs all three coders called related
    rest = [[l for l in r["labels"]] for r in recs
            if all(l in RELATED for l in r["labels"])]
    k3 = lo3 = hi3 = None
    if len(rest) >= 5:
        k3, pb3, pe3, _, pj3 = fleiss(rest, RELATED)
        lo3, hi3 = boot_ci(rest, RELATED, random.Random(SEED))
    unanimous = sum(1 for r in rows4 if len(set(r)) == 1)
    band = next((name for cut, name in BANDS if k4 >= cut), "poor")

    # agreement per frame: does blind coding recover what the graph asserts?
    frames = {}
    fc = HERE / "sample_frames.csv"
    if fc.exists():
        frames = {r["pair_id"]: r["frame"] for r in csv.DictReader(fc.open(encoding="utf-8-sig"))}
    expect = {"existing_cross": "rel", "existing_internal": "rel",
              "candidate_link": "rel", "near_miss": "none", "random_non_edge": "none"}
    per_frame = []
    if frames:
        by = {}
        for r in recs:
            fr = frames.get(r["pair_id"])
            if fr:
                by.setdefault(fr, []).append(r["labels"])
        for fr, lab in by.items():
            maj = Counter("rel" if l in RELATED else "none" for row in lab for l in row).most_common(1)[0][0]
            per_frame.append({
                "frame": fr, "n": len(lab),
                "unanimous": sum(1 for row in lab if len(set(row)) == 1),
                "majority": maj, "expected": expect.get(fr, "?"),
                "matches": "yes" if maj == expect.get(fr) else "no",
                "label_mix": dict(Counter(l for row in lab for l in row).most_common()),
            })

    lines = ["# Inter-coder reliability\n",
             f"- Pairs analysed: **{N}** (dropped for missing or invalid labels: {len(dropped)}"
             + ("; ids " + ", ".join(dropped) if dropped else "") + ")",
             f"- Coders per pair: {len(CODER_COLS)}",
             f"- **Four-label kappa = {k4:.3f}**, 95% bootstrap CI [{lo4:.3f}, {hi4:.3f}]"
             f" ({B} resamples over pairs); P-bar = {pb4:.3f}, P-e = {pe4:.3f}; "
             f"PABAK = {pabak:.3f}",
             f"- **Binary (related vs none) kappa = {k2:.3f}**, CI [{lo2:.3f}, {hi2:.3f}]",
             (f"- **Kind-of-connection kappa = {k3:.3f}**, CI [{lo3:.3f}, {hi3:.3f}], "
              f"restricted to {len(rest)} pairs all three called related"
              if k3 is not None else
              f"- Kind-of-connection kappa not computed: only {len(rest)} pairs with all three "
              "coders agreeing on 'related'"),
             f"- Unanimous on all three coders: {unanimous}/{N} = {unanimous / N:.1%}",
             f"- Landis & Koch band (four labels): **{band}**", ""]

    lines.append("## Label distribution\n")
    lines.append("| Label | Pairs all three assigned | Pairs at least one assigned | Marginal share |")
    lines.append("|---|---|---|---|")
    for j, lab in enumerate(LABELS):
        all3 = sum(1 for row in c4 if row[j] == 3)
        any1 = sum(1 for row in c4 if row[j] > 0)
        lines.append(f"| {lab} | {all3} | {any1} | {pj4[j]:.3f} |")

    if per_frame:
        lines.append("\n## Blind coding against the frame (descriptive, not a kappa)\n")
        lines.append("| Frame | n | Unanimous | Majority verdict | Frame implies | Recovers it |")
        lines.append("|---|---|---|---|---|---|")
        for d in per_frame:
            lines.append(f"| {d['frame']} | {d['n']} | {d['unanimous']} | {d['majority']} "
                         f"| {d['expected']} | {d['matches']} |")
        lines.append("\nEvery existing edge, candidate link, near miss and random non-edge was "
                     "coded knowing neither the frame nor the other coders' labels.")

    lines += ["\n## Manuscript sentences\n", "Section 3.8:\n",
              f"> The coding rule was tested on {N} knowledge-point pairs, drawn as five "
              f"frame-stratified samples: {', '.join(f'{d['n']} {d['frame'].replace('_', ' ')}' for d in per_frame) if per_frame else 'stratified by frame'}. "
              f"Coders saw the two knowledge points, their courses and nothing else, so the coding "
              f"was blind to which pairs the graph already links. Agreement on the four labels was "
              f"$\\kappa = {k4:.2f}$ (95\\% bootstrap CI [{lo4:.2f}, {hi4:.2f}], {N} pairs); on the "
              f"binary decision of whether a connection exists at all, $\\kappa = {k2:.2f}$; on the "
              f"kind of connection, restricted to pairs all three coders called related "
              f"($n = {len(rest)}$), $\\kappa = {k3:.2f}$. Unanimity was reached on "
              f"{unanimous / N:.0%} of pairs.\n",
              "Abstract:\n",
              f"> ... coded independently by three subject experts (Fleiss' "
              f"$\\kappa = {k2:.2f}$ on whether a connection exists, {k3:.2f} on its kind).\n"]

    if k4 < 0.61:
        lines += ["\n## Warning\n",
                  f"Four-label kappa = {k4:.3f} is below 0.61. Report it as it stands, name the "
                  "labels that produced the disagreement (table above), and say in Limitations "
                  "that those edge types carry more coding uncertainty; do not round up or redraw "
                  "the sample."]

    (HERE / "kappa_results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (HERE / "kappa_results.json").write_text(json.dumps({
        "n_pairs": N, "dropped": dropped,
        "kappa_four_label": k4, "ci95_four_label": [lo4, hi4],
        "kappa_binary": k2, "ci95_binary": [lo2, hi2],
        "kappa_kind": k3, "ci95_kind": [lo3, hi3], "n_related_unanimous": len(rest),
        "p_bar": pb4, "p_e": pe4, "pabak": pabak, "unanimous": unanimous, "band": band,
        "label_distribution": dict(zip(LABELS, pj4)),
        "frames": per_frame,
    }, indent=2), encoding="utf-8")
    print("\n".join(lines[:9]))
    print(f"\nwritten to kappa_results.md")


if __name__ == "__main__":
    main()
