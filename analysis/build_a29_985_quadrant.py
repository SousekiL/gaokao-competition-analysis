from __future__ import annotations

import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, NullFormatter
import numpy as np
import pandas as pd

import build_integrated_analysis as base


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs" / "gaokao_rollness_undergrad_only"
FIG = OUT / "figures_mobile"
DETAIL = Path("/Users/sousekilyu/Documents/cli-chat/gaokao_2025_data/Analysis/985_enrollment_detail_final.csv")
POINT_GAIN = OUT / "point_gain_undergrad_only.csv"

base.OUT = OUT
base.FIG = FIG

PROVINCES = {
    "北京",
    "天津",
    "上海",
    "重庆",
    "河北",
    "山西",
    "辽宁",
    "吉林",
    "黑龙江",
    "江苏",
    "浙江",
    "安徽",
    "福建",
    "江西",
    "山东",
    "河南",
    "湖北",
    "湖南",
    "广东",
    "海南",
    "四川",
    "贵州",
    "云南",
    "陕西",
    "甘肃",
    "青海",
    "内蒙古",
    "广西",
    "宁夏",
    "新疆",
    "西藏",
}

SCOPE_NOTE = "注：当前985招生数据采用29所可完整采集学校；稳健性对比显示不同学校子集下省份排序整体变化不大。"

A29_UNIVERSITIES = [
    "上海交通大学",
    "东南大学",
    "中南大学",
    "中国人民大学",
    "中国海洋大学",
    "中央民族大学",
    "中山大学",
    "兰州大学",
    "北京大学",
    "北京师范大学",
    "北京理工大学",
    "北京航空航天大学",
    "华东师范大学",
    "华中科技大学",
    "华南理工大学",
    "南京大学",
    "南开大学",
    "厦门大学",
    "同济大学",
    "哈尔滨工业大学",
    "四川大学",
    "复旦大学",
    "天津大学",
    "山东大学",
    "浙江大学",
    "清华大学",
    "西北工业大学",
    "西安交通大学",
    "重庆大学",
]

BODY_PROVINCE_RE = re.compile(r"在([^，。\s]+?)地区招生总人数为(\d+)人")


def repair_province(row: pd.Series) -> dict:
    province_raw = str(row["province"])
    enrollment = pd.to_numeric(row["enrollment"], errors="coerce")
    result = {
        "university": row["university"],
        "province_raw": province_raw,
        "province": province_raw if province_raw in PROVINCES else np.nan,
        "enrollment": enrollment,
        "source": row.get("source", ""),
        "repair_status": "valid_province" if province_raw in PROVINCES else "unresolved_invalid_province",
        "parsed_province": "",
        "parsed_enrollment": np.nan,
        "include_reason": "",
    }
    if province_raw in PROVINCES:
        return result
    match = BODY_PROVINCE_RE.search(province_raw)
    if not match:
        return result
    parsed_province = match.group(1)
    parsed_enrollment = int(match.group(2))
    result["parsed_province"] = parsed_province
    result["parsed_enrollment"] = parsed_enrollment
    if parsed_province not in PROVINCES:
        result["repair_status"] = "parsed_province_not_in_whitelist"
    elif not np.isfinite(enrollment) or int(enrollment) != parsed_enrollment:
        result["repair_status"] = "parsed_enrollment_mismatch"
    else:
        result["province"] = parsed_province
        result["repair_status"] = "repaired_from_body_text"
    return result


