from __future__ import annotations

from math import pi
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
import pandas as pd

import build_integrated_analysis as base


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs" / "gaokao_rollness_undergrad_only"
FIG = OUT / "figures_mobile"
POINT = OUT / "point_gain_undergrad_only.csv"
DIM = OUT / "dimension_metrics_undergrad_only.csv"
RATE985 = OUT / "a29_985_rate_by_province.csv"
FRAMEWORK = OUT / "rollness_analysis_framework.md"

base.OUT = OUT
base.FIG = FIG


def pct_rank_high(s: pd.Series) -> pd.Series:
    return s.rank(pct=True, method="average")


def pct_rank_low(s: pd.Series) -> pd.Series:
    return 1 - s.rank(pct=True, method="average") + 1 / len(s.dropna())


def province_weighted_metrics() -> pd.DataFrame:
    point = pd.read_csv(POINT)
    dim = pd.read_csv(DIM)
    rate = pd.read_csv(RATE985)
    point = point[point["include_in_main"].fillna(False)].copy()
    dim = dim.merge(
        point[["province", "category", "above_undergrad_count"]],
        on=["province", "category"],
        how="left",
        suffixes=("", "_point"),
    )

    rows = []
    for province, g in point.groupby("province"):
        total = float(g["above_undergrad_count"].sum())
        row = {
            "province": province,
            "above_undergrad_total": total,
            "category_coverage": "/".join(sorted(g["category"].astype(str).unique())),
        }
        for prefix in ["top25", "top50", "top75", "top100"]:
            col = f"{prefix}_avg_per_mille_passed_per_point"
            row[f"{prefix}_influence_per_mille"] = (
                (g[col] * g["above_undergrad_count"]).sum() / total if total > 0 else np.nan
            )
        rows.append(row)
    out = pd.DataFrame(rows)

    dim_rows = []
    for province, g in dim.groupby("province"):
        weight = g["above_undergrad_count"].astype(float)
        total = float(weight.sum())
        dim_rows.append(
            {
                "province": province,
                "mass_top20": (g["mass_top20"] * weight).sum() / total if total > 0 else np.nan,
                "top20_bottom20_ratio": (g["top20_bottom20_ratio"] * weight).sum() / total if total > 0 else np.nan,
                "beta_mean": (g["beta_mean"] * weight).sum() / total if total > 0 else np.nan,
            }
        )
    out = out.merge(pd.DataFrame(dim_rows), on="province", how="left")
    out = out.merge(
        rate[["province", "a29_985_enrollment", "a29_985_rate_per_10k"]],
        on="province",
        how="left",
    )
    out.to_csv(OUT / "province_framework_metrics.csv", index=False)
    return out


def plot_influence_heatmap(df: pd.DataFrame) -> None:
    cols = [
        ("top25_influence_per_mille", "前25%"),
        ("top50_influence_per_mille", "前50%"),
        ("top75_influence_per_mille", "前75%"),
        ("top100_influence_per_mille", "整体"),
    ]
    d = df.dropna(subset=[c for c, _ in cols]).copy()
    d = d.sort_values("top25_influence_per_mille", ascending=False)
    values = d[[c for c, _ in cols]].to_numpy(float)
    vmin = float(np.nanmin(values))
    vmax = float(np.nanmax(values))
    cmap = LinearSegmentedColormap.from_list("roll_heat", ["#f7eadf", "#e58ab4", "#2f6f88"])

    fig = base.setup_fig(max(9.8, 0.36 * len(d) + 2.7))
    base.add_title(
        fig,
        "一分分差影响率矩阵",
        "每行一个省，四列均为本科线以上样本内的一分分差影响率；统一使用全局色阶，颜色越深表示影响率越高",
    )
    ax = fig.add_axes([0.20, 0.11, 0.68, 0.78], facecolor=base.BG)
    im = ax.imshow(values, aspect="auto", cmap=cmap, vmin=vmin, vmax=vmax)
    ax.set_xticks(np.arange(len(cols)))
    ax.set_xticklabels([label for _, label in cols], fontsize=15, color=base.INK)
    ax.set_yticks(np.arange(len(d)))
    ax.set_yticklabels(d["province"].tolist(), fontsize=11.5, color=base.MUTED)
    ax.tick_params(length=0)
    for i in range(values.shape[0]):
        for j in range(values.shape[1]):
            v = values[i, j]
            color = "white" if v > vmin + (vmax - vmin) * 0.62 else base.INK
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=10, color=color)
    ax.set_xticks(np.arange(-0.5, len(cols), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(d), 1), minor=True)
    ax.grid(which="minor", color=base.BG, linewidth=2)
    for spine in ax.spines.values():
        spine.set_visible(False)
    cax = fig.add_axes([0.90, 0.18, 0.025, 0.62])
    cb = fig.colorbar(im, cax=cax)
    cb.ax.tick_params(labelsize=10, colors=base.MUTED)
    cb.set_label("‰", fontsize=12, color=base.MUTED)
    base.savefig(fig, "32_mobile_influence_heatmap.png")


