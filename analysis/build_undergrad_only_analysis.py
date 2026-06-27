import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import beta as beta_dist

import build_integrated_analysis as base


OUT = Path("/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/outputs/gaokao_rollness_undergrad_only")
FIG = OUT / "figures_mobile"

base.OUT = OUT
base.FIG = FIG


def recompute_score_rows(g):
    d = (
        g.groupby("score_used", as_index=False)
        .agg(
            score=("score", "first"),
            score_high=("score_high", "max"),
            score_type=("score_type", "first"),
            top_censored=("top_censored", "max"),
            score_step_width=("score_step_width", "first"),
            score_scale_to_750=("score_scale_to_750", "first"),
            original_score_used=("original_score_used", "first"),
            rank=("rank", "max"),
        )
        .sort_values("score_used", ascending=False)
        .copy()
    )
    d["same_score_recalc"] = d["rank"].diff().fillna(d["rank"])
    return d


def apply_score_scale_to_750(raw, lines):
    raw = raw.copy()
    lines = lines.copy()
    raw["score_used"] = raw["score_used"].astype(float)
    lines["undergrad_line_score"] = lines["undergrad_line_score"].astype(float)
    raw["original_score_used"] = raw["score_used"]
    raw["score_scale_to_750"] = 1.0
    raw["score_step_width"] = 1.0
    lines["original_undergrad_line_score"] = lines["undergrad_line_score"]
    lines["score_scale_to_750"] = 1.0
    hainan_raw = raw["province"].eq("海南")
    hainan_line = lines["province"].eq("海南")
    scale = 750.0 / 900.0
    raw.loc[hainan_raw, "score_scale_to_750"] = scale
    raw.loc[hainan_raw, "score_step_width"] = scale
    raw.loc[hainan_raw, "score_used"] = raw.loc[hainan_raw, "score_used"] * scale
    lines.loc[hainan_line, "score_scale_to_750"] = scale
    lines.loc[hainan_line, "undergrad_line_score"] = lines.loc[hainan_line, "undergrad_line_score"] * scale
    return raw, lines


def build_undergrad_samples(df):
    lines = base.load_undergrad_lines()
    if lines is None:
        raise FileNotFoundError("缺少本科线表")
    df, lines = apply_score_scale_to_750(df, lines)
    records = []
    points = []
    unusable = []
    quality = []
    raw_lines = lines.copy()
    for _, line in lines.iterrows():
        province = line["province"]
        category = line["category"]
        undergrad_line = float(line["undergrad_line_score"])
        g0 = df[(df["province"].eq(province)) & (df["category"].eq(category))].copy()
        if g0.empty:
            unusable.append({**line.to_dict(), "unusable_reason": "一分一段表缺少同省同类别"})
            continue
        g = recompute_score_rows(g0)
        min_score = float(g["score_used"].min())
        max_score = float(g["score_used"].max())
        if undergrad_line < min_score:
            unusable.append(
                {
                    **line.to_dict(),
                    "table_min_score": min_score,
                    "table_max_score": max_score,
                    "unusable_reason": "本科线低于当前一分一段表最低分，无法得到本科线以上完整样本",
                }
            )
            continue
        if undergrad_line > max_score:
            unusable.append(
                {
                    **line.to_dict(),
                    "table_min_score": min_score,
                    "table_max_score": max_score,
                    "unusable_reason": "本科线高于当前一分一段表最高分",
                }
            )
            continue
        eligible = g[g["score_used"] >= undergrad_line].sort_values("score_used", ascending=False).copy()
        eligible["same_score_undergrad"] = eligible["same_score_recalc"]
        above_count = float(eligible["rank"].max())
        eligible["rank_undergrad"] = eligible["same_score_undergrad"].cumsum()
        if pd.notna(line.get("above_undergrad_count", np.nan)):
            supplied = float(line["above_undergrad_count"])
            count_delta = above_count - supplied
        else:
            supplied = np.nan
            count_delta = np.nan
        rank_undergrad_matches_source = bool(np.isclose(float(eligible["rank_undergrad"].iloc[-1]), above_count, atol=1e-6))
        nonnegative_diff = bool((eligible["same_score_undergrad"] >= 0).all())
        source_rank_monotone = bool(np.all(np.diff(eligible["rank"].to_numpy(dtype=float)) >= -1e-9))
        diff_match = (
            float(np.isclose(np.diff(eligible["rank"].to_numpy(dtype=float)), eligible["same_score_undergrad"].iloc[1:], atol=1e-6).mean())
            if len(eligible) > 1
            else 1.0
        )
        include = bool(
            len(eligible) >= 20
            and diff_match >= 0.98
            and above_count > 0
            and nonnegative_diff
            and source_rank_monotone
            and rank_undergrad_matches_source
        )
        reason = "" if include else "本科线以上有效分数点不足、累计非单调或累计差分校验未通过"
        quality.append(
            {
                "province": province,
                "category": category,
                "undergrad_line_score": undergrad_line,
                "table_min_score": min_score,
                "table_max_score": max_score,
                "undergrad_score_points": int(len(eligible)),
                "above_undergrad_count": int(above_count),
                "source_above_undergrad_count": supplied,
                "above_count_delta_vs_source": count_delta,
                "rank_diff_match_rate_undergrad": diff_match,
                "source_rank_monotone_undergrad": source_rank_monotone,
                "nonnegative_diff_undergrad": nonnegative_diff,
                "rank_undergrad_matches_source": rank_undergrad_matches_source,
                "top_censored_rate_undergrad": float(eligible.loc[eligible["top_censored"], "same_score_undergrad"].sum() / above_count),
                "include_in_main": include,
                "exclusion_reason": reason,
                "line_source": line.get("source", ""),
                "line_source_quality": line.get("source_quality", ""),
            }
        )
        for _, r in eligible.iterrows():
            records.append(
                {
                    "province": province,
                    "category": category,
                    "score": r["score"],
                    "score_used": float(r["score_used"]),
                    "undergrad_line_score": undergrad_line,
                    "original_undergrad_line_score": line.get("original_undergrad_line_score", undergrad_line),
                    "score_scale_to_750": line.get("score_scale_to_750", 1.0),
                    "same_score_undergrad": float(r["same_score_undergrad"]),
                    "score_step_width": float(r.get("score_step_width", 1.0)),
                    "people_passed_per_750_point": float(r["same_score_undergrad"] / r.get("score_step_width", 1.0)),
                    "rank_undergrad": float(r["rank_undergrad"]),
                    "above_undergrad_count": int(above_count),
                    "score_type": r["score_type"],
                    "top_censored": bool(r["top_censored"]),
                }
            )
    return raw_lines, pd.DataFrame(records), pd.DataFrame(quality), pd.DataFrame(unusable)