def load_clean_detail() -> tuple[pd.DataFrame, pd.DataFrame]:
    raw = pd.read_csv(DETAIL)
    repaired = pd.DataFrame([repair_province(row) for _, row in raw.iterrows()])
    repaired["enrollment"] = pd.to_numeric(repaired["enrollment"], errors="coerce")
    repaired["is_a29"] = repaired["university"].isin(A29_UNIVERSITIES)
    repaired["include_in_a29"] = (
        repaired["is_a29"]
        & repaired["province"].notna()
        & repaired["enrollment"].notna()
        & (repaired["enrollment"] > 0)
    )
    repaired["include_reason"] = np.select(
        [
            ~repaired["is_a29"],
            repaired["province"].isna(),
            repaired["enrollment"].isna() | (repaired["enrollment"] <= 0),
            repaired["include_in_a29"],
        ],
        [
            "非本轮985完整样本学校，剔除",
            "省份无法修复，本轮剔除",
            "招生人数缺失或非正，本轮剔除",
            "进入985大学招生比例主分析",
        ],
        default="本轮剔除",
    )
    cleaned = repaired[repaired["include_in_a29"]].copy()
    cleaned = cleaned[
        [
            "university",
            "province",
            "enrollment",
            "source",
            "repair_status",
            "province_raw",
            "parsed_province",
            "parsed_enrollment",
        ]
    ].sort_values(["university", "province"])
    return cleaned, repaired


def province_undergrad_and_influence() -> pd.DataFrame:
    point = pd.read_csv(POINT_GAIN)
    d = point[point["include_in_main"].fillna(False)].copy()
    rows = []
    for province, g in d.groupby("province"):
        total = float(g["above_undergrad_count"].sum())
        weighted_top25 = (
            (g["top25_avg_per_mille_passed_per_point"] * g["above_undergrad_count"]).sum() / total
            if total > 0
            else np.nan
        )
        rows.append(
            {
                "province": province,
                "above_undergrad_total": int(total),
                "category_coverage": "/".join(sorted(g["category"].astype(str).unique())),
                "top25_influence_per_mille": weighted_top25,
                "group_count": int(len(g)),
            }
        )
    return pd.DataFrame(rows)


