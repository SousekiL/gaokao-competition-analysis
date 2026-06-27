from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import numpy as np
import pandas as pd

import build_integrated_analysis as base


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs" / "gaokao_rollness_undergrad_only"
FIG = OUT / "figures_mobile"
DIM = OUT / "dimension_metrics_undergrad_only.csv"
FRAMEWORK = OUT / "rollness_analysis_framework.md"

base.OUT = OUT
base.FIG = FIG


def two_panel_display(df: pd.DataFrame) -> pd.DataFrame:
    parts = []
    for category in ["历史类", "物理类"]:
        native = df[df["category"].eq(category)].copy()
        common = df[df["category"].eq("普通类")].copy()
        native["province_label"] = native["province"].astype(str)
        if len(common):
            common["category"] = category
            common["province_label"] = common["province"].astype(str) + "（综合）"
        parts.append(pd.concat([native, common], ignore_index=True, sort=False))
    return pd.concat(parts, ignore_index=True, sort=False)


def plot_panel_bar(df: pd.DataFrame, value: str, title: str, subtitle: str, xlabel: str, out_name: str, percent=False) -> None:
    panels = []
    for category in ["历史类", "物理类"]:
        d = df[df["category"].eq(category)].dropna(subset=[value]).sort_values(value, ascending=True).copy()
        panels.append((category, d))
    ratios = [max(2.3, 0.31 * len(d) + 0.55) for _, d in panels]
    fig = base.setup_fig(sum(ratios) + 1.7)
    base.add_title(fig, title, subtitle)
    gs = fig.add_gridspec(
        len(panels),
        1,
        left=0.24,
        right=0.88,
        top=0.86,
        bottom=0.07,
        hspace=0.08,
        height_ratios=ratios,
    )
    for i, (category, d) in enumerate(panels):
        ax = fig.add_subplot(gs[i, 0], facecolor=base.BG)
        vals = d[value].to_numpy(dtype=float)
        labels = d["province_label"].tolist()
        color = base.CATEGORY_COLORS.get(category, base.GREEN)
        ax.barh(labels, vals, color=color, height=0.62)
        span = vals.max() - vals.min() if len(vals) else 0
        pad = max(span * 0.025, 0.001)
        for y, v in enumerate(vals):
            text = f"{v * 100:.2f}%" if percent else f"{v:.2f}"
            ax.text(v + pad, y, text, va="center", fontsize=10.5, color=base.INK)
        ax.set_title(base.category_label(category), loc="left", fontsize=16, color=color, weight="bold", pad=8)
        ax.grid(axis="x", color=base.GRID, lw=1.0)
        ax.tick_params(axis="x", labelsize=11, colors=base.MUTED)
        ax.tick_params(axis="y", labelsize=11, colors=base.MUTED)
        ax.set_xlabel(xlabel if i == len(panels) - 1 else "", fontsize=14, color=base.INK)
        xmax = vals.max() + max(span * 0.16, 0.008)
        xmin = max(0, vals.min() - max(span * 0.12, 0.004))
        ax.set_xlim(xmin, xmax)
        for spine in ax.spines.values():
            spine.set_visible(False)
    base.savefig(fig, out_name)


