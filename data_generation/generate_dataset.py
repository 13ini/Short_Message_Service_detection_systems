"""
data_generation/generate_dataset.py
=====================================
Expands data/sms_dataset.csv from 138 real-labelled rows to a larger,
class-balanced dataset by adding template-generated synthetic rows
grounded in real reported Kathmandu/Nepal SMS-scam patterns.

Run:
    python data_generation/generate_dataset.py

Output:
    data/sms_dataset.csv            <- new expanded dataset (used by training)
    data/sms_dataset_v3_original.csv <- untouched backup of the original 138 rows
    data_generation/report.txt       <- class-balance report for the methodology writeup

Schema (adds two columns vs. the original file):
    id, message, language, label, scam_type, risk_level, template_id, source
    - template_id: for real rows -> "real_<id>" (each an independent, singleton
      group). For synthetic rows -> the generating template's id (shared by
      every slot-filled variant of that template).
    - source: "real" or "synthetic" — kept for transparency/auditability.

This script is idempotent: re-running it always regenerates from the
original 138-row backup (never from a previously-expanded output file), so
running it twice in a row does not compound synthetic rows on synthetic
rows.
"""

import os
import sys
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from templates import build_dataset  # noqa: E402

DATA_PATH = os.path.join(ROOT, "data", "sms_dataset.csv")
BACKUP_PATH = os.path.join(ROOT, "data", "sms_dataset_v3_original.csv")
REPORT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report.txt")

TARGET_SCAM_PER_TYPE = 48   # 5 types x 48 = 240 scam rows
TARGET_LEGIT = 360          # 240 + 360 = 600 total (before dedup)
SEED = 42


def main():
    # ── Load the original real dataset (always from the backup if one
    #    already exists, so re-running this script is idempotent and never
    #    treats a previously-generated expanded file as "real" data) ───────
    if os.path.exists(BACKUP_PATH):
        real_df = pd.read_csv(BACKUP_PATH)
        print(f"Loaded {len(real_df)} real rows from existing backup {BACKUP_PATH}")
    else:
        real_df = pd.read_csv(DATA_PATH)
        real_df.to_csv(BACKUP_PATH, index=False)
        print(f"Backed up original {len(real_df)}-row dataset to {BACKUP_PATH}")

    real_df = real_df.copy()
    real_df["template_id"] = real_df["id"].apply(lambda i: f"real_{i}")
    real_df["source"] = "real"

    # ── Generate synthetic rows ────────────────────────────────────────────
    synth_rows = build_dataset(
        target_scam_per_type=TARGET_SCAM_PER_TYPE,
        target_legit=TARGET_LEGIT,
        seed=SEED,
    )
    synth_df = pd.DataFrame(synth_rows)

    # ── Merge, re-number ids, dedupe exact-text duplicates ────────────────
    combined = pd.concat([real_df, synth_df], ignore_index=True, sort=False)
    before = len(combined)
    combined = combined.drop_duplicates(subset=["message"], keep="first").reset_index(drop=True)
    after = len(combined)
    if before != after:
        print(f"Dropped {before - after} exact-duplicate messages")

    combined["id"] = range(1, len(combined) + 1)
    combined = combined[
        ["id", "message", "language", "label", "scam_type", "risk_level", "template_id", "source"]
    ]

    combined.to_csv(DATA_PATH, index=False)
    print(f"Wrote {len(combined)} rows to {DATA_PATH}")

    # ── Balance report ──────────────────────────────────────────────────────
    lines = []
    lines.append(f"TOTAL ROWS: {len(combined)}  (real={sum(combined.source=='real')}, "
                 f"synthetic={sum(combined.source=='synthetic')})\n")
    lines.append("label:\n" + combined["label"].value_counts().to_string() + "\n")
    lines.append("language:\n" + combined["language"].value_counts().to_string() + "\n")
    lines.append("scam_type (Scam rows only):\n" +
                 combined[combined.label == "Scam"]["scam_type"].value_counts().to_string() + "\n")
    lines.append("risk_level:\n" + combined["risk_level"].value_counts().to_string() + "\n")
    lines.append("risk_level within Scam rows:\n" +
                 combined[combined.label == "Scam"]["risk_level"].value_counts().to_string() + "\n")
    lines.append(f"\nUnique template_id groups: {combined['template_id'].nunique()}")

    report = "\n".join(lines)
    print("\n" + report)
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(report)


if __name__ == "__main__":
    main()
