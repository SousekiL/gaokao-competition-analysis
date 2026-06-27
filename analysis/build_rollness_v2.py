import math
import os
import re
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/work/.mplconfig")

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from scipy.special import beta as beta_func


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
GOLD = "#b88935"
GREEN = "#4d8f6f"


def parse_score(value):
    s = str(value).strip()
    if "以上" in s:
        m = re.search(r"\d+", s)
        low = int(m.group()) if m else np.nan
        return low, np.nan, "top_open", True, False
    nums = [int(x) for x in re.findall(r"\d+", s)]
    if len(nums) >= 2 and "-" in s:
        low, high = nums[0], nums[1]
        if low == high:
            return low, high, "single", False, False
        return low, high, "range", high > low and high >= 700, low == 0
    if len(nums) == 1:
        return nums[0], nums[0], "single", False, False
    return np.nan, np.nan, "bad", False, False


def weighted_quantile(values, weights, qs):
    values = np.asarray(values, dtype=float)
    weights = np.asarray(weights, dtype=float)
    order = np.argsort(values)
    values, weights = values[order], weights[order]
    cum = np.cumsum(weights)
    if cum[-1] <= 0:
        return [np.nan for _ in qs]
    return np.interp(np.asarray(qs) * cum[-1], cum, values).tolist()


def weighted_moments(x, w):
    x = np.asarray(x, dtype=float)
    w = np.asarray(w, dtype=float)
    mu = np.average(x, weights=w)
    var = np.average((x - mu) ** 2, weights=w)
    sd = math.sqrt(var) if var > 0 else np.nan
    skew = np.average((x - mu) ** 3, weights=w) / (sd**3) if sd and np.isfinite(sd) and sd > 0 else np.nan
    return mu, var, skew


def beta_fit_moments(x, w):
    mean, var, _ = weighted_moments(x, w)
    common = mean * (1 - mean) / var - 1 if var > 0 else np.nan
    alpha = mean * common
    beta = (1 - mean) * common
    if not (np.isfinite(alpha) and np.isfinite(beta) and alpha > 0 and beta > 0):
        return np.nan, np.nan
    return alpha, beta


def hill_lower_tail(x, w, q=0.1):
    x = np.asarray(x, dtype=float)
    w = np.asarray(w, dtype=float)
    y = x - np.nanmin(x) + 1e-6
    threshold = weighted_quantile(y, w, [q])[0]
    tail = y[y <= threshold]
    tail_w = w[y <= threshold]
    if len(tail) < 10 or threshold <= 0 or tail_w.sum() <= 0:
        return np.nan
    # Hill style on inverse distance to lower bound: larger means heavier lower concentration.
    z = threshold / np.maximum(tail, 1e-9)
    return float(np.average(np.log(z), weights=tail_w))


def zscore(s):
    s = pd.Series(s, dtype=float)
    sd = s.std(ddof=0)
    if not np.isfinite(sd) or sd == 0:
        return pd.Series(np.zeros(len(s)), index=s.index)
    return (s - s.mean()) / sd


def markdown_table(df, floatfmt=".3f"):
    view = df.copy()
    for col in view.columns:
        if pd.api.types.is_float_dtype(view[col]):
            view[col] = view[col].map(lambda x: "" if pd.isna(x) else format(float(x), floatfmt.replace(".", ".")))
        else:
            view[col] = view[col].map(lambda x: "" if pd.isna(x) else str(x))
    lines = ["| " + " | ".join(view.columns) + " |", "| " + " | ".join(["---"] * len(view.columns)) + " |"]
    for _, row in view.iterrows():
        lines.append("| " + " | ".join(str(row[c]) for c in view.columns) + " |")
    return "\n".join(lines)


def tier_labels(n):
    labels = ["高压前置层", "深水竞争层", "稳态压力层"]
    if n == 1:
        return [labels[0]]
    return [labels[min(int(i / n * 3), 2)] for i in range(n)]


def clean_data():
    df = pd.read_csv(DATA)
    if "source" not in df.columns:
        df["source"] = "unknown"
    parsed = df["score"].apply(parse_score)
    parsed_df = pd.DataFrame(parsed.tolist(), columns=["score_low", "score_high", "score_type", "top_censored", "bottom_censored"])
    out = pd.concat([df, parsed_df], axis=1)
    out["score_used"] = out["score_low"]
    out["same_score"] = pd.to_numeric(out["same_score"], errors="coerce").fillna(0).astype(float)
    out["rank"] = pd.to_numeric(out["rank"], errors="coerce").fillna(0).astype(float)
    return out


