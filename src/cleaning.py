"""cleaning.py - regex-based cleaning and validation of the raw outreach data.

Regular expressions used (all compiled below):
  RE_RECORD_ID  validate / repair record IDs        e.g. ' out-00012 ' -> OUT00012
  RE_PHONE      validate Indian mobile numbers       e.g. '+91-98765-43210' -> 9876543210
  RE_MONEY      strip currency symbols from budget   e.g. 'Rs. 14,500', '14500/-' -> 14500
  RE_DATE_*     detect which of 3 date formats       ISO, DD/MM/YYYY, '12 Mar 2024'
  RE_NOTE_COUNT extract people reached from notes    '337 people reached' -> 337
  RE_SPACES     collapse repeated whitespace
"""
import re
from dataclasses import dataclass, field
import numpy as np
import pandas as pd

RE_RECORD_ID = re.compile(r"^OUT\d{5}$")
RE_PHONE = re.compile(r"^(?:\+?91)?0?([6-9]\d{9})$")
RE_MONEY = re.compile(r"^(?:\u20b9|Rs\.?|INR)?\s*([\d,]+(?:\.\d+)?)\s*(?:/-)?$", re.IGNORECASE)
RE_DATE_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
RE_DATE_DMY = re.compile(r"^\d{2}/\d{2}/\d{4}$")
RE_DATE_TEXT = re.compile(r"^\d{1,2} [A-Za-z]{3} \d{4}$")
RE_NOTE_COUNT = re.compile(r"([\d,]+)\s+(?:children|people|women|adults|infants)\s+reached", re.IGNORECASE)
RE_SPACES = re.compile(r"\s+")

VALID_DISTRICTS = {"Pune", "Nashik", "Nagpur", "Aurangabad", "Kolhapur", "Solapur"}   # set
VALID_AREAS = ("Urban", "Rural", "Tribal")                                           # tuple
NUMERIC_COLS = ["people_reached", "health_workers"]                                  # list


@dataclass
class CleaningReport:
    """Bonus (class): collects what the cleaning step did."""
    counts: dict = field(default_factory=dict)

    def add(self, key, value):
        self.counts[key] = int(value)

    def __str__(self):
        return "\n".join(f"  {k:<32}: {v}" for k, v in self.counts.items())


def fix_record_id(value):
    """' out-00012 ' -> 'OUT00012'; returns NaN if it still is not valid."""
    if not isinstance(value, str):
        return np.nan
    cleaned = re.sub(r"[\s\-]", "", value).upper()
    return cleaned if RE_RECORD_ID.match(cleaned) else np.nan


def fix_phone(value):
    """Keep only digits/plus, then validate with RE_PHONE; invalid -> NaN."""
    if not isinstance(value, str):
        return np.nan
    m = RE_PHONE.match(re.sub(r"[^\d+]", "", value))
    return m.group(1) if m else np.nan


def fix_money(value):
    """'INR 14,500' / 'Rs. 14500' / '14500/-' / chr(8377)14,500 -> 14500.0"""
    m = RE_MONEY.match(str(value).strip())
    return float(m.group(1).replace(",", "")) if m else np.nan


def parse_date(value):
    """Choose the right format using regex, then parse."""
    s = str(value).strip()
    if RE_DATE_ISO.match(s):
        return pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    if RE_DATE_DMY.match(s):
        return pd.to_datetime(s, format="%d/%m/%Y", errors="coerce")
    if RE_DATE_TEXT.match(s):
        return pd.to_datetime(s, format="%d %b %Y", errors="coerce")
    return pd.NaT


def count_from_note(note):
    """Pull 'N people reached' out of free text; None if absent."""
    if not isinstance(note, str):
        return np.nan
    m = RE_NOTE_COUNT.search(note)
    return float(m.group(1).replace(",", "")) if m else np.nan


def clean(raw):
    """Run the full cleaning pipeline. Returns (clean_df, CleaningReport)."""
    rep = CleaningReport()
    df = raw.copy()
    rep.add("raw_rows", len(df))

    fixed_ids = df["record_id"].map(fix_record_id)
    rep.add("record_ids_repaired", (fixed_ids.notna() & (fixed_ids != df["record_id"])).sum())
    rep.add("record_ids_invalid_dropped", fixed_ids.isna().sum())
    df["record_id"] = fixed_ids
    df = df.dropna(subset=["record_id"])

    before = len(df)
    df = df.drop_duplicates(subset="record_id", keep="first")
    rep.add("duplicates_removed", before - len(df))

    df["date"] = df["date"].map(parse_date)
    rep.add("unparseable_dates_dropped", df["date"].isna().sum())
    df = df.dropna(subset=["date"])

    df["district"] = df["district"].astype(str).map(lambda s: RE_SPACES.sub(" ", s).strip().title())
    df["campaign_type"] = df["campaign_type"].astype(str).map(lambda s: RE_SPACES.sub(" ", s).strip().title())
    df["area_type"] = df["area_type"].fillna("Unknown").map(lambda s: str(s).strip().title())
    unknown = set(df["district"]) - VALID_DISTRICTS
    rep.add("unknown_district_labels", len(unknown))
    df = df[df["district"].isin(VALID_DISTRICTS)]

    has_symbol = ~df["budget_inr"].astype(str).str.fullmatch(r"\d+")
    rep.add("budget_symbols_stripped", has_symbol.sum())
    df["budget_inr"] = df["budget_inr"].map(fix_money)

    phones = df["worker_contact"].map(fix_phone)
    rep.add("invalid_phone_numbers", phones.isna().sum())
    df["worker_contact"] = phones.fillna("Unknown")

    # impossible values -> missing; then recover from notes with regex before using the median
    bad = (df["people_reached"] < 0) | (df["people_reached"] > 5 * df["target_population"])
    rep.add("impossible_values_flagged", bad.sum())
    df.loc[bad, "people_reached"] = np.nan
    note_counts = df["notes"].map(count_from_note)
    missing = df["people_reached"].isna()
    recovered = missing & note_counts.notna()
    df.loc[recovered, "people_reached"] = note_counts[recovered]
    rep.add("reach_recovered_from_notes", recovered.sum())

    rep.add("missing_numeric_before_median", df[NUMERIC_COLS + ["budget_inr"]].isna().sum().sum())
    for col in NUMERIC_COLS + ["budget_inr"]:
        df[col] = df[col].fillna(df.groupby("campaign_type")[col].transform("median"))
        df[col] = df[col].fillna(df[col].median()).round().astype(int)

    df["month"] = df["date"].dt.to_period("M").dt.to_timestamp()
    df["year"] = df["date"].dt.year
    df["coverage_pct"] = (df["people_reached"] / df["target_population"] * 100).round(1)
    df["cost_per_person"] = (df["budget_inr"] / df["people_reached"].replace(0, np.nan)).round(1)
    df = df.drop(columns=["notes"]).sort_values("date").reset_index(drop=True)
    rep.add("clean_rows", len(df))
    return df, rep
