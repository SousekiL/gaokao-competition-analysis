import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


DATA = Path("/Users/sousekilyu/Documents/cli-chat/gaokao_2025_data/gaokao_2025_all.csv")
OUT = Path("/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/outputs/gaokao_rollness_v2")
FIG = OUT / "figures_mobile"
TAIL_TRIM_RATE = 0.10

BG = "#f6f1e8"
INK = "#20282d"
MUTED = "#5b6573"
GRID = "#ded6c6"
PINK = "#d84f8a"
BLUE = "#347894"
ORANGE = "#e48742"
GREEN = "#60935d"


def parse_score(value):
    s = str(value).strip()
    nums = [int(x) for x in re.findall(r"\d+", s)]
    if "以上" in s:
        return nums[0] if nums else np.nan, "top_merged"
    if "-" in s and len(nums) >= 2 and nums[0] != nums[1]:
        low, high = nums[0], nums[1]
        if high > low and high >= 700:
            return low, "top_merged"
        if low == 0:
            return low, "bottom_merged"
        return low, "range"
    if len(nums) == 1:
        return nums[0], "single"
    return np.nan, "bad"


def segment_metrics(g, rank_share_limit=None):
    n_total = float(g["original_n_total"].max()) if "original_n_total" in g else float(g["rank"].max())
    d = g.copy()
    if rank_share_limit is not None:
        d = d[d["rank"] <= n_total * rank_share_limit].copy()
    d = d[d["score_type"].eq("single")].copy()
    if d.empty:
        return np.nan, np.nan, 0
    avg_people = float(d["same_score"].mean())
    avg_share = float((d["same_score"] / n_total).mean())
    return avg_people, avg_share, int(len(d))


def mark_tail_trim(df, trim_rate=TAIL_TRIM_RATE):
    pieces = []
    for _, g0 in df.groupby(["province", "category"], dropna=False):
        g = g0.copy()
        original_total = float(g["rank"].max())
        cutoff_rank = original_total * (1 - trim_rate)
        g["original_n_total"] = original_total
        g["tail_trim_rate"] = trim_rate
        g["tail_trim_cutoff_rank"] = cutoff_rank
        g["tail_trim_excluded"] = g["rank"] > cutoff_rank
        pieces.append(g)
    return pd.concat(pieces, ignore_index=True)


def build_metrics():
    df = pd.read_csv(DATA)
    parsed = df["score"].map(parse_score)
    df["score_used"] = [x[0] for x in parsed]
    df["score_type"] = [x[1] for x in parsed]
    df["same_score"] = pd.to_numeric(df["same_score"], errors="coerce")
    df["rank"] = pd.to_numeric(df["rank"], errors="coerce")
    df = df[(df["category"] == "普通类") & df["same_score"].notna() & df["rank"].notna()].copy()
    rows = []
    for province, g in df.groupby("province"):
        g = g.sort_values("rank").copy()
        n_total = int(g["rank"].max())
        trim_excluded_people = 0.0
        analysis_g = g.copy()
        top_merged_people = float(g.loc[g["score_type"].eq("top_merged"), "same_score"].sum())
        row = {
            "province": province,
            "n_total": n_total,
            "tail_trim_rate": 0.0,
            "tail_trim_excluded_people": trim_excluded_people,
            "tail_trim_excluded_share_original": trim_excluded_people / n_total if n_total else np.nan,
            "top_merged_people": top_merged_people,
            "top_merged_share": top_merged_people / n_total if n_total else np.nan,
        }
        for label, limit in [
            ("overall", None),
            ("top25", 0.25),
            ("top50", 0.50),
            ("top75", 0.75),
        ]:
            avg_people, avg_share, score_points = segment_metrics(analysis_g, limit)
            row[f"{label}_avg_people_passed_per_point"] = avg_people
            row[f"{label}_avg_share_passed_per_point"] = avg_share
            row[f"{label}_avg_percent_passed_per_point"] = avg_share * 100 if pd.notna(avg_share) else np.nan
            row[f"{label}_score_points_used"] = score_points
        rows.append(row)
    out = pd.DataFrame(rows).sort_values("overall_avg_people_passed_per_point", ascending=False)
    out.to_csv(OUT / "point_gain_by_province.csv", index=False)
    return out