def plot_quadrant(df: pd.DataFrame) -> None:
    display = two_panel_display(df)
    d = display.dropna(subset=["beta_mean", "mass_top20"]).copy()
    x_mid = float(d["beta_mean"].median())
    y_mid = float(d["mass_top20"].median())
    fig = base.setup_fig_size(12.4, 10.2)
    base.add_title(
        fig,
        "Beta右移 x 高分端厚尾",
        "横轴为Beta重心，越右表示本科线以上分布越靠高分端；纵轴为顶部20%分数区间人数占比",
    )
    ax = fig.add_axes([0.13, 0.14, 0.78, 0.68], facecolor=base.BG)
    colors = d["category"].map({"历史类": base.PINK, "物理类": base.BLUE}).fillna(base.GREEN)
    ax.scatter(
        d["beta_mean"],
        d["mass_top20"],
        s=92,
        color=colors,
        alpha=0.86,
        edgecolor=base.INK,
        linewidth=0.7,
    )
    for _, r in d.iterrows():
        ax.text(r["beta_mean"], r["mass_top20"], r["province_label"], fontsize=9.5, color=base.INK, alpha=0.9)
    ax.axvline(x_mid, color=base.MUTED, lw=1.2)
    ax.axhline(y_mid, color=base.MUTED, lw=1.2)
    ax.set_xlabel("Beta重心 beta_mean", fontsize=16, color=base.INK)
    ax.set_ylabel("高分端厚尾 mass_top20", fontsize=16, color=base.INK)
    ax.tick_params(axis="both", labelsize=13, colors=base.MUTED)
    ax.grid(color=base.GRID, lw=1.0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.text(0.13, 0.06, "右上象限表示整体更靠高分端，且顶部20%分数区间人数占比更高", fontsize=12, color=base.MUTED)
    base.savefig(fig, "31_mobile_beta_vs_top_tail_quadrant.png")


def update_framework() -> None:
    text = FRAMEWORK.read_text(encoding="utf-8")
    old = """### 建议后续补充图片

当前保留图片里没有单独的高分端厚尾图。若后续要让第三个假设更完整，建议补三张：

- `mass_top20`排名图：展示顶部20%分数区间人数占比。
- `top20_bottom20_ratio`排名图：展示头尾相对厚度。
- Beta右移 x 高分端厚尾四象限图：区分“整体靠右”和“头部真的厚”。
"""
    new = """### 使用图片

#### 图29：高分端厚尾排名

![高分端厚尾排名](/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/outputs/gaokao_rollness_undergrad_only/figures_mobile/29_mobile_mass_top20_by_category.png)

这张图展示 `mass_top20`，也就是归一化分数处在顶部20%分数区间的人数占比。数值越高，说明本科线以上样本中，高分端堆得越厚。

#### 图30：头尾厚度比排名

![头尾厚度比排名](/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/outputs/gaokao_rollness_undergrad_only/figures_mobile/30_mobile_top20_bottom20_ratio_by_category.png)

这张图展示 `top20_bottom20_ratio`，也就是顶部20%分数区间人数占比 / 底部20%分数区间人数占比。数值越高，说明头部相对本科线附近尾部更厚。

#### 图31：Beta右移 x 高分端厚尾

![Beta右移 x 高分端厚尾](/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/outputs/gaokao_rollness_undergrad_only/figures_mobile/31_mobile_beta_vs_top_tail_quadrant.png)

这张图把“整体是否靠右”和“头部是否厚”放在一起看。右上象限表示本科线以上分布整体更靠高分端，同时高分端占比也更高。
"""
    if old in text:
        text = text.replace(old, new)
    elif "#### 图29：高分端厚尾排名" not in text:
        marker = "### 本部分写作判断"
        text = text.replace(marker, new + "\n" + marker)
    FRAMEWORK.write_text(text, encoding="utf-8")


def main() -> None:
    df = pd.read_csv(DIM)
    display = two_panel_display(df)
    plot_panel_bar(
        display,
        "mass_top20",
        "高分端厚尾：顶部20%分数区间占比",
        "本科线以上归一化分数中，处于顶部20%分数区间的人数占比；数值越高表示高分端更厚",
        "顶部20%分数区间人数占比",
        "29_mobile_mass_top20_by_category.png",
        percent=True,
    )
    plot_panel_bar(
        display,
        "top20_bottom20_ratio",
        "头尾厚度比：顶部20% / 底部20%",
        "顶部20%分数区间占比除以底部20%分数区间占比；数值越高表示头部相对尾部更厚",
        "头尾厚度比",
        "30_mobile_top20_bottom20_ratio_by_category.png",
        percent=False,
    )
    plot_quadrant(df)
    update_framework()
    print(FIG / "29_mobile_mass_top20_by_category.png")
    print(FIG / "30_mobile_top20_bottom20_ratio_by_category.png")
    print(FIG / "31_mobile_beta_vs_top_tail_quadrant.png")


if __name__ == "__main__":
    main()