def mark_tail_trim(df, trim_rate=TAIL_TRIM_RATE):
    pieces = []
    for _, g0 in df.groupby(["province", "category", "source"], dropna=False):
        g = g0.copy()
        original_total = float(g["rank"].max())
        cutoff_rank = original_total * (1 - trim_rate)
        g["original_n_total"] = original_total
        g["tail_trim_rate"] = trim_rate
        g["tail_trim_cutoff_rank"] = cutoff_rank
        g["rank_share_original"] = g["rank"] / original_total if original_total else np.nan
        g["tail_trim_excluded"] = g["rank"] > cutoff_rank
        pieces.append(g)
    return pd.concat(pieces, ignore_index=True)


def quality_table(df):
    rows = []
    for (province, category, source), g0 in df.groupby(["province", "category", "source"]):
        g = g0.sort_values(["rank", "score_used"], ascending=[True, False]).copy()
        ranks = g["rank"].to_numpy()
        same = g["same_score"].to_numpy()
        monotone = bool(np.all(np.diff(ranks) >= -1e-9))
        if len(g) > 1:
            match = np.isclose(np.diff(ranks), same[1:], atol=1e-6)
            match_rate = float(match.mean())
        else:
            match_rate = 0.0
        total = float(g["rank"].max())
        has_tail_trim = "tail_trim_excluded" in g
        trim_rate = float(g["tail_trim_rate"].max()) if has_tail_trim and "tail_trim_rate" in g else 0.0
        trim_cutoff = float(g["tail_trim_cutoff_rank"].max()) if has_tail_trim and "tail_trim_cutoff_rank" in g else np.nan
        trim_excluded_n = float(g.loc[g["tail_trim_excluded"], "same_score"].sum()) if has_tail_trim else 0.0
        top_n = float(g.loc[g["top_censored"], "same_score"].sum())
        bottom_n = float(g.loc[g["bottom_censored"], "same_score"].sum())
        valid_points = int(g["score_used"].notna().sum())
        min_score = float(g["score_used"].min())
        max_score = float(g["score_used"].max())
        is_complete = monotone and match_rate >= 0.98 and valid_points >= 200 and min_score <= 250
        formal = category == "普通类" and is_complete
        rows.append(
            {
                "province": province,
                "category": category,
                "source": source,
                "rows": len(g),
                "n_total": int(total),
                "min_score": min_score,
                "max_score_used": max_score,
                "valid_points": valid_points,
                "rank_monotone": monotone,
                "rank_diff_match_rate": match_rate,
                "top_censored_rows": int(g["top_censored"].sum()),
                "top_censored_rate": top_n / total if total else np.nan,
                "bottom_censored_rows": int(g["bottom_censored"].sum()),
                "bottom_censored_rate": bottom_n / total if total else np.nan,
                "tail_trim_rate": trim_rate,
                "tail_trim_cutoff_rank": trim_cutoff,
                "tail_trim_excluded_people": int(trim_excluded_n),
                "tail_trim_excluded_share_original": trim_excluded_n / total if total else np.nan,
                "is_complete_distribution": is_complete,
                "formal_ranking_pool": formal,
            }
        )
    return pd.DataFrame(rows)


