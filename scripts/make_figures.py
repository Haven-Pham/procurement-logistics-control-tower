"""Draw the README figures from the aggregate tables in reports/tables (no row-level data)."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter, PercentFormatter

ROOT = Path(__file__).resolve().parent.parent
TABLES = ROOT / "reports" / "tables"
FIGURES = ROOT / "reports" / "figures"

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
SOURCE = "Source: USAID Supply Chain Shipment Pricing Data (CC BY-ND 4.0); aggregates computed by this project."

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": TEXT,
    "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "axes.titleweight": "bold",
    "axes.titlesize": 12, "axes.titlelocation": "left", "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "axes.axisbelow": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "xtick.color": MUTED, "ytick.color": MUTED,
    "legend.frameon": False, "figure.dpi": 150,
})


def table(name: str) -> pd.DataFrame:
    return pd.read_csv(TABLES / f"{name}.csv")


def finish(fig, name: str, note: str = SOURCE) -> None:
    fig.text(0.01, 0.01, note, fontsize=7.5, color=MUTED, ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.04 * (note.count("\n") + 1), 1, 1))
    fig.savefig(FIGURES / f"{name}.png", facecolor="white")
    plt.close(fig)


def late_by_route() -> None:
    df = table("05_on_time_by_year").pivot(index="delivery_year", columns="fulfill_via", values="late_rate")
    df = df.loc[2007:]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    for route, colour in (("From RDC", ORANGE), ("Direct Drop", BLUE)):
        ax.plot(df.index, df[route], color=colour, linewidth=2, marker="o", markersize=5)
        ax.annotate(route, (df.index[-1], df[route].iloc[-1]), xytext=(8, 0), textcoords="offset points",
                    va="center", color=TEXT, fontsize=9)
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.set_xlim(df.index[0] - 0.3, df.index[-1] + 1.4)
    ax.set_xticks(list(df.index))
    ax.set_ylabel("Shipments delivered late")
    ax.set_title("Late deliveries rose on the regional-warehouse route after 2010")
    finish(fig, "late_rate_by_route")


def mode_cost_vs_late() -> None:
    df = table("10_freight_by_mode")
    df = df[df["shipment_mode"] != "Not recorded"]
    fig, (left, right) = plt.subplots(1, 2, figsize=(8, 3.6), sharey=True)
    y = range(len(df))
    left.barh(y, df["usd_per_kg_weighted"], color=BLUE, height=0.55)
    right.barh(y, df["late_rate"], color=ORANGE, height=0.55)
    left.set_yticks(list(y), df["shipment_mode"])
    left.invert_yaxis()
    left.set_title("Freight cost, $ per kg (weighted)")
    right.set_title("Share delivered late")
    right.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    for ax, col, fmt in ((left, "usd_per_kg_weighted", "${:.2f}"), (right, "late_rate", "{:.0%}")):
        ax.grid(axis="y", visible=False)
        for i, v in zip(y, df[col]):
            ax.annotate(fmt.format(v), (v, i), xytext=(4, 0), textcoords="offset points", va="center", fontsize=9)
        ax.set_xlim(0, df[col].max() * 1.25)
    fig.suptitle("Surface freight is a third of the cost of air but is late far more often",
                 x=0.01, ha="left", fontweight="bold")
    finish(fig, "mode_cost_vs_late")


def ddp_strata() -> None:
    df = table("08_incoterm_stratified")
    labels = {
        "shipment_mode": "mode",
        "vendor_key": "vendor",
        "vendor_key x shipment_mode": "vendor × mode",
        "vendor_key x shipment_mode x delivery_year": "vendor × mode × year",
        "country_key x shipment_mode": "country × mode",
        "country_key x shipment_mode x delivery_year": "country × mode × year",
        "vendor_key x shipment_mode x country_key": "vendor × mode × country",
    }
    df["label"] = df["held_equal"].map(labels)
    df["country"] = df["held_equal"].str.contains("country")
    fig, ax = plt.subplots(figsize=(8, 3.8))
    y = range(len(df))
    colours = [ORANGE if c else BLUE for c in df["country"]]
    ax.hlines(list(y), 0, df["late_rate_difference"], color=colours, linewidth=2)
    ax.scatter(df["late_rate_difference"], list(y), color=colours, s=40, zorder=3)
    ax.axvline(0, color=MUTED, linewidth=1)
    ax.set_yticks(list(y), [f"{l}  (n={int(n):,})" for l, n in zip(df["label"], df["shipments"])])
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v * 100:+.0f} pp"))
    ax.set_xlabel("DDP late rate minus other Incoterms, within matched groups")
    fig.suptitle("The DDP gap disappears once destination country is held equal",
                 x=0.01, ha="left", fontweight="bold")
    ax.text(0.99, 0.04, "blue: country not matched   orange: country matched", transform=ax.transAxes,
            ha="right", fontsize=8, color=MUTED)
    finish(fig, "ddp_gap_by_stratum")


def risk_lift() -> None:
    df = table("model_late_lift")
    overall = (df["late_rate"] * df["shipments"]).sum() / df["shipments"].sum()
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.bar(df["risk_decile"], df["late_rate"], color=BLUE, width=0.7)
    ax.axhline(overall, color=MUTED, linewidth=1, linestyle="--")
    ax.annotate(f"test-period average {overall:.0%}", (10.4, overall), xytext=(0, 4), textcoords="offset points",
                ha="right", fontsize=8.5, color=MUTED)
    ax.set_xticks(df["risk_decile"])
    ax.set_xlabel("Risk decile (1 = highest predicted risk), shipments scheduled 2013–2015")
    ax.set_ylabel("Actual late rate")
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.grid(axis="x", visible=False)
    ax.set_title("The top half of the risk ranking holds most of the late shipments")
    finish(fig, "late_risk_by_decile")


def mode_shift() -> None:
    df = table("mode_shift_scenario")
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.plot(df["extra_late_shipments"], df["saving_per_year_usd"] / 1e3, color=AQUA, linewidth=2,
            marker="o", markersize=7)
    for _, r in df.iterrows():
        ax.annotate(f"move top {r['air_shipments_moved_share']:.0%} of air\n"
                    f"${r['saving_per_year_usd'] / 1e3:,.0f}K/yr, +{r['extra_late_shipments']:.0f} late",
                    (r["extra_late_shipments"], r["saving_per_year_usd"] / 1e3), xytext=(8, -14),
                    textcoords="offset points", fontsize=8.5)
    ax.set_xlim(0, df["extra_late_shipments"].max() * 1.35)
    ax.set_ylim(0, df["saving_per_year_usd"].max() / 1e3 * 1.2)
    ax.set_xlabel("Expected extra late shipments over 10 years")
    ax.set_ylabel("Freight saving per year ($K)")
    ax.set_title("Moving air shipments to surface: savings flatten as delay cost grows")
    finish(fig, "mode_shift_tradeoff",
           SOURCE + "\nSavings use the freight model; extra late shipments use the late-risk model.")


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    for draw in (late_by_route, mode_cost_vs_late, ddp_strata, risk_lift, mode_shift):
        draw()
    print(f"wrote {len(list(FIGURES.glob('*.png')))} figures to {FIGURES.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
