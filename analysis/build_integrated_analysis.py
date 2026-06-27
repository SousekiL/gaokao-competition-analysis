import math
import os
import re
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/work/.mplconfig")

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd
from scipy.stats import beta as beta_dist


DATA = Path("/Users/sousekilyu/Documents/cli-chat/gaokao_2025_data/gaokao_2025_all.csv")
XINJIANG_PARSED = Path("/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/work/gaokao_rollness_v2/xinjiang_score_points.csv")
REPLACEMENT_PARSED = Path("/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/work/gaokao_rollness_v2/replacement_score_points.csv")
OUT = Path("/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/outputs/gaokao_rollness_v2")
FIG = OUT / "figures_mobile"
UNDERGRAD = Path("/Users/sousekilyu/Documents/cli-chat/gaokao_2025_data/undergraduate_cutoff_2025.csv")
UNDERGRAD_FALLBACK = OUT / "undergraduate_lines_2025.csv"
UNDERGRAD_TEMPLATE = OUT / "undergraduate_lines_2025_template.csv"

TAIL_TRIM_RATE = 0.10
BG = "#f6f1e8"
INK = "#20282d"
MUTED = "#5b6573"
GRID = "#ded6c6"
PINK = "#d84f8a"
BLUE = "#347894"
GOLD = "#b88935"
GREEN = "#4d8f6f"
ORANGE = "#e48742"
CATEGORY_COLORS = {"历史类": PINK, "物理类": BLUE, "普通类": GOLD}

UNDERGRAD_COLS = [
    "province",
    "category",
    "undergrad_line_score",
    "above_undergrad_count",
    "total_count",
    "above_undergrad_rate",
    "line_below_table_min",
    "line_above_table_max",
    "source",
    "source_quality",
]


def parse_score(value):
    s = str(value).strip()
    nums = [int(x) for x in re.findall(r"\d+", s)]
    if not nums:
        return np.nan, np.nan, "bad", False
    if "以上" in s:
        return nums[0], np.nan, "top_merged", True
    if "-" in s or "→" in s:
        low = nums[0]
        high = nums[1] if len(nums) > 1 else nums[0]
        if high > low and high >= 700:
            return low, high, "top_merged", True
        if high != low:
            return low, high, "range", False
    return nums[0], nums[0], "single", False


def weighted_quantile(values, weights, qs):
    values = np.asarray(values, dtype=float)
    weights = np.asarray(weights, dtype=float)
    ok = np.isfinite(values) & np.isfinite(weights) & (weights > 0)
    values, weights = values[ok], weights[ok]
    if len(values) == 0 or weights.sum() <= 0:
        return [np.nan for _ in qs]
    order = np.argsort(values)
    values, weights = values[order], weights[order]
    cum = np.cumsum(weights)
    return np.interp(np.asarray(qs) * cum[-1], cum, values).tolist()


def weighted_moments(x, w):
    x = np.asarray(x, dtype=float)
    w = np.asarray(w, dtype=float)
    mu = np.average(x, weights=w)
    var = np.average((x - mu) ** 2, weights=w)
    sd = math.sqrt(var) if var > 0 else np.nan
    skew = np.average((x - mu) ** 3, weights=w) / (sd**3) if np.isfinite(sd) and sd > 0 else np.nan
    return mu, var, skew


def beta_fit_moments(x, w):
    mean, var, _ = weighted_moments(x, w)
    common = mean * (1 - mean) / var - 1 if var > 0 else np.nan
    alpha = mean * common
    beta = (1 - mean) * common
    if not (np.isfinite(alpha) and np.isfinite(beta) and alpha > 0 and beta > 0):
        return np.nan, np.nan
    return alpha, beta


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
            view[col] = view[col].map(lambda x: "" if pd.isna(x) else format(float(x), floatfmt))
        else:
            view[col] = view[col].map(lambda x: "" if pd.isna(x) else str(x))
    lines = ["| " + " | ".join(view.columns) + " |", "| " + " | ".join(["---"] * len(view.columns)) + " |"]
    for _, row in view.iterrows():
        lines.append("| " + " | ".join(str(row[c]) for c in view.columns) + " |")
    return "\n".join(lines)


def setup_fig(height):
    plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "PingFang SC", "Heiti TC", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    return plt.figure(figsize=(12.4, height), dpi=100, facecolor=BG)


def setup_fig_size(width, height):
    plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "PingFang SC", "Heiti TC", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    return plt.figure(figsize=(width, height), dpi=100, facecolor=BG)


def add_title(fig, title, subtitle):
    fig.text(0.045, 0.965, title, fontsize=32, weight="bold", color=INK, va="top")
    fig.text(0.045, 0.925, subtitle, fontsize=18, color=MUTED, va="top", linespacing=1.35)


def savefig(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / name, facecolor=BG, bbox_inches="tight", pad_inches=0.24)
    plt.close(fig)


def load_clean():
    df = pd.read_csv(DATA)
    if REPLACEMENT_PARSED.exists():
        repl = pd.read_csv(REPLACEMENT_PARSED)[["province", "category", "score", "same_score", "rank"]]
        replacement_provinces = set(repl["province"].unique())
        df = df[~df["province"].isin(replacement_provinces)].copy()
        df = pd.concat([df, repl], ignore_index=True)
    if XINJIANG_PARSED.exists():
        xj = pd.read_csv(XINJIANG_PARSED)[["province", "category", "score", "same_score", "rank"]]
        df = pd.concat([df, xj], ignore_index=True)
    if "source" not in df.columns:
        df["source"] = "unknown"
    parsed = pd.DataFrame(df["score"].map(parse_score).tolist(), columns=["score_low", "score_high", "score_type", "top_censored"])
    df = pd.concat([df, parsed], axis=1)
    df["score_used"] = df["score_low"]
    df["same_score"] = pd.to_numeric(df["same_score"], errors="coerce")
    df["rank"] = pd.to_numeric(df["rank"], errors="coerce")
    df = df.dropna(subset=["province", "category", "score_used", "same_score", "rank"]).copy()
    return df