def metrics_for_group(g0):
    g = g0.dropna(subset=["score_used"]).copy()
    original_total = float(g["original_n_total"].max()) if "original_n_total" in g else float(g["rank"].max())
    trim_rate = float(g["tail_trim_rate"].max()) if "tail_trim_rate" in g else 0.0
    trim_excluded_people = original_total - float(g["same_score"].sum()) if trim_rate else 0.0
    d = g.groupby("score_used", as_index=False).agg(
        same_score=("same_score", "sum"),
        rank=("rank", "max"),
        top_censored=("top_censored", "max"),
        bottom_censored=("bottom_censored", "max"),
    )
    d = d[d["same_score"] > 0].sort_values("score_used")
    smin, smax = float(d["score_used"].min()), float(d["score_used"].max())
    span = smax - smin
    d["x"] = (d["score_used"] - smin) / span if span > 0 else 0.5
    x = d["x"].to_numpy()
    w = d["same_score"].to_numpy()
    n_total = float(w.sum())
    x_q10, x_q25, x_q50, x_q75, x_q90 = weighted_quantile(x, w, [0.1, 0.25, 0.5, 0.75, 0.9])
    mean_x, var_x, skew = weighted_moments(x, w)
    alpha, beta = beta_fit_moments(np.clip((d["score_used"] - smin + 0.5) / (span + 1), 1e-6, 1 - 1e-6), w)
    no_top = d[~d["top_censored"]].copy()
    if len(no_top):
        no_top["r"] = no_top["same_score"] / no_top["rank"].replace(0, np.nan)
        upper25_cut = no_top["x"].quantile(0.75)
        upper10_cut = no_top["x"].quantile(0.90)
        upper25 = no_top[no_top["x"] >= upper25_cut]["r"].dropna()
        upper10 = no_top[no_top["x"] >= upper10_cut]["r"].dropna()
        mean_r_upper25 = float(upper25.mean()) if len(upper25) else np.nan
        mean_r_upper10 = float(upper10.mean()) if len(upper10) else np.nan
        cv_r_upper25 = float(upper25.std(ddof=0) / upper25.mean()) if len(upper25) and upper25.mean() else np.nan
        p90_r_upper25 = float(upper25.quantile(0.9)) if len(upper25) else np.nan
    else:
        mean_r_upper25 = mean_r_upper10 = cv_r_upper25 = p90_r_upper25 = np.nan
    top_censored_n = float(d.loc[d["top_censored"], "same_score"].sum())
    bottom_censored_n = float(d.loc[d["bottom_censored"], "same_score"].sum())
    return {
        "n_total": int(n_total),
        "n_total_original": int(original_total),
        "tail_trim_rate": trim_rate,
        "tail_trim_excluded_people": int(max(trim_excluded_people, 0)),
        "tail_trim_excluded_share_original": max(trim_excluded_people, 0) / original_total if original_total else np.nan,
        "min_score": smin,
        "max_score_used": smax,
        "score_span": span,
        "x_q10": x_q10,
        "x_q25": x_q25,
        "x_q50": x_q50,
        "x_q75": x_q75,
        "x_q90": x_q90,
        "iqr": x_q75 - x_q25,
        "mean_x": mean_x,
        "skewness": skew,
        "alpha": alpha,
        "beta": beta,
        "alpha_beta_ratio": alpha / beta if beta and np.isfinite(beta) else np.nan,
        "log_alpha_minus_log_beta": math.log(alpha) - math.log(beta) if alpha > 0 and beta > 0 else np.nan,
        "mass_x_le_025": float(w[x <= 0.25].sum() / n_total),
        "mass_x_ge_085": float(w[x >= 0.85].sum() / n_total),
        "mass_x_ge_090": float(w[x >= 0.90].sum() / n_total),
        "hill_lower_tail": hill_lower_tail(x, w),
        "mean_r_upper25": mean_r_upper25,
        "mean_r_upper10": mean_r_upper10,
        "cv_r_upper25": cv_r_upper25,
        "p90_r_upper25": p90_r_upper25,
        "top_censored_rate": top_censored_n / n_total if n_total else np.nan,
        "bottom_censored_rate": bottom_censored_n / n_total if n_total else np.nan,
    }