def point_gain_undergrad(points, quality):
    rows = []
    for (province, category), g0 in points.groupby(["province", "category"]):
        q = quality[(quality["province"].eq(province)) & (quality["category"].eq(category))].iloc[0]
        g = g0.sort_values("rank_undergrad").copy()
        total = float(q["above_undergrad_count"])
        row = {
            "province": province,
            "category": category,
            "undergrad_line_score": q["undergrad_line_score"],
            "above_undergrad_count": int(total),
        }
        usable = g[(~g["top_censored"]) & (g["same_score_undergrad"] > 0)].copy()
        for label, limit in [("top25", 0.25), ("top50", 0.50), ("top75", 0.75), ("top100", 1.00)]:
            d = usable[usable["rank_undergrad"] <= total * limit].copy()
            per_point = d["people_passed_per_750_point"] if "people_passed_per_750_point" in d.columns else d["same_score_undergrad"]
            row[f"{label}_avg_people_passed_per_point"] = float(per_point.mean()) if len(d) else np.nan
            row[f"{label}_avg_per_mille_passed_per_point"] = (
                float((per_point / total).mean() * 1000) if len(d) and total else np.nan
            )
            row[f"{label}_score_points_used"] = int(len(d))
        rows.append(row)
    out = pd.DataFrame(rows)
    return out.merge(quality[["province", "category", "include_in_main", "exclusion_reason"]], on=["province", "category"], how="left")