def plot_985_bubble(df: pd.DataFrame, x_col: str, title: str, out_name: str) -> None:
    d = df.dropna(subset=[x_col, "a29_985_rate_per_10k", "mass_top20"]).copy()
    x_mid = float(d[x_col].median())
    y_mid = float(d["a29_985_rate_per_10k"].median())
    sizes = 120 + (d["mass_top20"] - d["mass_top20"].min()) / (
        d["mass_top20"].max() - d["mass_top20"].min()
    ) * 760

    fig = base.setup_fig_size(12.4, 10.0)
    base.add_title(
        fig,
        title,
        "横轴为一分分差影响率，纵轴为985大学招生比例；气泡越大表示高分端厚尾越明显",
    )
    ax = fig.add_axes([0.14, 0.15, 0.74, 0.68], facecolor=base.BG)
    ax.scatter(
        d[x_col],
        d["a29_985_rate_per_10k"],
        s=sizes,
        color="#557c8d",
        alpha=0.72,
        edgecolor=base.INK,
        linewidth=0.8,
    )
    ax.axvline(x_mid, color=base.MUTED, lw=1.2)
    ax.axhline(y_mid, color=base.MUTED, lw=1.2)
    for _, r in d.iterrows():
        ax.text(r[x_col], r["a29_985_rate_per_10k"], r["province"], fontsize=9.5, color=base.INK)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("一分分差影响率（‰，对数轴）", fontsize=15, color=base.INK)
    ax.set_ylabel("985大学招生比例（万分比，对数轴）", fontsize=15, color=base.INK)
    ax.grid(color=base.GRID, lw=1.0, which="both")
    ax.tick_params(axis="both", labelsize=12, colors=base.MUTED)
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.text(
        0.14,
        0.065,
        "注：985招生数据采用29所可完整采集学校；气泡大小使用省级加权的顶部20%分数区间占比。",
        fontsize=11.5,
        color=base.MUTED,
    )
    base.savefig(fig, out_name)