def build_metrics(df, quality):
    rows = []
    for (province, category, source), g in df.groupby(["province", "category", "source"]):
        m = metrics_for_group(g)
        m.update({"province": province, "category": category, "source": source})
        rows.append(m)
    metrics = pd.DataFrame(rows)
    q_cols = [
        "province",
        "category",
        "source",
        "n_total",
        "n_total_original",
        "tail_trim_rate",
        "tail_trim_excluded_people",
        "tail_trim_excluded_share_original",
        "x_q10",
        "x_q25",
        "x_q50",
        "x_q75",
        "x_q90",
        "iqr",
        "top_censored_rate",
    ]
    quantiles = metrics[q_cols].copy()
    h_cols = [
        "province",
        "category",
        "source",
        "n_total",
        "n_total_original",
        "tail_trim_rate",
        "tail_trim_excluded_people",
        "tail_trim_excluded_share_original",
        "mean_r_upper25",
        "mean_r_upper10",
        "cv_r_upper25",
        "p90_r_upper25",
        "alpha",
        "beta",
        "alpha_beta_ratio",
        "log_alpha_minus_log_beta",
        "mass_x_le_025",
        "x_q10",
        "mass_x_ge_085",
        "mass_x_ge_090",
        "skewness",
        "hill_lower_tail",
        "top_censored_rate",
    ]
    hypothesis = metrics[h_cols].copy()
    quality_cols = quality[["province", "category", "source", "is_complete_distribution", "formal_ranking_pool"]]
    ranking = metrics[metrics["category"].eq("普通类")].merge(quality_cols, on=["province", "category", "source"], how="left").copy()
    components = {
        "z_mean_r_upper25": ranking["mean_r_upper25"],
        "z_alpha": ranking["alpha"],
        "z_neg_mass_x_le_025": -ranking["mass_x_le_025"],
        "z_neg_skewness": -ranking["skewness"],
        "z_mass_x_ge_085": ranking["mass_x_ge_085"],
        "z_x_q50": ranking["x_q50"],
    }
    for name, values in components.items():
        ranking[name] = zscore(values)
    z_cols = list(components.keys())
    ranking["rollness_index"] = ranking[z_cols].sum(axis=1)
    ranking = ranking.sort_values("rollness_index", ascending=False).reset_index(drop=True)
    ranking["rank_no"] = np.arange(1, len(ranking) + 1)
    ranking["tier"] = tier_labels(len(ranking))
    return quantiles, hypothesis, ranking


def setup_mobile_fig(height):
    plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "PingFang SC", "Heiti TC", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    fig = plt.figure(figsize=(12.4, height), dpi=100, facecolor=BG)
    return fig


def add_title(fig, title, subtitle=None):
    fig.text(0.045, 0.965, title, fontsize=34, weight="bold", color=INK, va="top")
    if subtitle:
        fig.text(0.045, 0.925, subtitle, fontsize=20, color=MUTED, va="top", linespacing=1.35)


def savefig(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / name, facecolor=BG, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)


def plot_quantile_overview(ranking):
    d = ranking.sort_values("x_q50", ascending=True).copy()
    fig = setup_mobile_fig(max(9, 0.42 * len(d) + 3.0))
    add_title(fig, "分位数先看大势", "横线是 25%-75% 区间，圆点是中位数；越靠右，整体越靠高分端")
    ax = fig.add_axes([0.26, 0.08, 0.68, 0.78], facecolor=BG)
    y = np.arange(len(d))
    labels = d["province"].tolist()
    ax.hlines(y, d["x_q25"], d["x_q75"], color=BLUE, lw=8, alpha=0.65)
    ax.scatter(d["x_q50"], y, s=130, color=PINK, zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=18, color=MUTED)
    ax.set_xlabel("归一化分数位置", fontsize=20, color=INK)
    ax.tick_params(axis="x", labelsize=16, colors=MUTED)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=GRID, lw=1.2)
    for spine in ax.spines.values():
        spine.set_visible(False)
    savefig(fig, "01_mobile_quantile_overview.png")


def plot_median_ranking(ranking):
    d = ranking.sort_values("x_q50", ascending=True).copy()
    fig = setup_mobile_fig(max(9, 0.42 * len(d) + 3.0))
    add_title(fig, "中位数排名", "只看探索性指标：中位数越高，普通考生整体越靠前")
    ax = fig.add_axes([0.25, 0.08, 0.69, 0.78], facecolor=BG)
    colors = [PINK if v >= d["x_q50"].quantile(0.8) else BLUE for v in d["x_q50"]]
    ax.barh(d["province"], d["x_q50"], color=colors, alpha=0.92)
    ax.set_xlabel("x_q50", fontsize=20, color=INK)
    ax.tick_params(axis="both", labelsize=17, colors=MUTED)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=GRID, lw=1.2)
    for spine in ax.spines.values():
        spine.set_visible(False)
    savefig(fig, "02_mobile_median_ranking.png")