def data_quality(df):
    rows = []
    for (province, category), g0 in df.groupby(["province", "category"]):
        g = g0.sort_values("rank").copy()
        ranks = g["rank"].to_numpy()
        same = g["same_score"].to_numpy()
        match_rate = float(np.isclose(np.diff(ranks), same[1:], atol=1e-6).mean()) if len(g) > 1 else 0.0
        total = float(g["rank"].max())
        min_score = float(g["score_used"].min())
        max_score = float(g["score_used"].max())
        bottom10 = g[g["rank"] > total * 0.9]
        low_tail_truncated = bool(min_score != 0)
        tail_status = "尾部无截断" if not low_tail_truncated else "尾部有截断"
        exclusion_reason = "尾部数据未覆盖到0分，按统一口径不进入主分析" if low_tail_truncated else ""
        rows.append(
            {
                "province": province,
                "category": category,
                "rows": len(g),
                "n_total": int(total),
                "min_score": min_score,
                "max_score_used": max_score,
                "rank_monotone": bool(np.all(np.diff(ranks) >= -1e-9)),
                "rank_diff_match_rate": match_rate,
                "low_tail_truncated": low_tail_truncated,
                "tail_status": tail_status,
                "include_in_main": not low_tail_truncated,
                "exclusion_reason": exclusion_reason,
                "bottom10_score_low": float(bottom10["score_used"].min()) if len(bottom10) else np.nan,
                "bottom10_score_high": float(bottom10["score_used"].max()) if len(bottom10) else np.nan,
                "top_censored_rate": float(g.loc[g["top_censored"], "same_score"].sum() / total) if total else np.nan,
            }
        )
    return pd.DataFrame(rows)


def point_gain(df, quality):
    rows = []
    for (province, category), g0 in df.groupby(["province", "category"]):
        g = g0.sort_values("rank").copy()
        total = float(g["rank"].max())
        row = {"province": province, "category": category, "n_total": int(total)}
        for label, limit in [("top25", 0.25), ("top50", 0.50), ("top75", 0.75)]:
            d = g[(g["rank"] <= total * limit) & (g["score_type"].eq("single"))].copy()
            avg_people = float(d["same_score"].mean()) if len(d) else np.nan
            avg_share = float((d["same_score"] / total).mean()) if len(d) else np.nan
            row[f"{label}_avg_people_passed_per_point"] = avg_people
            row[f"{label}_avg_per_mille_passed_per_point"] = avg_share * 1000 if pd.notna(avg_share) else np.nan
            row[f"{label}_score_points_used"] = int(len(d))
        rows.append(row)
    out = pd.DataFrame(rows)
    flags = quality[["province", "category", "low_tail_truncated", "tail_status", "include_in_main", "exclusion_reason"]]
    return out.merge(flags, on=["province", "category"], how="left")


def beta_trim10_metrics(df, quality):
    rows = []
    for (province, category), g0 in df.groupby(["province", "category"]):
        g = g0.copy()
        original_total = float(g["rank"].max())
        kept = g[g["rank"] <= original_total * (1 - TAIL_TRIM_RATE)].copy()
        kept = kept.groupby("score_used", as_index=False).agg(
            same_score=("same_score", "sum"),
            rank=("rank", "max"),
            top_censored=("top_censored", "max"),
        )
        kept = kept[kept["same_score"] > 0].sort_values("score_used")
        if len(kept) < 20:
            continue
        smin, smax = float(kept["score_used"].min()), float(kept["score_used"].max())
        span = smax - smin
        kept["x"] = (kept["score_used"] - smin) / span if span > 0 else 0.5
        x = kept["x"].to_numpy()
        w = kept["same_score"].to_numpy()
        n_kept = float(w.sum())
        x_q10, x_q25, x_q50, x_q75, x_q90 = weighted_quantile(x, w, [0.1, 0.25, 0.5, 0.75, 0.9])
        mean_x, _, skewness = weighted_moments(x, w)
        beta_x = np.clip((kept["score_used"] - smin + 0.5) / (span + 1), 1e-6, 1 - 1e-6)
        alpha, beta = beta_fit_moments(beta_x, w)
        no_top = kept[~kept["top_censored"]].copy()
        no_top["r"] = no_top["same_score"] / no_top["rank"].replace(0, np.nan)
        upper25 = no_top[no_top["rank"] <= original_total * 0.25]["r"].dropna()
        rows.append(
            {
                "province": province,
                "category": category,
                "n_total_original": int(original_total),
                "n_total_trim10": int(n_kept),
                "trim10_excluded_share": 1 - n_kept / original_total if original_total else np.nan,
                "min_score_trim10": smin,
                "max_score_trim10": smax,
                "x_q10_trim10": x_q10,
                "x_q25_trim10": x_q25,
                "x_q50_trim10": x_q50,
                "x_q75_trim10": x_q75,
                "x_q90_trim10": x_q90,
                "mean_x_trim10": mean_x,
                "skewness_trim10": skewness,
                "alpha_trim10": alpha,
                "beta_trim10": beta,
                "beta_mean_trim10": alpha / (alpha + beta) if alpha > 0 and beta > 0 else np.nan,
                "alpha_beta_ratio_trim10": alpha / beta if beta > 0 else np.nan,
                "log_alpha_minus_log_beta_trim10": math.log(alpha) - math.log(beta) if alpha > 0 and beta > 0 else np.nan,
                "mass_x_le_025_trim10": float(w[x <= 0.25].sum() / n_kept),
                "mass_x_ge_085_trim10": float(w[x >= 0.85].sum() / n_kept),
                "mean_r_upper25": float(upper25.mean()) if len(upper25) else np.nan,
            }
        )
    out = pd.DataFrame(rows)
    out = out.merge(
        quality[["province", "category", "low_tail_truncated", "tail_status", "include_in_main", "exclusion_reason"]],
        on=["province", "category"],
        how="left",
    )
    return out


def add_rollness(metrics):
    d = metrics[metrics["include_in_main"].fillna(True)].copy()
    components = {
        "z_mean_r_upper25": d["mean_r_upper25"],
        "z_alpha": d["alpha_trim10"],
        "z_neg_mass_x_le_025": -d["mass_x_le_025_trim10"],
        "z_neg_skewness": -d["skewness_trim10"],
        "z_mass_x_ge_085": d["mass_x_ge_085_trim10"],
        "z_x_q50": d["x_q50_trim10"],
    }
    for col, values in components.items():
        d[col] = zscore(values)
    d["rollness_index_trim10"] = d[list(components.keys())].sum(axis=1)
    d["rank_in_category"] = d.groupby("category")["rollness_index_trim10"].rank(method="first", ascending=False).astype(int)
    return d.sort_values(["category", "rank_in_category"])