def classify_quadrants(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    x_mid = float(d["top25_influence_per_mille"].median())
    y_mid = float(d["a29_985_rate_per_10k"].median())
    conditions = [
        (d["top25_influence_per_mille"] >= x_mid) & (d["a29_985_rate_per_10k"] >= y_mid),
        (d["top25_influence_per_mille"] >= x_mid) & (d["a29_985_rate_per_10k"] < y_mid),
        (d["top25_influence_per_mille"] < x_mid) & (d["a29_985_rate_per_10k"] >= y_mid),
        (d["top25_influence_per_mille"] < x_mid) & (d["a29_985_rate_per_10k"] < y_mid),
    ]
    labels = ["高影响-高名额", "高影响-低名额", "低影响-高名额", "低影响-低名额"]
    d["quadrant"] = np.select(conditions, labels, default="")
    d["x_median_top25_influence_per_mille"] = x_mid
    d["y_median_a29_985_rate_per_10k"] = y_mid
    return d


def plot_ranking(df: pd.DataFrame) -> None:
    d = df.dropna(subset=["a29_985_rate_per_10k"]).sort_values("a29_985_rate_per_10k", ascending=True)
    fig = base.setup_fig(max(9.0, 0.34 * len(d) + 2.9))
    base.add_title(
        fig,
        "985大学招生比例排名",
        f"招生比例 = 985大学名额 / 本科线以上总人数，单位为万分比\n{SCOPE_NOTE}",
    )
    ax = fig.add_axes([0.22, 0.14, 0.68, 0.72], facecolor=base.BG)
    vals = d["a29_985_rate_per_10k"].to_numpy(dtype=float)
    ax.barh(d["province"], vals, color=base.GREEN, height=0.62)
    pad = max((vals.max() - vals.min()) * 0.025, 2)
    for y, v in enumerate(vals):
        ax.text(v + pad, y, f"{v:.1f}", va="center", fontsize=11, color=base.INK)
    xmin = max(0, vals.min() - max((vals.max() - vals.min()) * 0.12, 10))
    xmax = vals.max() + max((vals.max() - vals.min()) * 0.18, 40)
    ax.set_xlim(xmin, xmax)
    ax.set_xlabel("985大学招生比例（万分比）", fontsize=15, color=base.INK, labelpad=10)
    ax.tick_params(axis="x", labelsize=12, colors=base.MUTED)
    ax.tick_params(axis="y", labelsize=12, colors=base.MUTED)
    ax.grid(axis="x", color=base.GRID, lw=1.0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    base.savefig(fig, "27_mobile_a29_985_rate_ranking.png")


def plot_quadrant(df: pd.DataFrame) -> None:
    d = df.dropna(subset=["top25_influence_per_mille", "a29_985_rate_per_10k"]).copy()
    x_mid = float(d["top25_influence_per_mille"].median())
    y_mid = float(d["a29_985_rate_per_10k"].median())
    fig = base.setup_fig_size(12.4, 10.2)
    base.add_title(
        fig,
        "985大学招生比例 x 前25%一分分差影响率",
        f"横轴为本科线以上前25%一分分差影响率；纵轴为985大学名额/本科线以上总人数，双对数刻度\n{SCOPE_NOTE}",
    )
    ax = fig.add_axes([0.13, 0.14, 0.78, 0.68], facecolor=base.BG)
    ax.scatter(
        d["top25_influence_per_mille"],
        d["a29_985_rate_per_10k"],
        s=108,
        color=base.GREEN,
        alpha=0.88,
        edgecolor=base.INK,
        linewidth=0.7,
    )
    for _, r in d.iterrows():
        ax.text(
            r["top25_influence_per_mille"],
            r["a29_985_rate_per_10k"],
            r["province"],
            fontsize=10,
            color=base.INK,
            alpha=0.9,
        )
    ax.axvline(x_mid, color=base.MUTED, lw=1.2)
    ax.axhline(y_mid, color=base.MUTED, lw=1.2)
    ax.set_xscale("log")
    ax.set_yscale("log")
    x_ticks = [1.5, 1.8, 2.2, 2.8, 3.2]
    ax.set_xticks([t for t in x_ticks if d["top25_influence_per_mille"].min() <= t <= d["top25_influence_per_mille"].max() * 1.08])
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:.1f}"))
    ax.xaxis.set_minor_formatter(NullFormatter())
    ticks = [150, 200, 300, 450, 650]
    ax.set_yticks([t for t in ticks if d["a29_985_rate_per_10k"].min() <= t <= d["a29_985_rate_per_10k"].max() * 1.08])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:.0f}"))
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.set_xlabel("前25%一分分差影响率（‰，对数刻度）", fontsize=16, color=base.INK)
    ax.set_ylabel("985大学招生比例（万分比，对数刻度）", fontsize=16, color=base.INK)
    ax.tick_params(axis="both", labelsize=13, colors=base.MUTED)
    ax.grid(color=base.GRID, lw=1.0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.text(0.13, 0.06, "中线为可用省份中位数；普通/综合省份按省级综合样本计算", fontsize=12, color=base.MUTED)
    base.savefig(fig, "28_mobile_a29_985_vs_top25_influence_quadrant.png")


def write_report_section(rate: pd.DataFrame, audit: pd.DataFrame) -> None:
    report = OUT / "report.md"
    framework = OUT / "analysis_framework.md"
    ranking = rate.sort_values("a29_985_rate_per_10k", ascending=False).head(10)
    section = "\n".join(
        [
            "",
            "## 985大学招生比例",
            "- 本轮主口径使用 `985_enrollment_detail_final.csv` 中可完整采集的985大学样本，不使用旧版省级汇总表作为主图输入。",
            "- 注：当前985招生数据包含29所可完整采集学校；由于数据收集限制，未把所有985高校纳入主图。稳健性对比显示，不同学校子集下省份排序整体变化不大，因此该口径可用于探索性比较。",
            "- 不使用C9口径：当前中国科学技术大学只有6省数据，严格C9会让多数省份被低估。",
            "- 不使用特控线图：特控线不是随机划线，但各省算法和原始分数不可直接跨省比较。",
            "- 招生比例：`a29_985_rate_per_10k = a29_985_enrollment / above_undergrad_total * 10000`，单位为万分比。",
            "- 横轴前25%一分分差影响率：历史/物理省份按本科线以上人数加权，普通/综合省份直接使用普通类。",
            "- 四象限图只保留省级总图，不再拆历史/物理；横轴和纵轴均使用对数刻度以压缩省份之间的视觉距离。",
            f"- 数据清洗：共 {len(audit)} 条原始985明细，其中正文污染行 {(audit['repair_status'] == 'repaired_from_body_text').sum()} 条已修复；985大学招生比例主分析明细 {int(audit['include_in_a29'].sum())} 条。",
            "",
            "### 985大学招生比例前十",
            base.markdown_table(
                ranking[
                    [
                        "province",
                        "a29_985_enrollment",
                        "above_undergrad_total",
                        "a29_985_rate_per_10k",
                        "top25_influence_per_mille",
                        "quadrant",
                    ]
                ],
                floatfmt=".2f",
            ),
            "",
            "### 新增输出",
            "- `a29_985_detail_cleaned.csv`：985大学分省明细清洗结果。",
            "- `a29_985_cleaning_audit.csv`：985明细清洗、正文污染行修复和剔除审计。",
            "- `a29_985_by_province.csv`：省级985大学名额汇总。",
            "- `a29_985_rate_by_province.csv`：省级本科线以上人数、前25%一分分差影响率和985大学招生比例。",
            "- `a29_985_vs_top25_influence_quadrant.csv`：985大学招生比例 x 前25%一分分差影响率四象限。",
            "- `27_mobile_a29_985_rate_ranking.png`：各省985大学招生比例排名。",
            "- `28_mobile_a29_985_vs_top25_influence_quadrant.png`：985大学招生比例 x 前25%一分分差影响率四象限图。",
            "",
        ]
    )
    for path in [report, framework]:
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        text = re.sub(r"\n## 985 名额数据\n.*?(?=\n## 985大学招生比例\n|\Z)", "\n", text, flags=re.S)
        old_marker = "\n## 29所A级985名额比例\n"
        new_marker = "\n## 985大学招生比例\n"
        if new_marker in text:
            text = text.split(new_marker)[0].rstrip() + section + "\n"
        elif old_marker in text:
            text = text.split(old_marker)[0].rstrip() + section + "\n"
        else:
            text = text.rstrip() + section + "\n"
        path.write_text(text, encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    detail, audit = load_clean_detail()
    by_province = (
        detail.groupby("province", as_index=False)
        .agg(a29_985_enrollment=("enrollment", "sum"), a29_985_university_count=("university", "nunique"))
        .sort_values("province")
    )
    province = province_undergrad_and_influence()
    rate = province.merge(by_province, on="province", how="left")
    rate["a29_985_rate_per_10k"] = rate["a29_985_enrollment"] / rate["above_undergrad_total"] * 10000
    rate = classify_quadrants(rate.dropna(subset=["a29_985_enrollment"]).copy()).sort_values(
        "a29_985_rate_per_10k", ascending=False
    )

    detail.to_csv(OUT / "a29_985_detail_cleaned.csv", index=False)
    audit.to_csv(OUT / "a29_985_cleaning_audit.csv", index=False)
    by_province.to_csv(OUT / "a29_985_by_province.csv", index=False)
    rate.to_csv(OUT / "a29_985_rate_by_province.csv", index=False)
    rate.to_csv(OUT / "a29_985_vs_top25_influence_quadrant.csv", index=False)
    plot_ranking(rate)
    plot_quadrant(rate)
    write_report_section(rate, audit)

    coverage = detail.groupby("university")["province"].nunique().sort_values(ascending=False)
    print("a29 universities", coverage.size)
    print(coverage.value_counts().sort_index(ascending=False).to_string())
    print("provinces in quadrant", len(rate))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
