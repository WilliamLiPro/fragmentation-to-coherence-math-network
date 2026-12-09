#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run every analysis and check in this repository, in dependency order.

    python run_all.py            # full pipeline
    python run_all.py --quick    # skip the two exhaustive checks (~10 s)

Each step is a separate process; the run stops at the first failure and prints
the command that failed. Exit code 0 means every step ran and every check in
check_results.py passed.
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = sys.executable

STEPS = [
    ("export data from the coded graph", ["scripts/export_data.py"]),
    ("verify headline numbers from the CSVs alone", ["verify_from_csv.py"]),
    ("programme-induced sub-graphs (L1-L4)", ["scripts/programme_subgraphs.py"]),
    ("supply graph before/after/during the intervention", ["scripts/l1_all_candidates.py"]),
    ("per-case distances and leave-one-out tables", ["scripts/results_tables.py"]),
    ("semester separation of cross-course edges", ["scripts/semester_gap.py"]),
    ("exhaustive check over all 3,003 subsets", ["scripts/exhaustive_check.py"]),
    ("candidate pool: 14 versus pruned 13", ["scripts/pool_check.py"]),
    ("inter-coder reliability", ["coding_study/fleiss_kappa.py"]),
    ("figures", ["scripts/make_figures.py"]),
]

QUICK_SKIP = {"exhaustive_check.py", "pool_check.py"}


def run(script: list[str], label: str) -> float:
    print(f"\n=== {label} ===", flush=True)
    print("$ python " + " ".join(script), flush=True)
    t0 = time.perf_counter()
    proc = subprocess.run([PY, "-X", "utf8", *script], cwd=ROOT)
    dt = time.perf_counter() - t0
    if proc.returncode != 0:
        sys.exit(f"\nFAILED: {label} (exit {proc.returncode}); "
                 f"re-run with: python {' '.join(script)}")
    print(f"--- ok ({dt:.1f} s)", flush=True)
    return dt


def main() -> None:
    quick = "--quick" in sys.argv
    t0 = time.perf_counter()
    for label, script in STEPS:
        if quick and Path(script[0]).name in QUICK_SKIP:
            print(f"\n=== {label} --- skipped (--quick) ===")
            continue
        run(script, label)

    print("\n=== verify artefacts ===")
    run(["check_results.py"], "check_results.py")
    print(f"\nAll steps passed in {time.perf_counter() - t0:.1f} s.")


if __name__ == "__main__":
    main()