def paired_comparison(group_metrics, point_metrics):
    hp = group_metrics[group_metrics["category"].isin(["历史类", "物理类"])].copy()
    base_cols = [
        "province",
        "category",
        "rollness_index_trim10",
        "beta_mean_trim10",
        "skewness_trim10",
        "alpha_trim10",
        "beta_trim10",
        "low_tail_truncated",
    ]
    wide = hp[base_cols].pivot(index="province", columns="category")
    wide.columns = [f"{metric}_{cat}" for metric, cat in wide.columns]
    wide = wide.reset_index()
    point = point_metrics[point_metrics["category"].isin(["历史类", "物理类"])].copy()
    pcols = ["top25_avg_per_mille_passed_per_point", "top50_avg_per_mille_passed_per_point", "top75_avg_per_mille_passed_per_point"]
    pwide = point[["province", "category"] + pcols].pivot(index="province", columns="category")
    pwide.columns = [f"{metric}_{cat}" for metric, cat in pwide.columns]
    out = wide.merge(pwide.reset_index(), on="province", how="left")
    out = out.dropna(subset=["rollness_index_trim10_历史类", "rollness_index_trim10_物理类"]).copy()
    out["delta_rollness_history_minus_physics"] = out["rollness_index_trim10_历史类"] - out["rollness_index_trim10_物理类"]
    out["delta_beta_mean_history_minus_physics"] = out["beta_mean_trim10_历史类"] - out["beta_mean_trim10_物理类"]
    out["delta_skewness_history_minus_physics"] = out["skewness_trim10_历史类"] - out["skewness_trim10_物理类"]
    for col in pcols:
        out[f"delta_{col}_history_minus_physics"] = out[f"{col}_历史类"] - out[f"{col}_物理类"]
    out["more_forward_group"] = np.select(
        [out["delta_rollness_history_minus_physics"] > 0.5, out["delta_rollness_history_minus_physics"] < -0.5],
        ["历史组更前置", "物理组更前置"],
        default="两组接近",
    )
    return out.sort_values("delta_rollness_history_minus_physics", ascending=False)


def load_undergrad_lines():
    source = UNDERGRAD if UNDERGRAD.exists() else UNDERGRAD_FALLBACK
    if not source.exists():
        return None
    lines = pd.read_csv(source)
    rename = {
        "undergraduate_line": "undergrad_line_score",
        "本科线": "undergrad_line_score",
        "本科批线": "undergrad_line_score",
        "线上人数": "above_undergrad_count",
    }
    lines = lines.rename(columns={k: v for k, v in rename.items() if k in lines.columns})
    required = {"province", "category", "undergrad_line_score"}
    missing = required - set(lines.columns)
    if missing:
        raise ValueError(f"本科线表缺少字段: {sorted(missing)}")
    if "above_undergrad_count" not in lines.columns:
        lines["above_undergrad_count"] = np.nan
    if "source" not in lines.columns:
        lines["source"] = ""
    if "source_quality" not in lines.columns:
        lines["source_quality"] = ""
    lines["category"] = lines["category"].replace({"文科": "历史类", "理科": "物理类"})
    lines["category"] = lines["category"].astype(str).str.replace("文科A类", "历史类", regex=False)
    lines["category"] = lines["category"].astype(str).str.replace("文科B类", "历史类", regex=False)
    lines["category"] = lines["category"].astype(str).str.replace("理科A类", "物理类", regex=False)
    lines["category"] = lines["category"].astype(str).str.replace("理科B类", "物理类", regex=False)
    return lines


def undergraduate_metrics(df, group_metrics, quality):
    template = pd.DataFrame(
        columns=["province", "category", "undergrad_line_score", "above_undergrad_count", "source", "source_quality"]
    )
    lines = load_undergrad_lines()
    if lines is None:
        template.to_csv(UNDERGRAD_TEMPLATE, index=False)
        merged_cols = list(group_metrics.columns) + [c for c in UNDERGRAD_COLS if c not in group_metrics.columns]
        quad_cols = merged_cols + ["quadrant_type"]
        return (
            pd.DataFrame(columns=UNDERGRAD_COLS),
            pd.DataFrame(columns=UNDERGRAD_COLS),
            pd.DataFrame(columns=merged_cols),
            pd.DataFrame(columns=quad_cols),
            pd.DataFrame(columns=list(template.columns) + ["unmatched_reason"]),
        )
    rows = []
    unmatched = []
    quality_flags = quality[["province", "category", "include_in_main", "exclusion_reason"]]
    for _, line in lines.iterrows():
        province, category = line["province"], line["category"]
        g = df[(df["province"].eq(province)) & (df["category"].eq(category))].copy()
        if g.empty:
            unmatched.append(
                {
                    "province": province,
                    "category": category,
                    "undergrad_line_score": line["undergrad_line_score"],
                    "above_undergrad_count": line.get("above_undergrad_count", np.nan),
                    "source": line.get("source", ""),
                    "source_quality": line.get("source_quality", ""),
                    "unmatched_reason": "一分一段表中没有同省同类别数据",
                }
            )
            continue
        total = float(g["rank"].max())
        score = float(line["undergrad_line_score"])
        min_score, max_score = float(g["score_used"].min()), float(g["score_used"].max())
        below, above = score < min_score, score > max_score
        if pd.notna(line.get("above_undergrad_count", np.nan)):
            count = float(line["above_undergrad_count"])
        elif below or above:
            count = np.nan
        else:
            eligible = g[g["score_used"] >= score].sort_values("score_used")
            count = float(eligible["rank"].max()) if len(eligible) else np.nan
        rows.append(
            {
                "province": province,
                "category": category,
                "undergrad_line_score": score,
                "above_undergrad_count": count,
                "total_count": total,
                "above_undergrad_rate": count / total if total and pd.notna(count) else np.nan,
                "line_below_table_min": below,
                "line_above_table_max": above,
                "source": line.get("source", ""),
                "source_quality": line.get("source_quality", ""),
            }
        )
    metrics = pd.DataFrame(rows)
    if not metrics.empty:
        metrics = metrics.merge(quality_flags, on=["province", "category"], how="left")
    main_metrics = metrics[metrics["include_in_main"].fillna(True)].copy() if not metrics.empty else metrics
    ranking = main_metrics.sort_values(["category", "above_undergrad_rate"], ascending=[True, False]).copy()
    merged = group_metrics.merge(metrics, on=["province", "category"], how="inner")
    quad = quadrant_classification(merged)
    return metrics, ranking, merged, quad, pd.DataFrame(unmatched)