def plot_h1(ranking):
    d = ranking.sort_values("mean_r_upper25", ascending=True).copy()
    fig = setup_mobile_fig(max(9, 0.42 * len(d) + 3.0))
    add_title(fig, "H1：一分能甩开多少人", "高分段 r(s)=本分人数/该分及以上累计人数；顶端合并行已剔除")
    ax = fig.add_axes([0.25, 0.08, 0.69, 0.78], facecolor=BG)
    ax.barh(d["province"], d["mean_r_upper25"] * 100, color=PINK, alpha=0.9)
    ax.set_xlabel("高分段平均甩人效率（%）", fontsize=20, color=INK)
    ax.tick_params(axis="both", labelsize=17, colors=MUTED)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=GRID, lw=1.2)
    for spine in ax.spines.values():
        spine.set_visible(False)
    savefig(fig, "03_mobile_h1_elimination_efficiency.png")


def plot_h2(ranking):
    d = ranking.sort_values("alpha", ascending=True).copy()
    fig = setup_mobile_fig(max(9, 0.42 * len(d) + 3.0))
    add_title(fig, "H2：低分段清空速度", "Beta α 越大，左尾越轻；低分段人数越少，整体更向前挤")
    ax = fig.add_axes([0.25, 0.08, 0.69, 0.78], facecolor=BG)
    ax.barh(d["province"], d["alpha"], color=GOLD, alpha=0.9)
    ax.set_xlabel("Beta α", fontsize=20, color=INK)
    ax.tick_params(axis="both", labelsize=17, colors=MUTED)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=GRID, lw=1.2)
    for spine in ax.spines.values():
        spine.set_visible(False)
    savefig(fig, "04_mobile_h2_left_tail_clearance.png")


def plot_h3(ranking):
    d = ranking.sort_values("mass_x_ge_085", ascending=True).copy()
    fig = setup_mobile_fig(max(9, 0.42 * len(d) + 3.0))
    add_title(fig, "H3：高分段拥挤度", "固定看 x≥0.85 的人数占比；越高说明高分端越拥挤")
    ax = fig.add_axes([0.25, 0.08, 0.69, 0.78], facecolor=BG)
    ax.barh(d["province"], d["mass_x_ge_085"] * 100, color=PINK, alpha=0.9)
    ax.set_xlabel("x≥0.85 人数占比（%）", fontsize=20, color=INK)
    ax.tick_params(axis="both", labelsize=17, colors=MUTED)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=GRID, lw=1.2)
    for spine in ax.spines.values():
        spine.set_visible(False)
    savefig(fig, "05_mobile_h3_top_crowding.png")


def plot_tiers(ranking):
    d = ranking.sort_values("rollness_index", ascending=True).copy()
    tier_color = {"高压前置层": PINK, "深水竞争层": GOLD, "稳态压力层": BLUE}
    fig = setup_mobile_fig(max(9, 0.42 * len(d) + 3.0))
    add_title(fig, "综合卷度三层观察", "综合 H1、H2、H3 与中位数位置；三层都代表高考竞争压力，只是结构不同")
    ax = fig.add_axes([0.25, 0.08, 0.69, 0.78], facecolor=BG)
    colors = [tier_color[t] for t in d["tier"]]
    ax.barh(d["province"], d["rollness_index"], color=colors, alpha=0.93)
    ax.axvline(0, color=MUTED, lw=1.5)
    ax.set_xlabel("综合卷度指数", fontsize=20, color=INK)
    ax.tick_params(axis="both", labelsize=17, colors=MUTED)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=GRID, lw=1.2)
    for spine in ax.spines.values():
        spine.set_visible(False)
    savefig(fig, "06_mobile_rollness_tiers.png")


def plot_key_findings(ranking):
    top = ranking.head(5)
    second = ranking[ranking["tier"] == "深水竞争层"].head(5)
    fig = setup_mobile_fig(13.5)
    add_title(fig, "关键结论卡片", "这是分布结构意义上的“卷”，不是试卷难度或录取难度")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    cards = [
        ("高压前置层", "、".join(top["province"].tolist()), PINK),
        ("深水竞争层", "、".join(second["province"].tolist()) if len(second) else "样本不足", GOLD),
        ("最需要留意的口径", "顶端合并段按下界计入；甩人效率剔除顶端合并行", BLUE),
        ("读图顺序", "先看分位数大势，再看 H1/H2/H3，最后看三层观察", GREEN),
    ]
    y = 0.78
    for title, body, color in cards:
        ax.add_patch(plt.Rectangle((0.06, y - 0.12), 0.88, 0.105, facecolor="#fffdf8", edgecolor=GRID, lw=1.5))
        ax.add_line(plt.Line2D([0.09, 0.09], [y - 0.105, y - 0.035], color=color, lw=10, solid_capstyle="round"))
        ax.text(0.13, y - 0.045, title, fontsize=23, weight="bold", color=INK, va="center")
        ax.text(0.13, y - 0.087, body, fontsize=18, color=MUTED, va="center", wrap=True)
        y -= 0.16
    savefig(fig, "07_mobile_key_findings.png")


