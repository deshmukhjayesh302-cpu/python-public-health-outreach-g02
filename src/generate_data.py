"""generate_data.py - builds a SYNTHETIC public health outreach dataset (not official data).
Messy on purpose: mixed date formats, currency symbols in budget, messy phone numbers,
bad record IDs, text-case problems, missing values, duplicates, impossible values."""
import random
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)
random.seed(SEED)

DISTRICTS = ["Pune", "Nashik", "Nagpur", "Aurangabad", "Kolhapur", "Solapur"]
AREAS = ["Urban", "Rural", "Tribal"]
CAMPAIGNS = ["Immunization Drive", "Health Awareness", "Maternal Care Camp",
             "Nutrition Program", "Screening Camp"]
BASE = {"Immunization Drive": 140, "Health Awareness": 90, "Maternal Care Camp": 70,
        "Nutrition Program": 80, "Screening Camp": 60}
AREA_FACTOR = {"Urban": 1.15, "Rural": 1.0, "Tribal": 0.8}
AREA_COV = {"Urban": 1.0, "Rural": 0.88, "Tribal": 0.80}
GROUPS = {"Immunization Drive": "children", "Health Awareness": "people", "Maternal Care Camp": "women",
          "Nutrition Program": "children", "Screening Camp": "adults"}


def make_phone():
    return str(rng.choice([6, 7, 8, 9])) + "".join(str(d) for d in rng.integers(0, 10, 9))


def build():
    rows, rid = [], 1
    for m in pd.date_range("2024-01-01", "2025-12-01", freq="MS"):
        for d in DISTRICTS:
            for a in AREAS:
                for c in CAMPAIGNS:
                    if rng.random() < 0.55:
                        continue
                    season = 1.0
                    if c == "Immunization Drive" and m.month in (3, 10, 11, 12):
                        season = 1.35
                    if c == "Health Awareness" and m.month in (4, 9):
                        season = 1.30
                    if m.month in (6, 7, 8):
                        season *= 0.85
                    growth = 1 + 0.015 * ((m.year - 2024) * 12 + m.month)
                    sessions = int(rng.integers(2, 9))
                    target = int(sessions * BASE[c] * AREA_FACTOR[a] * rng.uniform(0.9, 1.3))
                    reached = int(target * season * growth * AREA_COV[a] * rng.uniform(0.6, 0.9))
                    vacc = int(reached * rng.uniform(0.55, 0.85)) if c == "Immunization Drive" else 0
                    notes = (f"{c} at PHC sector {int(rng.integers(1, 9))}. {reached:,} {GROUPS[c]} reached "
                             f"over {sessions} sessions. Follow-up in {int(rng.integers(1, 5))} weeks.")
                    rows.append([f"OUT{rid:05d}", m.replace(day=int(rng.integers(1, 28))), d, a, c, sessions,
                                 int(rng.integers(3, 15)), target, reached, vacc,
                                 int(sessions * rng.integers(3500, 7500)), make_phone(), notes])
                    rid += 1
    return pd.DataFrame(rows, columns=["record_id", "date", "district", "area_type", "campaign_type",
                                       "sessions_held", "health_workers", "target_population", "people_reached",
                                       "vaccinations_given", "budget_inr", "worker_contact", "notes"])


def make_messy(df):
    n = len(df)
    # dates in 3 formats
    dts = pd.to_datetime(df["date"])
    fmt = rng.choice(3, size=n, p=[0.82, 0.10, 0.08])
    df["date"] = [dt.strftime(["%Y-%m-%d", "%d/%m/%Y", "%d %b %Y"][f]) for dt, f in zip(dts, fmt)]
    # budget with currency symbols
    styles = ["{:d}", "\u20b9{:,}", "Rs. {:d}", "INR {:,}", "{:d}/-"]
    df["budget_inr"] = [random.choice(styles).format(int(b)) for b in df["budget_inr"]]
    # phones in odd formats / invalid
    def mess_phone(p):
        r = random.random()
        if r < 0.40: return p
        if r < 0.60: return f"+91-{p[:5]}-{p[5:]}"
        if r < 0.75: return f"{p[:5]} {p[5:]}"
        if r < 0.85: return "0" + p
        if r < 0.92: return f"+91 {p}"
        return random.choice(["12345", "98-76", "N/A", "abcd"])
    df["worker_contact"] = [mess_phone(p) for p in df["worker_contact"]]
    # bad record ids
    idx = rng.choice(n, size=int(n * 0.04), replace=False)
    df.loc[idx, "record_id"] = [random.choice([r.lower(), f" {r} ", r.replace("OUT", "OUT-")]) for r in df.loc[idx, "record_id"]]
    # text issues
    idx = rng.choice(n, size=int(n * 0.05), replace=False)
    df.loc[idx, "district"] = df.loc[idx, "district"].str.upper()
    idx = rng.choice(n, size=int(n * 0.04), replace=False)
    df.loc[idx, "campaign_type"] = "  " + df.loc[idx, "campaign_type"].str.lower() + " "
    # missing values
    for col, frac in [("people_reached", 0.03), ("health_workers", 0.04), ("area_type", 0.02), ("notes", 0.0)]:
        if frac:
            df[col] = df[col].astype(object) if col == "area_type" else df[col].astype(float)
            df.loc[rng.choice(n, size=int(n * frac), replace=False), col] = np.nan
    # duplicates
    df = pd.concat([df, df.sample(int(n * 0.03), random_state=1)], ignore_index=True)
    # impossible values
    bad = rng.choice(len(df), size=5, replace=False)
    df.loc[bad[:2], "people_reached"] = -50
    df.loc[bad[2:], "people_reached"] = 99999
    return df.sample(frac=1, random_state=7).reset_index(drop=True)


def main(out=None):
    out = Path(out) if out else Path(__file__).resolve().parent.parent / "data" / "health_outreach_raw.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    df = make_messy(build())
    df.to_csv(out, index=False)
    print(f"[generate_data] saved {len(df)} raw rows -> {out}")
    return out


if __name__ == "__main__":
    main()
