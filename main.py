"""main.py - runs the whole project: generate data (if missing) -> clean -> analyse -> charts.

Project : Public Health Outreach Trend Analysis (P4)      Group: G02
Members : Sohel Pathan (FM1125), Jayesh Deshmukh (FM1217)
Run     : python main.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd
import generate_data
import cleaning
import analysis
import visuals

RAW = ROOT / "data" / "health_outreach_raw.csv"
CLEAN = ROOT / "data" / "health_outreach_clean.csv"
OUT = ROOT / "outputs"


def main():
    print("=" * 60)
    print(" PUBLIC HEALTH OUTREACH TREND ANALYSIS  |  Group G02 | P4")
    print("=" * 60)
    if not RAW.exists():
        generate_data.main(RAW)
    raw = pd.read_csv(RAW, dtype={"worker_contact": str})
    print(f"\n[1/4] Loaded raw data: {raw.shape[0]} rows x {raw.shape[1]} columns")

    df, report = cleaning.clean(raw)
    df.to_csv(CLEAN, index=False)
    print("\n[2/4] Cleaning report (regex + pandas):")
    print(report)

    metrics = analysis.key_metrics(df)
    OUT.mkdir(exist_ok=True)
    (OUT / "metrics.json").write_text(json.dumps({**metrics, "cleaning": report.counts}, indent=2))
    for col in ("campaign_type", "district", "area_type"):
        analysis.group_summary(df, col).to_csv(OUT / f"summary_by_{col}.csv")
    print("\n[3/4] Key metrics:")
    for k, v in metrics.items():
        print(f"  {k:<26}: {v:,}" if isinstance(v, int) else f"  {k:<26}: {v}")
    print("\n  Reach by campaign:")
    print(analysis.group_summary(df, "campaign_type")[["people_reached", "avg_coverage", "cost_per_person"]].to_string())

    files = visuals.make_all(df, OUT / "charts")
    print(f"\n[4/4] Saved {len(files)} charts to outputs/charts/:")
    for f in files:
        print("   -", f)
    print("\nDone.")


if __name__ == "__main__":
    main()