def beta_undergrad_metrics(points, quality):
    rows = []
    for (province, category), g0 in points.groupby(["province", "category"]):
        q = quality[(quality["province"].eq(province)) & (quality["category"].eq(category))].iloc[0]
        d = g0[g0["same_score_undergrad"] > 0].copy()
        if len(d) < 20:
            continue
        line = float(q["undergrad_line_score"])
        smax = float(g0["score_used"].max())
        span = smax - line
        if span <= 0:
            continue
        d["x"] = (d["score_used"] - line) / span
        d["x_fit"] = np.clip(d["x"], 1e-6, 1 - 1e-6)
        x = d["x"].to_numpy(dtype=float)
        x_fit = d["x_fit"].to_numpy(dtype=float)
        w = d["same_score_undergrad"].to_numpy(dtype=float)
        total = float(w.sum())
        alpha, beta = base.beta_fit_moments(x_fit, w)
        mean_x, _, skewness = base.weighted_moments(x, w)
        q10, q25, q50, q75, q90 = base.weighted_quantile(x, w, [0.10, 0.25, 0.50, 0.75, 0.90])
        mass_bottom20 = float(w[x <= 0.20].sum() / total) if total else np.nan
        mass_bottom10 = float(w[x <= 0.10].sum() / total) if total else np.nan
        mass_top20 = float(w[x >= 0.80].sum() / total) if total else np.nan
        mass_top10 = float(w[x >= 0.90].sum() / total) if total else np.nan
        rows.append(
            {
                "province": province,
                "category": category,
                "undergrad_line_score": line,
                "above_undergrad_count": int(q["above_undergrad_count"]),
                "max_score_used": smax,
                "score_points_used": int(len(d)),
                "x_support_min": 0.0,
                "x_support_max": 1.0,
                "x_observed_min": float(np.nanmin(x)),
                "x_observed_max": float(np.nanmax(x)),
                "top_censored_included": bool(d["top_censored"].any()),
                "top_censored_share": float(d.loc[d["top_censored"], "same_score_undergrad"].sum() / total) if total else np.nan,
                "x_q10": q10,
                "x_q25": q25,
                "x_q50": q50,
                "x_q75": q75,
                "x_q90": q90,
                "iqr": q75 - q25,
                "mean_x": mean_x,
                "skewness": skewness,
                "alpha": alpha,
                "beta": beta,
                "beta_mean": alpha / (alpha + beta) if alpha > 0 and beta > 0 else np.nan,
                "alpha_beta_ratio": alpha / beta if beta > 0 else np.nan,
                "log_alpha_minus_log_beta": math.log(alpha) - math.log(beta) if alpha > 0 and beta > 0 else np.nan,
                "mass_bottom20": mass_bottom20,
                "mass_bottom10": mass_bottom10,
                "mass_top20": mass_top20,
                "mass_top10": mass_top10,
                "top20_bottom20_ratio": mass_top20 / mass_bottom20 if mass_bottom20 and mass_bottom20 > 0 else np.nan,
                "top10_bottom10_ratio": mass_top10 / mass_bottom10 if mass_bottom10 and mass_bottom10 > 0 else np.nan,
            }
        )
    out = pd.DataFrame(rows)
    return out.merge(quality[["province", "category", "include_in_main", "exclusion_reason"]], on=["province", "category"], how="left")


def add_rollness(beta_metrics, point_metrics):
    d = beta_metrics.merge(
        point_metrics[
            [
                "province",
                "category",
                "top25_avg_per_mille_passed_per_point",
                "top100_avg_per_mille_passed_per_point",
            ]
        ],
        on=["province", "category"],
        how="left",
    )
    components = {
        "z_top25_point_gain": d["top25_avg_per_mille_passed_per_point"],
        "z_beta_mean": d["beta_mean"],
        "z_neg_skewness": -d["skewness"],
        "z_mass_top20": d["mass_top20"],
        "z_x_q50": d["x_q50"],
    }
    for col, values in components.items():
        d[col] = base.zscore(values)
    d["rollness_index"] = d[list(components.keys())].sum(axis=1)
    d["rank_in_category"] = d.groupby("category")["rollness_index"].rank(method="first", ascending=False).astype(int)
    return d.sort_values(["category", "rank_in_category"])


def paired_comparison(group_metrics):
    hp = group_metrics[group_metrics["category"].isin(["历史类", "物理类"])].copy()
    cols = [
        "province",
        "category",
        "rollness_index",
        "beta_mean",
        "skewness",
        "top25_avg_per_mille_passed_per_point",
        "top100_avg_per_mille_passed_per_point",
    ]
    wide = hp[cols].pivot(index="province", columns="category")
    wide.columns = [f"{m}_{c}" for m, c in wide.columns]
    out = wide.reset_index()
    out = out.dropna(subset=["rollness_index_历史类", "rollness_index_物理类"]).copy()
    out["delta_rollness_history_minus_physics"] = out["rollness_index_历史类"] - out["rollness_index_物理类"]
    out["delta_beta_mean_history_minus_physics"] = out["beta_mean_历史类"] - out["beta_mean_物理类"]
    out["delta_top100_permille_history_minus_physics"] = (
        out["top100_avg_per_mille_passed_per_point_历史类"] - out["top100_avg_per_mille_passed_per_point_物理类"]
    )
    out["more_forward_group"] = np.select(
        [out["delta_rollness_history_minus_physics"] > 0.5, out["delta_rollness_history_minus_physics"] < -0.5],
        ["历史组更前置", "物理组更前置"],
        default="两组接近",
    )
    return out.sort_values("delta_rollness_history_minus_physics", ascending=False)