def plot_radar_small_multiples(df: pd.DataFrame) -> None:
    d = df.dropna(
        subset=["top100_influence_per_mille", "mass_top20", "a29_985_rate_per_10k"]
    ).copy()
    d["impact_score"] = pct_rank_high(d["top100_influence_per_mille"])
    d["top_tail_score"] = pct_rank_high(d["mass_top20"])
    d["narrow_985_score"] = pct_rank_low(d["a29_985_rate_per_10k"])
    d["summary_score"] = d[["impact_score", "top_tail_score", "narrow_985_score"]].mean(axis=1)
    d = d.sort_values("summary_score", ascending=False)
    visual_floor = 0.35
    for col in ["impact_score", "top_tail_score", "narrow_985_score"]:
        d[f"{col}_visual"] = visual_floor + d[col] * (1 - visual_floor)

    angles = [pi / 2, 7 * pi / 6, 11 * pi / 6]
    angles += angles[:1]
    n = len(d)
    cols = 4
    rows = int(np.ceil(n / cols))
    fig = base.setup_fig_size(12.4, max(12.0, rows * 2.15 + 1.2))
    base.add_title(
        fig,
        "省份竞争结构三维画像",
        "方向说明：上方=整体一分影响率，左下=高分端厚尾，右下=985名额窄口度\n为便于手机阅读，半径做视觉压缩，越外表示越高压",
    )
    gs = fig.add_gridspec(rows, cols, left=0.035, right=0.985, top=0.86, bottom=0.035, hspace=0.22, wspace=0.02)
    for i, (_, r) in enumerate(d.iterrows()):
        ax = fig.add_subplot(gs[i // cols, i % cols], projection="polar", facecolor=base.BG)
        pos = ax.get_position()
        grow = 1.18
        ax.set_position(
            [
                pos.x0 - pos.width * (grow - 1) / 2,
                pos.y0 - pos.height * (grow - 1) / 2,
                pos.width * grow,
                pos.height * grow,
            ]
        )
        vals = [r["impact_score_visual"], r["top_tail_score_visual"], r["narrow_985_score_visual"]]
        vals += vals[:1]
        ax.plot(angles, vals, color="#557c8d", lw=2.0)
        ax.fill(angles, vals, color="#557c8d", alpha=0.22)
        ax.set_title(r["province"], fontsize=13.5, color=base.INK, pad=8, weight="bold")
        ax.set_xticks([])
        ax.set_ylim(0, 1)
        ax.set_yticks([0.5, 1.0])
        ax.set_yticklabels(["", ""], fontsize=6)
        ax.grid(color=base.GRID, lw=0.8)
        ax.spines["polar"].set_color(base.GRID)
    for j in range(n, rows * cols):
        ax = fig.add_subplot(gs[j // cols, j % cols], projection="polar", facecolor=base.BG)
        ax.axis("off")
    base.savefig(fig, "35_mobile_province_radar_profiles.png")


def update_framework() -> None:
    text = FRAMEWORK.read_text(encoding="utf-8")
    text = text.replace(
        "#### 图14：前50%一分分差影响率\n\n![前50%一分分差影响率](/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/outputs/gaokao_rollness_undergrad_only/figures_mobile/14_mobile_top50_point_gain_by_category.png)\n\n这张图看本科线以上上半段。如果某省前25%和前50%都靠前，说明高分层和中高分层都密集。\n\n#### 图15：前75%一分分差影响率\n\n![前75%一分分差影响率](/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/outputs/gaokao_rollness_undergrad_only/figures_mobile/15_mobile_top75_point_gain_by_category.png)\n\n这张图看本科线以上大多数考生的分数密度。它比前25%更接近“整体本科线上竞争环境”。\n\n",
        "",
    )
    marker = "#### 图16：前100%一分分差影响率"
    insert = """#### 图32：一分分差影响率矩阵

![一分分差影响率矩阵](/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/outputs/gaokao_rollness_undergrad_only/figures_mobile/32_mobile_influence_heatmap.png)

这张图把前25%、前50%、前75%、整体四个区间放在一张矩阵里。四列单位相同，都是 `‰`，因此使用同一个全局色阶；颜色越深，表示该省在对应区间里多1分带来的位次影响越大。

"""
    if "32_mobile_influence_heatmap.png" not in text:
        text = text.replace(marker, insert + marker)
    text = text.replace(
        "#### 图30：头尾厚度比排名\n\n![头尾厚度比排名](/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/outputs/gaokao_rollness_undergrad_only/figures_mobile/30_mobile_top20_bottom20_ratio_by_category.png)\n\n这张图展示 `top20_bottom20_ratio`。数值越高，说明头部相对本科线附近尾部更厚。\n\n",
        "",
    )
    text = text.replace(
        "这张图展示 `mass_top20`。数值越高，说明本科线以上样本中，高分端堆得越厚。",
        "这张图展示 `mass_top20`。数值越高，说明本科线以上样本中，高分端堆得越厚。综合省份可作为参照放入图中，但因为科目结构和赋分口径不同，不宜直接解释为“比历史/物理组更卷”。",
    )
    add_after = """#### 图28：985招生比例 x 前25%一分分差影响率四象限

![985招生比例四象限](/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/outputs/gaokao_rollness_undergrad_only/figures_mobile/28_mobile_a29_985_vs_top25_influence_quadrant.png)

四象限含义：
"""
    replacement = """#### 图28：985招生比例 x 前25%一分分差影响率四象限

![985招生比例四象限](/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/outputs/gaokao_rollness_undergrad_only/figures_mobile/28_mobile_a29_985_vs_top25_influence_quadrant.png)

#### 图33：985比例 x 前25%一分分差影响率气泡图

![985比例 x 前25%一分分差影响率气泡图](/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/outputs/gaokao_rollness_undergrad_only/figures_mobile/33_mobile_985_vs_top25_bubble.png)

这张图保留985比例和前25%一分分差影响率两个核心坐标，同时用气泡大小表示高分端厚尾。它比单独四象限多了一层信息：高影响率、低985比例之外，还能看到头部高分段是否真的厚。

#### 图34：985比例 x 整体一分分差影响率气泡图

![985比例 x 整体一分分差影响率气泡图](/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/outputs/gaokao_rollness_undergrad_only/figures_mobile/34_mobile_985_vs_top100_bubble.png)

这张图把横轴换成本科线以上整体一分分差影响率。它适合和图33对照：如果一个省在前25%和整体两个图里都偏右，说明不只是头部密集，线上整体也密集。

四象限含义：
"""
    if "33_mobile_985_vs_top25_bubble.png" not in text:
        text = text.replace(add_after, replacement)
    final_marker = "### 建议分类名称"
    final_insert = """### 图35：省份三指标画像

![省份三指标画像](/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/outputs/gaokao_rollness_undergrad_only/figures_mobile/35_mobile_province_radar_profiles.png)

这张图把每个省压缩成三个方向：整体一分影响率、高分端厚尾、985名额窄口度。三项都转成0-1分位，且方向统一为“越外越高压”。其中985用的是“窄口度”，也就是985比例越低，雷达越往外。

"""
    if "35_mobile_province_radar_profiles.png" not in text:
        text = text.replace(final_marker, final_insert + final_marker)
    FRAMEWORK.write_text(text, encoding="utf-8")


def main() -> None:
    df = province_weighted_metrics()
    plot_influence_heatmap(df)
    plot_985_bubble(df, "top25_influence_per_mille", "985比例 x 前25%一分分差影响率", "33_mobile_985_vs_top25_bubble.png")
    plot_985_bubble(df, "top100_influence_per_mille", "985比例 x 整体一分分差影响率", "34_mobile_985_vs_top100_bubble.png")
    plot_radar_small_multiples(df)
    update_framework()
    for name in [
        "32_mobile_influence_heatmap.png",
        "33_mobile_985_vs_top25_bubble.png",
        "34_mobile_985_vs_top100_bubble.png",
        "35_mobile_province_radar_profiles.png",
    ]:
        print(FIG / name)


if __name__ == "__main__":
    main()