def quadrant_classification(df):
    if df.empty or "above_undergrad_rate" not in df:
        return pd.DataFrame()
    out = df.dropna(subset=["rollness_index_trim10", "above_undergrad_rate"]).copy()
    if out.empty:
        return out
    x_cut = 0.0
    y_cut = 0.5
    out["quadrant_type"] = np.select(
        [
            (out["rollness_index_trim10"] >= x_cut) & (out["above_undergrad_rate"] < y_cut),
            (out["rollness_index_trim10"] >= x_cut) & (out["above_undergrad_rate"] >= y_cut),
            (out["rollness_index_trim10"] < x_cut) & (out["above_undergrad_rate"] < y_cut),
            (out["rollness_index_trim10"] < x_cut) & (out["above_undergrad_rate"] >= y_cut),
        ],
        ["高压窄口型", "高压宽口型", "稳态窄口型", "稳态宽口型"],
        default="未分类",
    )
    return out.sort_values(["category", "quadrant_type", "province"])


def coverage_summary(points, group_rollness, undergrad_rank, excluded, unmatched_undergrad):
    modules = [
        ("甩分", points),
        ("Beta/卷度", group_rollness),
        ("本科线通过率", undergrad_rank),
        ("剔除", excluded),
        ("本科线未匹配", unmatched_undergrad),
    ]
    rows = []
    for module, d in modules:
        if d is None or d.empty or "province" not in d.columns:
            rows.append({"module": module, "category": "", "province_count": 0, "row_count": 0, "provinces": ""})
            continue
        if "category" in d.columns:
            for category, g in d.groupby("category"):
                rows.append(
                    {
                        "module": module,
                        "category": category,
                        "province_count": int(g["province"].nunique()),
                        "row_count": int(len(g)),
                        "provinces": "、".join(sorted(g["province"].dropna().astype(str).unique())),
                    }
                )
        else:
            rows.append(
                {
                    "module": module,
                    "category": "",
                    "province_count": int(d["province"].nunique()),
                    "row_count": int(len(d)),
                    "provinces": "、".join(sorted(d["province"].dropna().astype(str).unique())),
                }
            )
    return pd.DataFrame(rows)


def barh(df, value, label, title, subtitle, out_name, category=None, color=BLUE, color_by_category=False):
    d = df.copy()
    if category:
        d = d[d["category"].eq(category)].copy()
    d = d.dropna(subset=[value]).sort_values(value, ascending=True)
    fig = setup_fig(max(9, 0.42 * len(d) + 3.2))
    add_title(fig, title, subtitle)
    ax = fig.add_axes([0.26, 0.08, 0.68, 0.78], facecolor=BG)
    labels = (d["province"] + " " + d["category"].str.replace("类", "")).tolist() if "category" in d else d["province"].tolist()
    if "low_tail_truncated" in d.columns:
        labels = [f"{label}*" if bool(flag) else label for label, flag in zip(labels, d["low_tail_truncated"])]
    vals = d[value].to_numpy()
    colors = d["category"].map(CATEGORY_COLORS).fillna(color).tolist() if color_by_category and "category" in d.columns else color
    ax.barh(labels, vals, color=colors, alpha=0.9)
    ax.set_xlabel(label, fontsize=18, color=INK)
    ax.tick_params(axis="both", labelsize=14, colors=MUTED)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=GRID, lw=1.1)
    for spine in ax.spines.values():
        spine.set_visible(False)
    savefig(fig, out_name)


def category_label(category):
    return {"历史类": "历史组", "物理类": "物理组", "普通类": "普通/综合"}.get(category, category)


def format_value(value, kind="number"):
    if not np.isfinite(value):
        return ""
    if kind == "percent":
        return f"{value * 100:.1f}%"
    if kind == "permille":
        return f"{value:.2f}‰"
    if kind == "index":
        return f"{value:.2f}"
    if abs(value) >= 100:
        return f"{value:.0f}"
    return f"{value:.2f}"


def compact_xlim(vals):
    vals = np.asarray(vals, dtype=float)
    vals = vals[np.isfinite(vals)]
    if len(vals) == 0:
        return 0, 1, 0
    lo, hi = float(vals.min()), float(vals.max())
    span = hi - lo
    if span <= 1e-9:
        span = max(abs(hi) * 0.1, 1.0)
        lo, hi = hi - span / 2, hi + span / 2
    pad = max(span * 0.28, abs(hi) * 0.025, 0.02)
    if lo >= 0:
        xmin = max(0.0, lo - pad)
        if xmin == 0 and lo > pad * 2:
            xmin = lo - pad
        xbase = xmin
    elif hi <= 0:
        xmin = lo - pad
        xbase = hi + pad
    else:
        xmin = lo - pad
        xbase = 0.0
    xmax = hi + pad
    return xmin, xmax, xbase


def compact_barh_panels(df, value, title, subtitle, out_name, categories=None, value_kind="number", ascending=True, max_rows=None):
    categories = categories or ["历史类", "物理类", "普通类"]
    panels = []
    for cat in categories:
        d = df[df["category"].eq(cat)].dropna(subset=[value]).copy()
        if d.empty:
            continue
        d = d.sort_values(value, ascending=ascending)
        if max_rows and len(d) > max_rows:
            d = d.tail(max_rows) if ascending else d.head(max_rows)
        panels.append((cat, d))
    if not panels:
        return
    ratios = [max(2.3, 0.31 * len(d) + 0.55) for _, d in panels]
    fig = setup_fig(sum(ratios) + 1.5)
    add_title(fig, title, subtitle)
    gs = fig.add_gridspec(
        len(panels),
        1,
        left=0.24,
        right=0.88,
        top=0.87,
        bottom=0.055,
        hspace=0.07,
        height_ratios=ratios,
    )
    for i, (cat, d) in enumerate(panels):
        ax = fig.add_subplot(gs[i, 0], facecolor=BG)
        vals = d[value].to_numpy(dtype=float)
        labels = d["province"].tolist()
        xmin, xmax, xbase = compact_xlim(vals)
        widths = vals - xbase
        y = np.arange(len(d))
        color = CATEGORY_COLORS.get(cat, GREEN)
        ax.barh(y, widths, left=xbase, color=color, alpha=0.88, height=0.56)
        label_pad = (xmax - xmin) * 0.018
        for yi, v in zip(y, vals):
            ha = "left"
            x = v + label_pad
            if x > xmax - label_pad * 0.5:
                x = v - label_pad
                ha = "right"
            ax.text(x, yi, format_value(v, value_kind), va="center", ha=ha, fontsize=13, color=INK)
        ax.set_yticks(y, labels)
        ax.set_xlim(xmin, xmax)
        if value_kind == "percent":
            ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x * 100:.0f}%"))
        elif value_kind == "permille":
            ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:.1f}"))
        ax.set_title(category_label(cat), loc="left", fontsize=18, weight="bold", color=color, pad=8)
        ax.tick_params(axis="x", labelsize=12, colors=MUTED)
        ax.tick_params(axis="y", labelsize=13, colors=MUTED, length=0)
        ax.grid(axis="x", color=GRID, lw=1.0)
        for spine in ax.spines.values():
            spine.set_visible(False)
    savefig(fig, out_name)