def quadrant(group_metrics):
    d = group_metrics.dropna(subset=["beta_mean", "top100_avg_per_mille_passed_per_point"]).copy()
    if d.empty:
        return pd.DataFrame()
    x_mid = float(d["beta_mean"].median())
    y_mid = float(d["top100_avg_per_mille_passed_per_point"].median())
    d["quadrant_x_mid"] = x_mid
    d["quadrant_y_mid"] = y_mid
    d["quadrant_type"] = np.select(
        [
            (d["beta_mean"] >= x_mid) & (d["top100_avg_per_mille_passed_per_point"] >= y_mid),
            (d["beta_mean"] >= x_mid) & (d["top100_avg_per_mille_passed_per_point"] < y_mid),
            (d["beta_mean"] < x_mid) & (d["top100_avg_per_mille_passed_per_point"] >= y_mid),
            (d["beta_mean"] < x_mid) & (d["top100_avg_per_mille_passed_per_point"] < y_mid),
        ],
        ["高压前置型", "前置分散型", "密集竞争型", "稳态竞争型"],
        default="未分类",
    )
    return d


def add_stage(group_metrics):
    out = group_metrics.copy()
    out["stage"] = ""
    for category, g in out.groupby("category"):
        q1 = g["rollness_index"].quantile(2 / 3)
        q2 = g["rollness_index"].quantile(1 / 3)
        idx = g.index
        out.loc[idx, "stage"] = np.select(
            [g["rollness_index"] >= q1, g["rollness_index"] >= q2],
            ["高压前置型", "密集竞争型"],
            default="稳态竞争型",
        )
    return out


def dimension_metrics(group_metrics):
    cols = [
        "province",
        "category",
        "above_undergrad_count",
        "rollness_index",
        "stage",
        "beta_mean",
        "alpha_beta_ratio",
        "skewness",
        "x_q50",
        "iqr",
        "mass_bottom20",
        "mass_bottom10",
        "mass_top20",
        "mass_top10",
        "top20_bottom20_ratio",
        "top10_bottom10_ratio",
        "top25_avg_per_mille_passed_per_point",
        "top50_avg_per_mille_passed_per_point",
        "top75_avg_per_mille_passed_per_point",
        "top100_avg_per_mille_passed_per_point",
    ]
    out = group_metrics[[c for c in cols if c in group_metrics.columns]].copy()
    out["dimension_1_beta_right_shift"] = out["beta_mean"]
    out["dimension_2_point_gain_efficiency"] = out["top100_avg_per_mille_passed_per_point"]
    out["dimension_3_top_tail_weight"] = out["mass_top20"]
    out["dimension_4_near_line_pileup_inverse"] = -out["mass_bottom20"]
    return out.sort_values(["category", "rollness_index"], ascending=[True, False])


def two_group_display(df):
    """Duplicate general rows into history/physics views for chart-only display."""
    parts = []
    for category in ["历史类", "物理类"]:
        native = df[df["category"].eq(category)].copy()
        common = df[df["category"].eq("普通类")].copy()
        if len(common):
            common["category"] = category
            common["province"] = common["province"].astype(str) + "（综合）"
        parts.append(pd.concat([native, common], ignore_index=True, sort=False))
    return pd.concat(parts, ignore_index=True, sort=False)


def plot_coverage(quality, unusable):
    usable = quality[quality["include_in_main"]].copy()
    rows = []
    for category, g in quality.groupby("category"):
        rows.append(
            {
                "category": category,
                "可用": int(g["include_in_main"].sum()),
                "不可用": int((~g["include_in_main"]).sum()),
            }
        )
    d = pd.DataFrame(rows)
    fig = base.setup_fig(9)
    base.add_title(fig, "本科线以上样本覆盖", "只有本科线落在一分一段表覆盖范围内的省/组进入主分析")
    ax = fig.add_axes([0.18, 0.18, 0.72, 0.62], facecolor=base.BG)
    x = np.arange(len(d))
    ax.bar(x, d["可用"], color=[base.CATEGORY_COLORS.get(c, base.GREEN) for c in d["category"]], label="可用")
    ax.bar(x, d["不可用"], bottom=d["可用"], color=base.GRID, label="不可用")
    for i, r in d.iterrows():
        ax.text(i, r["可用"] / 2, str(r["可用"]), ha="center", va="center", fontsize=20, color="white", weight="bold")
        if r["不可用"]:
            ax.text(i, r["可用"] + r["不可用"] / 2, str(r["不可用"]), ha="center", va="center", fontsize=17, color=base.MUTED)
    ax.set_xticks(x, [base.category_label(c) for c in d["category"]])
    ax.tick_params(axis="both", labelsize=15, colors=base.MUTED)
    ax.legend(frameon=False)
    ax.grid(axis="y", color=base.GRID)
    for spine in ax.spines.values():
        spine.set_visible(False)
    base.savefig(fig, "01_mobile_undergrad_sample_coverage.png")


