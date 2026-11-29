"""analysis.py - NumPy + Pandas analysis (groupby, pivot tables, trend, correlation)."""
import numpy as np
import pandas as pd


def monthly_series(df):
    return df.groupby("month")["people_reached"].sum()


def linear_trend(series):
    """NumPy least-squares line through monthly reach. Returns (slope, intercept)."""
    x = np.arange(len(series))
    slope, intercept = np.polyfit(x, series.to_numpy(), 1)
    return float(slope), float(intercept)


def group_summary(df, col):
    out = df.groupby(col).agg(people_reached=("people_reached", "sum"),
                              avg_coverage=("coverage_pct", "mean"),
                              budget=("budget_inr", "sum"),
                              cost_per_person=("cost_per_person", "median")).round(1)
    return out


def seasonality_table(df):
    pt = df.pivot_table(index="campaign_type", columns=df["date"].dt.month,
                        values="people_reached", aggfunc="sum")
    pt.columns = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][:pt.shape[1]]
    return pt


def key_metrics(df):
    """Return a dict (name -> value) of headline numbers."""
    monthly = monthly_series(df)
    slope, _ = linear_trend(monthly)
    yearly = df.groupby("year")["people_reached"].sum()
    by_area = group_summary(df[df["area_type"] != "Unknown"], "area_type")
    by_camp = group_summary(df, "campaign_type")
    by_dist = group_summary(df, "district")
    return {
        "records": int(len(df)),
        "total_people_reached": int(df["people_reached"].sum()),
        "total_vaccinations": int(df["vaccinations_given"].sum()),
        "total_budget_inr": int(df["budget_inr"].sum()),
        "avg_coverage_pct": round(float(np.mean(df["coverage_pct"])), 1),
        "median_cost_per_person": round(float(np.median(df["cost_per_person"].dropna())), 1),
        "trend_people_per_month": round(slope, 1),
        "sessions_reach_corr": round(float(np.corrcoef(df["sessions_held"], df["people_reached"])[0, 1]), 2),
        "yoy_growth_pct": round(float((yearly.loc[2025] - yearly.loc[2024]) / yearly.loc[2024] * 100), 1),
        "peak_month": monthly.idxmax().strftime("%b %Y"),
        "top_district": by_dist["people_reached"].idxmax(),
        "top_campaign": by_camp["people_reached"].idxmax(),
        "cheapest_campaign": by_camp["cost_per_person"].idxmin(),
        "costliest_campaign": by_camp["cost_per_person"].idxmax(),
        "urban_cov": float(by_area.loc["Urban", "avg_coverage"]),
        "rural_cov": float(by_area.loc["Rural", "avg_coverage"]),
        "tribal_cov": float(by_area.loc["Tribal", "avg_coverage"]),
        "district_cov_min": float(by_dist["avg_coverage"].min()),
        "district_cov_max": float(by_dist["avg_coverage"].max()),
    }
