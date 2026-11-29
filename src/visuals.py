"""visuals.py - six Matplotlib/Seaborn charts saved as PNG files."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import analysis

sns.set_theme(style="whitegrid", palette="viridis")
plt.rcParams.update({"figure.dpi": 120, "axes.titleweight": "bold"})


def _save(fig, folder, name):
    fig.tight_layout()
    fig.savefig(Path(folder) / name, bbox_inches="tight")
    plt.close(fig)
    return name


def monthly_trend(df, folder):
    s = analysis.monthly_series(df)
    slope, intercept = analysis.linear_trend(s)
    x = np.arange(len(s))
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(s.index, s.values, marker="o", color="#2a788e", label="People reached")
    ax.plot(s.index, slope * x + intercept, "--", color="#d1495b", label=f"Trend (+{slope:.0f}/month)")
    ax.set(title="Monthly Health Outreach Reach (2024-2025)", xlabel="Month", ylabel="People reached")
    ax.legend(); fig.autofmt_xdate()
    return _save(fig, folder, "1_monthly_trend.png")


def campaign_reach(df, folder):
    d = analysis.group_summary(df, "campaign_type").sort_values("people_reached")
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(d.index, d["people_reached"], color=sns.color_palette("viridis", len(d)))
    for i, v in enumerate(d["people_reached"]):
        ax.text(v, i, f" {v:,}", va="center")
    ax.set(title="People Reached by Campaign Type", xlabel="People reached")
    ax.set_xlim(0, d["people_reached"].max() * 1.15)
    return _save(fig, folder, "2_reach_by_campaign.png")


def district_comparison(df, folder):
    d = analysis.group_summary(df, "district").sort_values("people_reached", ascending=False)
    fig, ax1 = plt.subplots(figsize=(9, 5))
    ax1.bar(d.index, d["people_reached"], color="#3b528b")
    ax1.set(title="District Performance: Reach vs Average Coverage", ylabel="People reached")
    ax2 = ax1.twinx()
    ax2.plot(d.index, d["avg_coverage"], "o-", color="#fde725", mec="black", lw=2)
    ax2.set_ylabel("Avg coverage (% of target)"); ax2.set_ylim(0, 100); ax2.grid(False)
    return _save(fig, folder, "3_district_comparison.png")


def seasonality_heatmap(df, folder):
    pt = analysis.seasonality_table(df)
    fig, ax = plt.subplots(figsize=(10, 4.5))
    sns.heatmap(pt, annot=True, fmt=".0f", cmap="YlGnBu", ax=ax, cbar_kws={"label": "People reached"})
    ax.set(title="Seasonality Heatmap: Campaign x Calendar Month", xlabel="", ylabel="")
    return _save(fig, folder, "4_seasonality_heatmap.png")


def coverage_by_area(df, folder):
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.boxplot(data=df[df["area_type"] != "Unknown"], x="area_type", y="coverage_pct",
                order=["Urban", "Rural", "Tribal"], hue="area_type", palette="viridis", legend=False, ax=ax)
    ax.axhline(100, ls="--", color="grey", lw=1)
    ax.set(title="Coverage % by Area Type", xlabel="Area type", ylabel="Coverage (% of target)")
    return _save(fig, folder, "5_coverage_by_area.png")


def sessions_vs_reach(df, folder):
    corr = np.corrcoef(df["sessions_held"], df["people_reached"])[0, 1]
    m, c = np.polyfit(df["sessions_held"], df["people_reached"], 1)
    xs = np.linspace(df["sessions_held"].min(), df["sessions_held"].max(), 50)
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.scatterplot(data=df, x="sessions_held", y="people_reached", hue="campaign_type", alpha=0.7, ax=ax)
    ax.plot(xs, m * xs + c, "k--", lw=1.5, label=f"Fit (r = {corr:.2f})")
    ax.set(title="Sessions Held vs People Reached", xlabel="Sessions held", ylabel="People reached")
    ax.legend(fontsize=8)
    return _save(fig, folder, "6_sessions_vs_reach.png")


ALL_CHARTS = (monthly_trend, campaign_reach, district_comparison,
              seasonality_heatmap, coverage_by_area, sessions_vs_reach)   # tuple of functions


def make_all(df, folder):
    Path(folder).mkdir(parents=True, exist_ok=True)
    return [fn(df, folder) for fn in ALL_CHARTS]