def plot_pair(pair):
    d = pair.sort_values("delta_rollness_history_minus_physics", ascending=True)
    fig = base.setup_fig(max(10, len(d) * 0.45 + 3.2))
    base.add_title(fig, "本科线以上：历史组 vs 物理组", "正值表示历史组更前置，负值表示物理组更前置")
    ax = fig.add_axes([0.25, 0.08, 0.69, 0.78], facecolor=base.BG)
    vals = d["delta_rollness_history_minus_physics"]
    colors = [base.CATEGORY_COLORS["历史类"] if v > 0 else base.CATEGORY_COLORS["物理类"] for v in vals]
    ax.barh(d["province"], vals, color=colors, alpha=0.9)
    xmin, xmax, _ = base.compact_xlim(vals)
    ax.set_xlim(xmin, xmax)
    pad = (xmax - xmin) * 0.018
    for yi, v in enumerate(vals):
        ax.text(v + (pad if v >= 0 else -pad), yi, base.format_value(v, "index"), va="center", ha="left" if v >= 0 else "right", fontsize=13, color=base.INK)
    ax.axvline(0, color=base.MUTED, lw=1.4)
    ax.set_xlabel("历史 - 物理 本科线以上综合差值", fontsize=18, color=base.INK)
    ax.tick_params(axis="both", labelsize=15, colors=base.MUTED)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=base.GRID, lw=1.1)
    for spine in ax.spines.values():
        spine.set_visible(False)
    base.savefig(fig, "12_mobile_history_vs_physics_undergrad_rollness.png")


def plot_beta_overlay(metrics, category, out_name):
    d = metrics[metrics["category"].eq(category)].dropna(subset=["alpha", "beta"]).copy()
    common = metrics[metrics["category"].eq("普通类")].dropna(subset=["alpha", "beta"]).copy()
    if len(common):
        common["category"] = category
        common["province"] = common["province"].astype(str) + "（综合）"
        d = pd.concat([d, common], ignore_index=True, sort=False)
    x = np.linspace(0.002, 0.998, 600)
    fig = base.setup_fig_size(15.5, 9.2)
    base.add_title(fig, f"{base.category_label(category)}本科线以上 Beta 曲线", "普通/综合省份并入本图并标注“综合”；最偏右前十按 Beta 重心标记")
    ax = fig.add_axes([0.085, 0.15, 0.82, 0.66], facecolor=base.BG)
    color = base.CATEGORY_COLORS.get(category, base.GREEN)
    if d.empty:
        ax.text(0.5, 0.52, "该类别暂无可拟合样本", ha="center", va="center", fontsize=28, color=base.MUTED, transform=ax.transAxes)
        ax.set_axis_off()
        base.savefig(fig, out_name)
        return
    highlight = d.sort_values("beta_mean", ascending=False).head(10).copy()
    highlight_set = set(highlight["province"])
    highlight_colors = ["#182a31", "#6f3b84", "#c45a37", "#2f7d5c", "#7c6d2f", "#a64262", "#3f6fb5", "#9a6b21", "#5a7f35", "#7c4f3b"]
    for _, r in d.iterrows():
        y = beta_dist.pdf(x, r["alpha"], r["beta"])
        if r["province"] not in highlight_set:
            ax.plot(x, y, color=color, alpha=0.18, lw=1.25)
    for i, (_, r) in enumerate(highlight.iterrows()):
        y = beta_dist.pdf(x, r["alpha"], r["beta"])
        hcolor = highlight_colors[i % len(highlight_colors)]
        ax.plot(x, y, color=hcolor, alpha=0.96, lw=3.0, label=f"{r['province']} {r['beta_mean']:.2f}")
        if i < 6:
            label_x = min(0.52 + i * 0.07, 0.90)
            ax.text(
                label_x,
                float(np.interp(label_x, x, y)),
                r["province"],
                fontsize=12,
                color=hcolor,
                va="center",
                ha="left",
                weight="bold",
                bbox={"facecolor": base.BG, "edgecolor": "none", "alpha": 0.84, "pad": 1.6},
            )
    ax.set_xlabel("本科线以上归一化分数 x", fontsize=17, color=base.INK)
    ax.set_ylabel("Beta 拟合密度", fontsize=17, color=base.INK)
    ax.tick_params(axis="both", labelsize=14, colors=base.MUTED)
    ax.grid(color=base.GRID, lw=1.1)
    ax.legend(title="最偏右前十", loc="upper right", frameon=False, fontsize=11, title_fontsize=12, labelcolor=base.INK, ncol=1)
    for spine in ax.spines.values():
        spine.set_visible(False)
    base.savefig(fig, out_name)