def plot_pair(pair):
    d = pair.sort_values("delta_rollness_history_minus_physics", ascending=True)
    fig = setup_fig(max(10, len(d) * 0.45 + 3.2))
    add_title(fig, "历史组 vs 物理组：谁更前置", "正值表示历史组更前置，负值表示物理组更前置；Beta/偏度使用底部10%截断口径")
    ax = fig.add_axes([0.25, 0.08, 0.69, 0.78], facecolor=BG)
    vals = d["delta_rollness_history_minus_physics"]
    colors = [CATEGORY_COLORS["历史类"] if v > 0 else CATEGORY_COLORS["物理类"] for v in vals]
    ax.barh(d["province"], vals, color=colors, alpha=0.9)
    xmin, xmax, _ = compact_xlim(vals)
    ax.set_xlim(xmin, xmax)
    pad = (xmax - xmin) * 0.018
    for yi, v in enumerate(vals):
        ha = "left" if v >= 0 else "right"
        ax.text(v + (pad if v >= 0 else -pad), yi, format_value(v, "index"), va="center", ha=ha, fontsize=13, color=INK)
    ax.axvline(0, color=MUTED, lw=1.4)
    ax.set_xlabel("历史 - 物理 综合卷度差值", fontsize=18, color=INK)
    ax.tick_params(axis="both", labelsize=15, colors=MUTED)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=GRID, lw=1.1)
    for spine in ax.spines.values():
        spine.set_visible(False)
    savefig(fig, "12_mobile_history_vs_physics_rollness.png")


def plot_beta_overlay(metrics, category, out_name):
    d_all = metrics[metrics["category"].eq(category)].dropna(subset=["alpha_trim10", "beta_trim10"]).copy()
    d = d_all[~d_all["low_tail_truncated"].fillna(False)].copy()
    x = np.linspace(0.002, 0.998, 600)
    fig = setup_fig_size(15.5, 9.2)
    skipped = len(d_all) - len(d)
    note = "统一剔除尾部数据10%后拟合；最偏右前五按 Beta 重心标记"
    if skipped:
        note += f"（已排除 {skipped} 个尾部数据截断样本）"
    add_title(fig, f"{category_label(category)} Beta 曲线", note)
    ax = fig.add_axes([0.085, 0.15, 0.82, 0.66], facecolor=BG)
    color = CATEGORY_COLORS.get(category, GREEN)
    if d.empty:
        ax.text(0.5, 0.52, "该类别暂无尾部无截断样本", ha="center", va="center", fontsize=28, color=MUTED, transform=ax.transAxes)
        ax.text(0.5, 0.43, "按当前口径：最低分必须覆盖到 0 分", ha="center", va="center", fontsize=18, color=MUTED, transform=ax.transAxes)
        ax.set_axis_off()
        savefig(fig, out_name)
        return
    highlight = d.sort_values("beta_mean_trim10", ascending=False).head(5).copy()
    highlight_set = set(zip(highlight["province"], highlight["category"]))
    highlight_colors = ["#182a31", "#6f3b84", "#c45a37", "#2f7d5c", "#7c6d2f"]
    for _, r in d.iterrows():
        y = beta_dist.pdf(x, r["alpha_trim10"], r["beta_trim10"])
        key = (r["province"], r["category"])
        if key not in highlight_set:
            ax.plot(x, y, color=color, alpha=0.18, lw=1.25)
    for i, (_, r) in enumerate(highlight.iterrows()):
        y = beta_dist.pdf(x, r["alpha_trim10"], r["beta_trim10"])
        hcolor = highlight_colors[i % len(highlight_colors)]
        label = f"{r['province']} {r['beta_mean_trim10']:.2f}"
        ax.plot(x, y, color=hcolor, alpha=0.96, lw=3.0, label=label)
        label_x = min(0.58 + i * 0.075, 0.90)
        label_y = float(np.interp(label_x, x, y))
        ax.text(
            label_x,
            label_y,
            r["province"],
            fontsize=13,
            color=hcolor,
            va="center",
            ha="left",
            weight="bold",
            bbox={"facecolor": BG, "edgecolor": "none", "alpha": 0.84, "pad": 1.8},
        )
    ax.set_xlabel("截断后归一化分数 x", fontsize=17, color=INK)
    ax.set_ylabel("Beta 拟合密度", fontsize=17, color=INK)
    ax.tick_params(axis="both", labelsize=14, colors=MUTED)
    ax.grid(color=GRID, lw=1.1)
    ax.legend(
        title="最偏右前五",
        loc="upper right",
        frameon=False,
        fontsize=12,
        title_fontsize=13,
        labelcolor=INK,
    )
    for spine in ax.spines.values():
        spine.set_visible(False)
    savefig(fig, out_name)