def write_report(quality, quantiles, hypothesis, ranking):
    top = ranking.head(5)
    tier_groups = ranking.groupby("tier")["province"].apply(lambda x: "、".join(x)).to_dict()
    excluded = quality[(quality["category"] == "普通类") & (~quality["formal_ranking_pool"])].copy()
    excluded_text = "、".join(excluded["province"].tolist()) if len(excluded) else "无"
    lines = [
        "# 2025 高考“卷度”分布分析",
        "",
        "数据源：`/Users/sousekilyu/Documents/cli-chat/gaokao_2025_data/gaokao_2025_all.csv`。图表统一展示所有普通类省份；数据完整性用质量字段标注。",
        "",
        "## 一、探索性分位数分析",
        "先用归一化分位数观察各省普通类分布位置。`x_q50` 越高，说明中位考生越靠高分端；`IQR` 越小，说明分布越集中。",
        "",
        markdown_table(
            quantiles.merge(ranking[["province", "rollness_index", "tier"]], on="province", how="inner")
            .sort_values("x_q50", ascending=False)
            .head(10)[["province", "x_q25", "x_q50", "x_q75", "iqr", "top_censored_rate"]]
        ),
        "",
        "## 二、假设驱动分析",
        "- H1 单位分甩人效率：高分段 `r(s)=n_s/N_{>=s}` 越高，说明一分越能甩开同层考生。",
        "- H2 低分段清空速度：Beta `alpha` 越大、低分固定阈值质量越小，说明左尾越轻。",
        "- H3 高分段拥挤度：`mass_x_ge_085` 越大、偏度越负，说明高分端越拥挤。",
        "",
        "## 三、综合三层观察",
        f"- 高压前置层：{tier_groups.get('高压前置层', '')}",
        f"- 深水竞争层：{tier_groups.get('深水竞争层', '')}",
        f"- 稳态压力层：{tier_groups.get('稳态压力层', '')}",
        "",
        "## 综合排名前十",
        markdown_table(
            ranking.head(10)[
                [
                    "rank_no",
                    "province",
                    "tier",
                    "rollness_index",
                    "mean_r_upper25",
                    "alpha",
                    "mass_x_le_025",
                    "skewness",
                    "mass_x_ge_085",
                    "x_q50",
                ]
            ]
        ),
        "",
        "## 口径说明",
        "- 顶端合并段如 `680-750` 按 680 计入，这是保守处理。",
        "- H1 甩人效率剔除顶端合并行，避免顶端合并导致 `r=1`。",
        f"- 数据完整性需谨慎：{excluded_text}。这些省份仍展示在图表中，但主要问题是低分段覆盖不完整、最低分过高或只覆盖高分段。",
        "- 这是分布结构意义上的卷度，不代表试卷难度、教育质量或录取难度。",
        "- 普通类图表包含所有普通类省份；山西历史/物理数据点不足且只覆盖高分段，不与普通类混排。",
    ]
    (OUT / "report.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    cleaned = clean_data()
    quality = quality_table(cleaned)
    quantiles, hypothesis, ranking = build_metrics(cleaned, quality)

    cleaned.to_csv(OUT / "cleaned_score_points.csv", index=False)
    quality.to_csv(OUT / "data_quality.csv", index=False)
    quantiles.to_csv(OUT / "quantile_metrics.csv", index=False)
    hypothesis.to_csv(OUT / "hypothesis_metrics.csv", index=False)
    ranking.to_csv(OUT / "rollness_ranking.csv", index=False)

    plot_quantile_overview(ranking)
    plot_median_ranking(ranking)
    plot_h1(ranking)
    plot_h2(ranking)
    plot_h3(ranking)
    plot_tiers(ranking)
    plot_key_findings(ranking)
    write_report(quality, quantiles, hypothesis, ranking)

    print(f"written {OUT}")
    print(ranking[["rank_no", "province", "tier", "rollness_index"]].head(10).to_string(index=False))


if __name__ == "__main__":
    main()