def plot_quadrant(quad):
    if quad.empty:
        return
    fig = base.setup_fig_size(15, 10.8)
    base.add_title(
        fig,
        "Beta 右移 x 一分分差影响率",
        "所有类别放在同一张图；分母分别为本类别本科线以上人数，单位‰",
    )
    ax = fig.add_axes([0.11, 0.13, 0.78, 0.70], facecolor=base.BG)
    x_mid = float(quad["beta_mean"].median())
    y_mid = float(quad["top100_avg_per_mille_passed_per_point"].median())
    for category, d in quad.groupby("category"):
        color = base.CATEGORY_COLORS.get(category, base.GREEN)
        ax.scatter(
            d["beta_mean"],
            d["top100_avg_per_mille_passed_per_point"],
            s=96,
            color=color,
            alpha=0.86,
            label=base.category_label(category),
        )
        for _, r in d.iterrows():
            ax.text(
                r["beta_mean"],
                r["top100_avg_per_mille_passed_per_point"],
                r["province"],
                fontsize=9.5,
                color=base.INK,
                alpha=0.92,
            )
    ax.axvline(x_mid, color=base.MUTED, lw=1.3)
    ax.axhline(y_mid, color=base.MUTED, lw=1.3)
    ax.set_xlabel("Beta 重心 beta_mean（本科线=0，线上最高分=1）", fontsize=16, color=base.INK)
    ax.set_ylabel("一分分差影响率（‰）", fontsize=16, color=base.INK)
    ax.tick_params(axis="both", labelsize=13, colors=base.MUTED)
    ax.grid(color=base.GRID, lw=1.0)
    ax.legend(frameon=False, fontsize=13, loc="upper right")
    for spine in ax.spines.values():
        spine.set_visible(False)
    base.savefig(fig, "18_mobile_beta_vs_point_gain_quadrant.png")


def plot_summary(group_metrics, pair, unusable):
    fig = base.setup_fig(13)
    base.add_title(fig, "本科线以上口径关键结论", "所有一分分差影响率、Beta 和分层均只基于本科线以上样本")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    hist_more = int((pair["more_forward_group"] == "历史组更前置").sum()) if len(pair) else 0
    phys_more = int((pair["more_forward_group"] == "物理组更前置").sum()) if len(pair) else 0
    close = int((pair["more_forward_group"] == "两组接近").sum()) if len(pair) else 0
    cards = [
        ("历史组更前置", f"{hist_more} 个省", base.CATEGORY_COLORS["历史类"]),
        ("物理组更前置", f"{phys_more} 个省", base.CATEGORY_COLORS["物理类"]),
        ("两组接近", f"{close} 个省", base.GOLD),
        ("可用样本", f"{len(group_metrics)} 个省/组进入本科线以上主分析；{len(unusable)} 条记录保留为不可用审计", base.GREEN),
    ]
    y = 0.78
    for title, body, color in cards:
        ax.add_patch(base.plt.Rectangle((0.06, y - 0.12), 0.88, 0.105, facecolor="#fffdf8", edgecolor=base.GRID, lw=1.5))
        ax.add_line(base.plt.Line2D([0.09, 0.09], [y - 0.105, y - 0.035], color=color, lw=10, solid_capstyle="round"))
        ax.text(0.13, y - 0.045, title, fontsize=23, weight="bold", color=base.INK, va="center")
        ax.text(0.13, y - 0.087, body, fontsize=18, color=base.MUTED, va="center")
        y -= 0.16
    base.savefig(fig, "19_mobile_final_stage_summary.png")