def plot_quadrant(quad):
    fig = setup_fig(14)
    add_title(fig, "卷度 x 本科线通过率四象限", "中心线固定为卷度指数 0 和本科线通过率 50%")
    ax = fig.add_axes([0.14, 0.13, 0.78, 0.70], facecolor=BG)
    if quad.empty:
        ax.text(0.5, 0.5, "尚未提供本科线数据", ha="center", va="center", fontsize=28, color=MUTED)
        ax.set_axis_off()
    else:
        colors = CATEGORY_COLORS
        for cat, g in quad.groupby("category"):
            ax.scatter(g["rollness_index_trim10"], g["above_undergrad_rate"] * 100, s=90, label=cat, color=colors.get(cat, GREEN), alpha=0.85)
            for _, r in g.iterrows():
                ax.text(r["rollness_index_trim10"], r["above_undergrad_rate"] * 100, r["province"], fontsize=10, color=INK)
        x_abs = max(abs(float(quad["rollness_index_trim10"].min())), abs(float(quad["rollness_index_trim10"].max())), 1.0) * 1.12
        ax.set_xlim(-x_abs, x_abs)
        ax.set_ylim(0, 100)
        ax.axvline(0, color=MUTED, lw=1.3)
        ax.axhline(50, color=MUTED, lw=1.3)
        ax.set_xlabel("分布卷度指数", fontsize=16, color=INK)
        ax.set_ylabel("本科线以上人数占比（%）", fontsize=16, color=INK)
        ax.legend(frameon=False)
        ax.grid(color=GRID, lw=1.0)
    savefig(fig, "18_mobile_rollness_vs_undergrad_rate_quadrant.png")


def plot_final_summary(pair, undergrad):
    fig = setup_fig(13)
    add_title(fig, "历史/物理组关键结论", "本科线通过率已接入；尾部数据截断样本不进入主结论")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    hist_more = int((pair["more_forward_group"] == "历史组更前置").sum()) if len(pair) else 0
    phys_more = int((pair["more_forward_group"] == "物理组更前置").sum()) if len(pair) else 0
    close = int((pair["more_forward_group"] == "两组接近").sum()) if len(pair) else 0
    cards = [
        ("历史组更前置", f"{hist_more} 个省", CATEGORY_COLORS["历史类"]),
        ("物理组更前置", f"{phys_more} 个省", CATEGORY_COLORS["物理类"]),
        ("两组接近", f"{close} 个省", GOLD),
        ("本科线模块", f"已计算 {len(undergrad)} 个省/组；并生成通过率排名和四象限", GREEN),
    ]
    y = 0.78
    for title, body, color in cards:
        ax.add_patch(plt.Rectangle((0.06, y - 0.12), 0.88, 0.105, facecolor="#fffdf8", edgecolor=GRID, lw=1.5))
        ax.add_line(plt.Line2D([0.09, 0.09], [y - 0.105, y - 0.035], color=color, lw=10, solid_capstyle="round"))
        ax.text(0.13, y - 0.045, title, fontsize=23, weight="bold", color=INK, va="center")
        ax.text(0.13, y - 0.087, body, fontsize=18, color=MUTED, va="center")
        y -= 0.16
    savefig(fig, "19_mobile_final_stage_summary.png")


