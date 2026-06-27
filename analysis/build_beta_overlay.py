from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import beta as beta_dist


OUT = Path("/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/outputs/gaokao_rollness_v2")
FIG = OUT / "figures_mobile"
RANKING = OUT / "rollness_ranking.csv"

BG = "#f6f1e8"
INK = "#20282d"
MUTED = "#5b6573"
GRID = "#ded6c6"
PALE = "#aab5bc"
HILITES = ["#d84f8a", "#347894", "#e48742"]


def main():
    plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "PingFang SC", "Heiti TC", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    FIG.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(RANKING)
    df = df[df["category"].eq("普通类")].copy()
    df = df.replace([np.inf, -np.inf], np.nan).dropna(subset=["alpha", "beta", "rank_no"])
    df = df.sort_values("rank_no")
    top3 = df.head(3)["province"].tolist()

    x = np.linspace(0.002, 0.998, 800)
    fig = plt.figure(figsize=(12.4, 18.5), dpi=100, facecolor=BG)
    fig.text(0.055, 0.965, "各省普通类 Beta 分布总览", fontsize=34, weight="bold", color=INK, va="top")
    fig.text(0.055, 0.928, "综合卷度前三高亮；其他省份用浅色线条展示，所有普通类省份均入图", fontsize=19, color=MUTED, va="top")

    ax = fig.add_axes([0.105, 0.135, 0.84, 0.72], facecolor=BG)
    for _, row in df.iterrows():
        y = beta_dist.pdf(x, row["alpha"], row["beta"])
        if row["province"] not in top3:
            ax.plot(x, y, color=PALE, alpha=0.34, lw=1.8, zorder=1)

    for i, province in enumerate(top3):
        row = df[df["province"].eq(province)].iloc[0]
        y = beta_dist.pdf(x, row["alpha"], row["beta"])
        color = HILITES[i]
        ax.plot(x, y, color=color, lw=4.2, zorder=4, label=f"{int(row['rank_no'])}. {province}")
        peak_idx = int(np.argmax(y))
        x_peak = x[peak_idx]
        y_peak = y[peak_idx]
        ax.scatter([x_peak], [y_peak], s=55, color=color, zorder=5)
        ax.text(
            x_peak + 0.012,
            y_peak,
            province,
            color=color,
            fontsize=18,
            weight="bold",
            va="center",
        )

    ax.set_xlim(0, 1)
    y_max = ax.get_ylim()[1]
    ax.set_ylim(0, y_max * 1.06)
    ax.set_xlabel("归一化分数 x（0=本省低端，1=本省高端）", fontsize=18, color=INK, labelpad=12)
    ax.set_ylabel("Beta 拟合密度", fontsize=18, color=INK, labelpad=12)
    ax.tick_params(axis="both", labelsize=15, colors=MUTED)
    ax.grid(color=GRID, lw=1.15)
    for spine in ax.spines.values():
        spine.set_visible(False)
    leg = ax.legend(loc="upper left", frameon=False, fontsize=18)
    for text in leg.get_texts():
        text.set_color(INK)

    notes = [
        f"入图省份：{len(df)} 个普通类省份/地区",
        "顶部合并段按下界计入；不拆分、不插值",
        "曲线越靠右、左尾越轻，代表分布结构越前置",
    ]
    fig.text(0.055, 0.075, "\n".join(notes), fontsize=16, color=MUTED, va="top", linespacing=1.55)

    out = FIG / "08_mobile_beta_all_provinces.png"
    fig.savefig(out, facecolor=BG, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)
    print(out)
    print(", ".join(top3))


if __name__ == "__main__":
    main()