def write_docs(raw_lines, quality, unusable, point_gain, group_metrics, dimension, pair, quad):
    top = group_metrics.sort_values(["category", "rank_in_category"]).groupby("category").head(5)
    unavailable = unusable[["province", "category", "undergrad_line_score", "unusable_reason"]].copy() if len(unusable) else pd.DataFrame()
    lines = [
        "# 2025 高考本科线以上分布分析",
        "",
        "## 口径",
        "- 所有核心指标只使用本科线以上样本。",
        "- 本科线以上包含本科线当分，即 `score >= undergrad_line_score`。",
        "- 每省/组分母统一为本科线以上人数，一分分差影响率使用千分比。",
        "- 低分尾部是否截断不再作为主分析剔除依据；只要本科线落在表内即可进入。",
        "- 顶端合并行保留记录；一分分差影响率不使用顶端合并行，Beta 使用全体本科线以上样本并按下界计入。",
        "- Beta 归一化口径：本科线映射为 0，线上最高分映射为 1；拟合时仅为避免端点数学问题对 0/1 做极小 clip。",
        "- 海南原始一分一段表为 900 分制；本版按 `750/900` 线性缩放为 750 分制模拟口径，本科线 480 映射为 400，一分分差影响率按“每 1 个 750 分制等价分值”折算。",
        "",
        "## 数据覆盖",
        f"- 本科线记录：{len(raw_lines)} 条。",
        f"- 可用省/组：{int(quality['include_in_main'].sum()) if len(quality) else 0}。",
        f"- 不可用记录：{len(unusable)}。",
        "",
        "## 不可用记录",
        base.markdown_table(unavailable, floatfmt=".1f") if len(unavailable) else "无。",
        "",
        "## 各类别综合排名前五",
        base.markdown_table(top[["province", "category", "rollness_index", "beta_mean", "top100_avg_per_mille_passed_per_point", "stage"]]),
        "",
        "## 四个解释维度",
        "- 维度一：Beta 右移程度。主指标 `beta_mean`，越高表示本科线以上分布整体越靠高分端。",
        "- 维度二：一分分差影响率。主指标 `top100_avg_per_mille_passed_per_point`，表示本科线以上全体平均提高 1 分对应的排名前移人数占线上人数的比例，单位‰；前 25/50/75% 作为分段版本。",
        "- 维度三：高分端厚尾。主指标 `mass_top20`、`mass_top10`，表示归一化分数位于顶部 20%/10% 分数区间的人数占线上人数比例；越高表示高分端人数更厚。",
        "- 维度四：本科线附近堆积/左尾厚薄。主指标 `mass_bottom20`、`mass_bottom10`，越高表示本科线附近堆积越明显；其反向可解释为左尾更轻。",
        "- `top20_bottom20_ratio` 用于表达头尾对比：顶部 20% 分数区间人数占比 / 底部 20% 分数区间人数占比。",
        "",
        "### 四维指标样例（各类别综合前五）",
        base.markdown_table(
            top[
                [
                    "province",
                    "category",
                    "beta_mean",
                    "top100_avg_per_mille_passed_per_point",
                    "mass_top20",
                    "mass_bottom20",
                    "top20_bottom20_ratio",
                ]
            ]
        ),
        "",
        "## 历史/物理比较",
        base.markdown_table(pair[["province", "delta_rollness_history_minus_physics", "delta_beta_mean_history_minus_physics", "more_forward_group"]]) if len(pair) else "无可成对比较数据。",
        "",
        "## 四象限",
        "- 横轴：`beta_mean`，越高代表本科线以上分布越靠高分端。",
        "- 纵轴：`top100_avg_per_mille_passed_per_point`，越高代表本科线以上全体一分分差影响率越高。",
        "- 四象限图把历史、物理、普通放在同一张图，颜色区分类别。",
        "- 一分分差影响率分母分别使用同省/组本科线以上人数：历史除以历史线上人数，物理除以物理线上人数，普通/综合除以综合线上人数。",
        "- 图中中线使用全部可用省/组的整体中位数。",
        "",
        "## 地图输出",
        "- `21_mobile_map_point_gain_history.png`：历史组口径的一分分差影响率地图；普通/综合省份共用综合值。",
        "- `22_mobile_map_point_gain_physics.png`：物理组口径的一分分差影响率地图；普通/综合省份共用综合值。",
        "- `23_mobile_map_beta_right_shift_history.png`：历史组口径的 Beta 右移程度地图，数值越高表示本科线上样本更靠高分端。",
        "- `24_mobile_map_beta_right_shift_physics.png`：物理组口径的 Beta 右移程度地图，数值越高表示本科线上样本更靠高分端。",
        "- 浅灰区域代表当前本科线以上分析中无可用样本。地图使用省级 GeoJSON 绘制；若用于公开传播，建议替换为审图标准底图。",
        "",
        "## 输出文件",
        "- `raw_score_points.csv`：整合后的原始一分一段表记录。",
        "- `undergraduate_cutoff_records.csv`：本科线输入记录。",
        "- `undergrad_score_points.csv`：本科线以上主样本。",
        "- `undergrad_data_quality.csv`：本科线匹配和样本质量。",
        "- `undergrad_unusable_samples.csv`：本科线无法匹配或不可用记录。",
        "- `point_gain_undergrad_only.csv`：本科线以上前 25/50/75/100% 一分分差影响率。",
        "- `beta_undergrad_only_metrics.csv`：本科线以上 Beta 和分布指标。",
        "- `dimension_metrics_undergrad_only.csv`：本科线以上四个解释维度汇总。",
        "- `group_rollness_ranking.csv`：本科线以上综合卷度排名。",
        "- `history_physics_pair_comparison.csv`：同省历史/物理比较。",
        "- `rollness_beta_vs_point_gain_quadrant.csv`：Beta 右移 x 一分分差影响率四象限。",
    ]
    (OUT / "report.md").write_text("\n".join(lines), encoding="utf-8")
    (OUT / "analysis_framework.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    raw = base.load_clean()
    raw_lines, undergrad_points, quality_all, unusable = build_undergrad_samples(raw)
    quality_excluded = quality_all[~quality_all["include_in_main"]].copy()
    if len(quality_excluded):
        quality_excluded = quality_excluded.rename(columns={"exclusion_reason": "unusable_reason"})
        unusable = pd.concat([unusable, quality_excluded], ignore_index=True, sort=False)
    quality = quality_all[quality_all["include_in_main"]].copy()
    points_main = undergrad_points.merge(quality[["province", "category"]], on=["province", "category"], how="inner")
    point_metrics_all = point_gain_undergrad(undergrad_points, quality_all)
    point_metrics = point_metrics_all[point_metrics_all["include_in_main"]].copy()
    beta_metrics_all = beta_undergrad_metrics(undergrad_points, quality_all)
    beta_metrics = beta_metrics_all[beta_metrics_all["include_in_main"]].copy()
    group_metrics = add_stage(add_rollness(beta_metrics, point_metrics))
    dimension = dimension_metrics(group_metrics)
    pair = paired_comparison(group_metrics)
    quad = quadrant(group_metrics)
    point_metrics_display = two_group_display(point_metrics)
    group_metrics_display = two_group_display(group_metrics)

    raw.to_csv(OUT / "raw_score_points.csv", index=False)
    raw_lines.to_csv(OUT / "undergraduate_cutoff_records.csv", index=False)
    undergrad_points.to_csv(OUT / "undergrad_score_points.csv", index=False)
    quality_all.to_csv(OUT / "undergrad_data_quality.csv", index=False)
    unusable.to_csv(OUT / "undergrad_unusable_samples.csv", index=False)
    point_metrics_all.to_csv(OUT / "point_gain_undergrad_only_all_with_flags.csv", index=False)
    point_metrics.to_csv(OUT / "point_gain_undergrad_only.csv", index=False)
    beta_metrics_all.to_csv(OUT / "beta_undergrad_only_metrics_all_with_flags.csv", index=False)
    beta_metrics.to_csv(OUT / "beta_undergrad_only_metrics.csv", index=False)
    dimension.to_csv(OUT / "dimension_metrics_undergrad_only.csv", index=False)
    group_metrics.to_csv(OUT / "group_rollness_ranking.csv", index=False)
    pair.to_csv(OUT / "history_physics_pair_comparison.csv", index=False)
    quad.to_csv(OUT / "rollness_beta_vs_point_gain_quadrant.csv", index=False)

    plot_coverage(quality_all, unusable)
    plot_pair(pair)
    for seg, idx, pct in [("top25", 13, "25"), ("top50", 14, "50"), ("top75", 15, "75"), ("top100", 16, "100")]:
        base.compact_barh_panels(
            point_metrics_display,
            f"{seg}_avg_per_mille_passed_per_point",
            f"本科线以上前 {pct}%：一分分差影响率",
            "普通/综合省份并入历史组、物理组两个面板并标注“综合”；单位为‰",
            f"{idx}_mobile_top{pct}_point_gain_by_category.png",
            categories=["历史类", "物理类"],
            value_kind="permille",
            ascending=True,
        )
    stale = FIG / "17c_mobile_beta_undergrad_general.png"
    if stale.exists():
        stale.unlink()
    for category, slug, suffix in [("历史类", "history", "a"), ("物理类", "physics", "b")]:
        plot_beta_overlay(group_metrics, category, f"17{suffix}_mobile_beta_undergrad_{slug}.png")
    base.compact_barh_panels(
        group_metrics_display,
        "beta_mean",
        "本科线以上 Beta 右移程度",
        "普通/综合省份并入历史组、物理组两个面板并标注“综合”",
        "17d_mobile_beta_rightness_by_category.png",
        categories=["历史类", "物理类"],
        value_kind="index",
        ascending=True,
    )
    plot_quadrant(quad)
    plot_summary(group_metrics, pair, unusable)
    base.compact_barh_panels(
        group_metrics,
        "rollness_index",
        "本科线以上综合卷度三层排序",
        "高压前置型、密集竞争型、稳态竞争型均基于本科线以上样本",
        "20_mobile_undergrad_rollness_ranking_by_category.png",
        value_kind="index",
        ascending=True,
    )
    write_docs(raw_lines, quality_all, unusable, point_metrics, group_metrics, dimension, pair, quad)
    print(f"written {OUT}")
    print(quality_all.groupby("category")["include_in_main"].agg(["sum", "count"]).to_string())
    if len(unusable):
        print(unusable[["province", "category", "undergrad_line_score", "unusable_reason"]].to_string(index=False))


if __name__ == "__main__":
    main()