def write_docs(pair, group_rollness, points, undergraduate, quad, excluded, unmatched_undergrad, coverage):
    hist_more = int((pair["more_forward_group"] == "历史组更前置").sum()) if len(pair) else 0
    phys_more = int((pair["more_forward_group"] == "物理组更前置").sum()) if len(pair) else 0
    close = int((pair["more_forward_group"] == "两组接近").sum()) if len(pair) else 0
    top_hist = group_rollness[group_rollness["category"].eq("历史类")].sort_values("rollness_index_trim10", ascending=False).head(5)
    top_phys = group_rollness[group_rollness["category"].eq("物理类")].sort_values("rollness_index_trim10", ascending=False).head(5)
    left = group_rollness.sort_values("beta_mean_trim10", ascending=True).head(8)
    excluded_view = excluded[["province", "category", "n_total", "min_score", "max_score_used", "tail_status", "exclusion_reason"]].copy()
    undergrad_main = undergraduate[undergraduate["include_in_main"].fillna(True)].copy() if len(undergraduate) else undergraduate
    undergrad_top = undergrad_main.sort_values(["category", "above_undergrad_rate"], ascending=[True, False]).groupby("category").head(5) if len(undergrad_main) else pd.DataFrame()
    unmatched_view = unmatched_undergrad[["province", "category", "undergrad_line_score", "unmatched_reason"]] if len(unmatched_undergrad) else pd.DataFrame()

    report = [
        "# 2025 高考卷度 + 本科线通过率综合分析",
        "",
        "## 当前口径",
        "- 数据源：`/Users/sousekilyu/Documents/cli-chat/gaokao_2025_data/gaokao_2025_all.csv`。",
        "- 新疆一分一段表从本地图片解析补入；文科统一映射为历史类，理科统一映射为物理类。",
        "- 云南、湖北、贵州从高考100图片表 OCR 补入历史/物理分组；江西从大学生必备网 HTML 表格补入历史/物理分组。",
        "- 云南给定页面的 2025 图片表存在尾部数据截断，按江苏同口径标记并剔除出主分析排名。",
        "- 西藏当前只有本科线数据，未发现可用一分一段表，因此不进入分布分析和四象限。",
        "- 历史/物理比较采用同省成对比较，不混入同一个绝对排名池。",
        "- 甩分分析只看前 25%、前 50%、前 75%，不展示整体 100%。",
        "- Beta、偏度、综合卷度统一剔除表内尾部 10% 后计算，用于中高段形状比较。",
        "- 尾部状态统一按最低分判断：最低分为 0 记为尾部无截断；最低分不是 0 记为尾部有截断。",
        "- 尾部有截断的省/组不进入主分析，保留在全量备份表和尾部状态表中。",
        "- 本科线数据已接入：`/Users/sousekilyu/Documents/cli-chat/gaokao_2025_data/undergraduate_cutoff_2025.csv`。",
        "",
        "## 当前尾部有截断样本",
        markdown_table(excluded_view, floatfmt=".1f") if len(excluded_view) else "无。",
        "",
        "## 图表覆盖情况",
        markdown_table(coverage[["module", "category", "province_count", "row_count", "provinces"]], floatfmt=".0f") if len(coverage) else "无。",
        "",
        "## 历史 vs 物理",
        f"- 历史组更前置：{hist_more} 个省。",
        f"- 物理组更前置：{phys_more} 个省。",
        f"- 两组接近：{close} 个省。",
        "",
        "## 历史类卷度前五",
        markdown_table(top_hist[["province", "rollness_index_trim10", "beta_mean_trim10", "skewness_trim10"]]),
        "",
        "## 物理类卷度前五",
        markdown_table(top_phys[["province", "rollness_index_trim10", "beta_mean_trim10", "skewness_trim10"]]),
        "",
        "## Beta 偏左观察（剔除底部 10%）",
        markdown_table(left[["province", "category", "beta_mean_trim10", "alpha_trim10", "beta_trim10"]]),
        "",
        "说明：Beta 曲线、Beta 偏左排名、综合卷度排名均已排除尾部有截断样本；完整主分析只保留最低分覆盖到 0 分的省/组。",
        "",
        "## 本科线模块",
        "- 本科线以上人数比例按同省同类别一分一段表累计人数计算。",
        "- 类别命名统一：文科按历史组展示，理科按物理组展示；新疆属于该口径。",
        "- 尾部数据截断样本不进入本科线通过率主排名和四象限。",
        "- 如果本科线表类别与一分一段表类别不一致，则记录到 `undergraduate_line_unmatched.csv`，不强行合并。",
        "",
        "### 本科线通过率各类别前五",
        markdown_table(undergrad_top[["province", "category", "undergrad_line_score", "above_undergrad_rate"]]) if len(undergrad_top) else "无可计算数据。",
        "",
        "### 未匹配本科线记录",
        markdown_table(unmatched_view, floatfmt=".1f") if len(unmatched_view) else "无。",
    ]
    (OUT / "report.md").write_text("\n".join(report), encoding="utf-8")

    framework = [
        "# 2025 高考卷度综合分析框架",
        "",
        "## 主口径",
        "- 新版分析覆盖旧版图片，手机图从 `12_` 到 `19_` 编号。",
        "- 新疆图片一分一段表已解析补入；文科统一为历史组，理科统一为物理组。",
        "- 云南、江西、湖北、贵州已用 2025 历史/物理分组数据替换原普通类占位数据。",
        "- 云南给定页面的 2025 图片表存在尾部数据截断，按江苏同口径剔除主分析；保留在剔除清单和全量备份表中。",
        "- 西藏目前只有本科线、没有一分一段表，不进入分布分析。",
        "- 历史类和物理类做同省成对比较，普通类单独保留。",
        "- 甩分只看前 25%、前 50%、前 75%。",
        "- 尾部状态统一按最低分判断：最低分为 0 记为尾部无截断；最低分不是 0 记为尾部有截断。",
        "- Beta/偏度/综合卷度统一剔除表内尾部 10%；尾部有截断样本先全部剔除，不参与主分析。",
        "- 尾部有截断样本不进入主分析；它们只保留在 `excluded_truncated_samples.csv`、`tail_coverage_status.csv` 和全量带标记备份表里。",
        "- 本科线以上人数比例作为机会宽窄指标，比例越高表示本科机会相对更宽。",
        "- 颜色约定：历史组统一粉色，物理组统一蓝色，普通/综合统一金色。",
        "",
        "## 已生成数据表",
        "- `excluded_truncated_samples.csv`：被剔除的尾部有截断样本清单。",
        "- `tail_coverage_status.csv`：所有省/组的尾部是否覆盖到 0 分状态表。",
        "- `coverage_summary.csv`：各模块实际进入图表/排名的省份覆盖情况。",
        "- `xinjiang_score_points_from_images.csv`：从新疆图片解析得到的一分一段表。",
        "- `replacement_score_points.csv`：江西、湖北、贵州补入的历史/物理分组一分一段表。",
        "- `point_gain_by_group.csv`：主分析样本的前 25%、50%、75% 甩分人数和千分比。",
        "- `point_gain_by_group_all_with_flags.csv`：含截断样本的全量甩分备份表。",
        "- `beta_trim10_metrics.csv`：主分析样本剔除底部 10% 后的 Beta、偏度和卷度基础指标。",
        "- `beta_trim10_metrics_all_with_flags.csv`：含截断样本的全量 Beta 备份表。",
        "- `history_physics_pair_comparison.csv`：同省历史/物理组差值。",
        "- `group_rollness_ranking.csv`：各类别卷度排名。",
        "- `undergraduate_line_metrics.csv`、`undergraduate_line_ranking.csv`：本科线通过率结果。",
        "- `undergraduate_line_unmatched.csv`：本科线表里无法匹配一分一段表的记录。",
        "- `rollness_with_undergrad_line.csv`、`quadrant_classification.csv`：本科线和卷度合并后的四象限结果；固定以卷度指数 0 和本科线通过率 50% 切分。",
        "",
        "## 已生成手机图",
        "- `12_mobile_history_vs_physics_rollness.png`：历史组 vs 物理组卷度差值。",
        "- `13_mobile_top25_point_gain_by_category.png`：前 25% 甩分千分比，历史/物理/普通分面合并展示。",
        "- `14_mobile_top50_point_gain_by_category.png`：前 50% 甩分千分比，历史/物理/普通分面合并展示。",
        "- `15_mobile_top75_point_gain_by_category.png`：前 75% 甩分千分比，历史/物理/普通分面合并展示。",
        "- `16a/16b/16c_mobile_beta_trim10_*.png`：历史/物理/普通 Beta 曲线分开展示。",
        "- `16d_mobile_beta_leftness_by_category.png`：Beta 偏左排名，历史/物理/普通分面合并展示。",
        "- `17_mobile_undergrad_rate_ranking.png`：本科线通过率排名图。",
        "- `18_mobile_rollness_vs_undergrad_rate_quadrant.png`：卷度 x 本科线通过率四象限图，中心线固定为 0 / 50%。",
        "- `19_mobile_final_stage_summary.png`：关键结论卡片。",
        "- `20_mobile_rollness_ranking_by_category.png`：历史/物理/普通卷度排名分面合并展示。",
        "",
        "## 本科线输入规则",
        "- 如果提供 `above_undergrad_count`，直接计算 `above_undergrad_rate = above_undergrad_count / total_count`。",
        "- 如果只提供本科线分数，则从一分一段表取该分及以上累计人数。",
        "- 如果本科线低于当前表最低分且没有线上人数，标记为 `line_below_table_min=true`，不强算。",
    ]
    (OUT / "analysis_framework.md").write_text("\n".join(framework), encoding="utf-8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    deprecated_figs = [
        "13a_mobile_top25_point_gain_history.png",
        "13b_mobile_top25_point_gain_physics.png",
        "13c_mobile_top25_point_gain_general.png",
        "14a_mobile_top50_point_gain_history.png",
        "14b_mobile_top50_point_gain_physics.png",
        "14c_mobile_top50_point_gain_general.png",
        "15a_mobile_top75_point_gain_history.png",
        "15b_mobile_top75_point_gain_physics.png",
        "15c_mobile_top75_point_gain_general.png",
        "16d_mobile_beta_leftness_history.png",
        "16e_mobile_beta_leftness_physics.png",
        "16f_mobile_beta_leftness_general.png",
        "20_mobile_rollness_ranking_history.png",
        "21_mobile_rollness_ranking_physics.png",
        "22_mobile_rollness_ranking_general.png",
    ]
    for name in deprecated_figs:
        p = FIG / name
        if p.exists():
            p.unlink()
    df = load_clean()
    quality = data_quality(df)
    excluded = quality[~quality["include_in_main"]].copy()
    points_all = point_gain(df, quality)
    beta_metrics_all = beta_trim10_metrics(df, quality)
    points = points_all[points_all["include_in_main"].fillna(True)].copy()
    beta_metrics = beta_metrics_all[beta_metrics_all["include_in_main"].fillna(True)].copy()
    group_rollness = add_rollness(beta_metrics)
    pair = paired_comparison(group_rollness, points)
    undergraduate, undergrad_rank, merged, quad, unmatched_undergrad = undergraduate_metrics(df, group_rollness, quality)
    coverage = coverage_summary(points, group_rollness, undergrad_rank, excluded, unmatched_undergrad)

    df.to_csv(OUT / "cleaned_score_points.csv", index=False)
    if XINJIANG_PARSED.exists():
        pd.read_csv(XINJIANG_PARSED).to_csv(OUT / "xinjiang_score_points_from_images.csv", index=False)
    if REPLACEMENT_PARSED.exists():
        pd.read_csv(REPLACEMENT_PARSED).to_csv(OUT / "replacement_score_points.csv", index=False)
    quality.to_csv(OUT / "data_quality.csv", index=False)
    quality[
        [
            "province",
            "category",
            "n_total",
            "min_score",
            "max_score_used",
            "tail_status",
            "low_tail_truncated",
            "include_in_main",
            "exclusion_reason",
        ]
    ].sort_values(["tail_status", "category", "province"]).to_csv(OUT / "tail_coverage_status.csv", index=False)
    excluded.to_csv(OUT / "excluded_truncated_samples.csv", index=False)
    points_all.to_csv(OUT / "point_gain_by_group_all_with_flags.csv", index=False)
    beta_metrics_all.to_csv(OUT / "beta_trim10_metrics_all_with_flags.csv", index=False)
    points.to_csv(OUT / "point_gain_by_group.csv", index=False)
    beta_metrics.to_csv(OUT / "beta_trim10_metrics.csv", index=False)
    pair.to_csv(OUT / "history_physics_pair_comparison.csv", index=False)
    group_rollness.to_csv(OUT / "group_rollness_ranking.csv", index=False)
    undergraduate.to_csv(OUT / "undergraduate_line_metrics.csv", index=False)
    undergrad_rank.to_csv(OUT / "undergraduate_line_ranking.csv", index=False)
    unmatched_undergrad.to_csv(OUT / "undergraduate_line_unmatched.csv", index=False)
    coverage.to_csv(OUT / "coverage_summary.csv", index=False)
    merged.to_csv(OUT / "rollness_with_undergrad_line.csv", index=False)
    quad.to_csv(OUT / "quadrant_classification.csv", index=False)

    plot_pair(pair)
    for seg, idx in [("top25", 13), ("top50", 14), ("top75", 15)]:
        pct = {"top25": "25", "top50": "50", "top75": "75"}[seg]
        compact_barh_panels(
            points,
            f"{seg}_avg_per_mille_passed_per_point",
            f"前 {pct}%：多 1 分甩掉多少考生",
            "主分析样本全量展示；数值为平均每分甩人占比，单位‰",
            f"{idx}_mobile_{seg}_point_gain_by_category.png",
            value_kind="permille",
            ascending=True,
        )
    beta_specs = [
        ("历史类", "history", "a", "d", CATEGORY_COLORS["历史类"]),
        ("物理类", "physics", "b", "e", CATEGORY_COLORS["物理类"]),
        ("普通类", "general", "c", "f", CATEGORY_COLORS["普通类"]),
    ]
    for category, slug, curve_suffix, left_suffix, color in beta_specs:
        plot_beta_overlay(group_rollness, category, f"16{curve_suffix}_mobile_beta_trim10_{slug}.png")
    compact_barh_panels(
        group_rollness,
        "beta_mean_trim10",
        "Beta 偏左观察",
        "主分析样本全量展示；统一剔除尾部数据10%后拟合",
        "16d_mobile_beta_leftness_by_category.png",
        value_kind="index",
        ascending=False,
    )
    if not undergrad_rank.empty:
        compact_barh_panels(
            undergrad_rank,
            "above_undergrad_rate",
            "本科线通过率排名",
            "可匹配本科线的主分析样本全量展示；比例越高，代表本科机会相对更宽",
            "17_mobile_undergrad_rate_ranking.png",
            value_kind="percent",
            ascending=True,
        )
    else:
        fig = setup_fig(10)
        add_title(fig, "本科线通过率排名", "尚未提供 undergraduate_lines_2025.csv；已生成模板")
        ax = fig.add_axes([0, 0, 1, 1])
        ax.axis("off")
        ax.text(0.5, 0.45, "等待本科线数据", ha="center", va="center", fontsize=30, color=MUTED)
        savefig(fig, "17_mobile_undergrad_rate_ranking.png")
    plot_quadrant(quad)
    plot_final_summary(pair, undergraduate)
    compact_barh_panels(
        group_rollness,
        "rollness_index_trim10",
        "综合卷度排名",
        "主分析样本全量展示；横轴使用局部范围以突出差异",
        "20_mobile_rollness_ranking_by_category.png",
        value_kind="index",
        ascending=True,
    )
    write_docs(pair, group_rollness, points, undergraduate, quad, excluded, unmatched_undergrad, coverage)
    print(f"written {OUT}")
    print(pair[["province", "delta_rollness_history_minus_physics", "more_forward_group"]].head(10).to_string(index=False))


if __name__ == "__main__":
    main()
