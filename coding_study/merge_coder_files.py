# -*- coding: utf-8 -*-
"""Merge three independently filled coder files back into sample_pairs.csv.

Each coder file must contain at least the columns `pair_id` and one label column. The label
column is detected as the only column among coder_1/coder_2/coder_3 that is non-empty, or may be
named `label`. Rows are matched by `pair_id`, so a coder cannot shift the sample by deleting a row.

Usage:
    python merge_coder_files.py coder_1.csv coder_2.csv coder_3.csv
"""
from __future__ import annotations

import csv
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TARGET = HERE / "sample_pairs.csv"
LABELS = {"prerequisite", "same-structure", "tool-application", "no-relation"}
COLS = ["coder_1", "coder_2", "coder_3"]


def load_coder(path, slot):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise SystemExit(f"{path}: empty file")
    field = None
    for cand in COLS + ["label"]:
        if cand in rows[0] and any((r.get(cand) or "").strip() for r in rows):
            field = cand
            break
    if field is None:
        raise SystemExit(f"{path}: no filled label column found (expected one of {COLS + ['label']})")
    out = {}
    for r in rows:
        pid = (r.get("pair_id") or "").strip()
        val = (r.get(field) or "").strip()
        if not pid:
            continue
        if val and val not in LABELS:
            raise SystemExit(f"{path}: pair {pid} has label {val!r}; allowed: {sorted(LABELS)}")
        out[pid] = val
    filled = sum(1 for v in out.values() if v)
    print(f"{path}: column {field} -> slot {slot}, {filled}/{len(out)} pairs labelled")
    return out


def main(argv):
    if len(argv) != 4:
        raise SystemExit(__doc__)
    slots = [load_coder(p, c) for p, c in zip(argv[1:], COLS)]

    with TARGET.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    header = list(rows[0].keys())

    missing = []
    for r in rows:
        pid = r["pair_id"]
        for col, d in zip(COLS, slots):
            r[col] = d.get(pid, "")
        if not all(r[c] for c in COLS):
            missing.append(pid)

    shutil.copy2(TARGET, TARGET.with_suffix(".backup.csv"))
    with TARGET.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=header)
        w.writeheader()
        w.writerows(rows)

    print(f"\nwrote {TARGET.name}; backup at {TARGET.with_suffix('.backup.csv').name}")
    if missing:
        print(f"pairs still incomplete ({len(missing)}): {', '.join(missing)}")
        print("fleiss_kappa.py will drop and report these rows.")
    else:
        print("all pairs complete: run `python fleiss_kappa.py`")


if __name__ == "__main__":
    main(sys.argv)
