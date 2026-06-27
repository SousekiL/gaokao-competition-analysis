from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import build_integrated_analysis as base


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs" / "gaokao_rollness_undergrad_only"
FIG = OUT / "figures_mobile"
PLAN = OUT / "c9_general_plan_by_province_category_2025.csv"
POINT_GAIN = OUT / "point_gain_undergrad_only.csv"
MERGED = OUT / "c9_plan_vs_point_gain_2025.csv"

base.OUT = OUT
base.FIG = FIG


def with_general(df: pd.DataFrame) -> pd.DataFrame:
    parts = []
    for category in ["历史类", "物理类"]:
        native = df[df["category"].eq(category)].copy()
        common = df[df["category"].eq("普通类")].copy()
        if len(common):
            common["category"] = category
            common["province_label"] = common["province"].astype(str) + "（综合）"
        native["province_label"] = native["province"].astype(str)
        parts.append(pd.concat([native, common], ignore_index=True, sort=False))
    return pd.concat(parts, ignore_index=True, sort=False)


def plot_category(d: pd.DataFrame, category: str, out_name: str):
    g = d[d["category"].eq(category)].dropna(
        subset=["top100_avg_per_mille_passed_per_point", "c9_plan_per_10k_undergrad"]
    )
    if g.empty:
        return
    color = base.CATEGORY_COLORS.get(category, base.GREEN)
    fig = base.setup_fig_size(12.4, 10.2)
    base.add_title(
        fig,
        f"{base.category_label(category)}：C9名额比例 x 一分甩分比例",
        "横轴为本科线以上全体平均提高 1 分甩掉人数占比；纵轴为 C9 普通批计划/本科线以上人数，单位为万分比",
    )
    ax = fig.add_axes([0.13, 0.14, 0.78, 0.68], facecolor=base.BG)
    ax.scatter(
        g["top100_avg_per_mille_passed_per_point"],
        g["c9_plan_per_10k_undergrad"],
        s=92,
        color=color,
        alpha=0.86,
        edgecolor=base.INK,
        linewidth=0.7,
    )
    for _, r in g.iterrows():
        ax.text(
            r["top100_avg_per_mille_passed_per_point"],
            r["c9_plan_per_10k_undergrad"],
            r["province_label"],
            fontsize=10,
            color=base.INK,
            alpha=0.9,
        )
    x_mid = float(g["top100_avg_per_mille_passed_per_point"].median())
    y_mid = float(g["c9_plan_per_10k_undergrad"].median())
    ax.axvline(x_mid, color=base.MUTED, lw=1.2)
    ax.axhline(y_mid, color=base.MUTED, lw=1.2)
    ax.set_xlabel("一分甩分比例（‰）", fontsize=16, color=base.INK)
    ax.set_ylabel("C9普通批计划 / 本科线以上人数（万分比）", fontsize=16, color=base.INK)
    ax.tick_params(axis="both", labelsize=13, colors=base.MUTED)
    ax.grid(color=base.GRID, lw=1.0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    base.savefig(fig, out_name)


def main():
    if not PLAN.exists():
        raise FileNotFoundError(f"缺少 {PLAN}，请先运行 collect_c9_plan_2025.py")
    plan = pd.read_csv(PLAN)
    point = pd.read_csv(POINT_GAIN)
    plan2 = with_general(plan)
    point2 = with_general(point)
    merged = point2.merge(
        plan2[["province", "province_label", "category", "c9_general_plan_count", "c9_plan_rows"]],
        on=["province", "province_label", "category"],
        how="left",
    )
    merged["c9_plan_per_10k_undergrad"] = (
        merged["c9_general_plan_count"] / merged["above_undergrad_count"] * 10000
    )
    merged.to_csv(MERGED, index=False)
    plot_category(merged, "历史类", "25_mobile_c9_plan_vs_point_gain_history.png")
    plot_category(merged, "物理类", "26_mobile_c9_plan_vs_point_gain_physics.png")
    print(f"wrote {MERGED}")


if __name__ == "__main__":
    main()