def plot_mobile(metrics):
    plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "PingFang SC", "Heiti TC", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    d = metrics.sort_values("overall_avg_people_passed_per_point", ascending=True)
    fig = plt.figure(figsize=(12.4, max(10, len(d) * 0.42 + 3.2)), dpi=100, facecolor=BG)
    fig.text(0.045, 0.965, "平均多 1 分能甩掉多少人", fontsize=34, weight="bold", color=INK, va="top")
    fig.text(0.045, 0.925, "按原始一分一段表计算；顶端合并段不参与均值", fontsize=20, color=MUTED, va="top")
    ax = fig.add_axes([0.25, 0.08, 0.69, 0.79], facecolor=BG)
    colors = [PINK if v >= d["overall_avg_people_passed_per_point"].quantile(0.8) else BLUE for v in d["overall_avg_people_passed_per_point"]]
    ax.barh(d["province"], d["overall_avg_people_passed_per_point"], color=colors, alpha=0.92)
    ax.set_xlabel("平均甩掉人数 / 分", fontsize=20, color=INK)
    ax.tick_params(axis="both", labelsize=17, colors=MUTED)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=GRID, lw=1.2)
    for spine in ax.spines.values():
        spine.set_visible(False)
    out = FIG / "09_mobile_point_gain_overall.png"
    fig.savefig(out, facecolor=BG, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)


def plot_segment_grid(metrics, value_kind):
    plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "PingFang SC", "Heiti TC", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    segments = [
        ("top25", "前 25%"),
        ("top50", "前 50%"),
        ("top75", "前 75%"),
        ("overall", "整体 100%"),
    ]
    if value_kind == "people":
        suffix = "avg_people_passed_per_point"
        title = "不同分位段：多 1 分平均甩掉多少人"
        subtitle = "按原始一分一段表计算；每个面板均展示全部普通类省份"
        xlabel = "平均甩掉人数 / 分"
        out = FIG / "10_mobile_point_gain_people_segments.png"
        value_transform = lambda s: s
        fmt = "{:.0f}"
        color = BLUE
    elif value_kind == "per_mille":
        suffix = "avg_percent_passed_per_point"
        title = "不同分位段：多 1 分平均甩掉多少考生"
        subtitle = "单位：千分比（‰）；按原始一分一段表计算"
        xlabel = "平均甩掉考生占比 / 分（‰）"
        out = FIG / "11_mobile_point_gain_per_mille_segments.png"
        value_transform = lambda s: s * 10.0
        fmt = "{:.2f}‰"
        color = ORANGE
    else:
        raise ValueError(value_kind)

    rows = len(metrics)
    fig_h = max(28, rows * 0.95 + 7)
    fig = plt.figure(figsize=(12.4, fig_h), dpi=100, facecolor=BG)
    fig.text(0.045, 0.982, title, fontsize=32, weight="bold", color=INK, va="top")
    fig.text(0.045, 0.958, subtitle, fontsize=18, color=MUTED, va="top")

    top_margin = 0.075
    bottom_margin = 0.035
    gap = 0.028
    panel_h = (1 - top_margin - bottom_margin - gap * 3) / 4
    for i, (seg, label) in enumerate(segments):
        bottom = 1 - top_margin - (i + 1) * panel_h - i * gap
        ax = fig.add_axes([0.20, bottom, 0.74, panel_h], facecolor=BG)
        col = f"{seg}_{suffix}"
        d = metrics[["province", col]].dropna().sort_values(col, ascending=True).copy()
        d["plot_value"] = value_transform(d[col])
        bars = ax.barh(d["province"], d["plot_value"], color=color, alpha=0.86)
        if len(d):
            hi = d["plot_value"].quantile(0.8)
            for bar, val in zip(bars, d["plot_value"]):
                if val >= hi:
                    bar.set_color(PINK)
                    bar.set_alpha(0.96)
        ax.set_title(label, fontsize=21, color=INK, weight="bold", loc="left", pad=8)
        ax.set_xlabel(xlabel, fontsize=13, color=INK, labelpad=3)
        ax.tick_params(axis="y", labelsize=10.5, colors=MUTED, length=0)
        ax.tick_params(axis="x", labelsize=10.5, colors=MUTED)
        ax.grid(axis="x", color=GRID, lw=1.0)
        for spine in ax.spines.values():
            spine.set_visible(False)
        xmax = float(d["plot_value"].max()) if len(d) else 1.0
        ax.set_xlim(0, xmax * 1.16)
        for y, val in enumerate(d["plot_value"]):
            ax.text(val + xmax * 0.012, y, fmt.format(val), va="center", ha="left", fontsize=8.8, color=MUTED)

    fig.savefig(out, facecolor=BG, bbox_inches="tight", pad_inches=0.22)
    if value_kind == "per_mille":
        fig.savefig(FIG / "11_mobile_point_gain_percent_segments.png", facecolor=BG, bbox_inches="tight", pad_inches=0.22)
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    metrics = build_metrics()
    plot_mobile(metrics)
    plot_segment_grid(metrics, "people")
    plot_segment_grid(metrics, "per_mille")
    print(OUT / "point_gain_by_province.csv")
    print(FIG / "09_mobile_point_gain_overall.png")
    print(FIG / "10_mobile_point_gain_people_segments.png")
    print(FIG / "11_mobile_point_gain_per_mille_segments.png")
    print(metrics.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
