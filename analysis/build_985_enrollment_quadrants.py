from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import pandas as pd

import build_integrated_analysis as base


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs" / "gaokao_rollness_undergrad_only"
FIG = OUT / "figures_mobile"
ENROLLMENT = Path("/Users/sousekilyu/Documents/cli-chat/gaokao_2025_data/Analysis/985_enrollment_by_province.csv")
POINT_GAIN = OUT / "point_gain_undergrad_only.csv"
QUALITY = OUT / "undergrad_data_quality.csv"
VALIDATION = OUT / "985_enrollment_validation.csv"
MERGED = OUT / "985_enrollment_vs_point_gain_2025.csv"

base.OUT = OUT
base.FIG = FIG


def normalize_category(value: str) -> str:
    mapping = {
        "综合": "普通类",
        "普通": "普通类",
        "文科": "历史类",
        "理科": "物理类",
    }
    return mapping.get(str(value), str(value))


def with_general(df: pd.DataFrame) -> pd.DataFrame:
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


def validate(enroll: pd.DataFrame, point: pd.DataFrame) -> pd.DataFrame:
    expected = point[["province", "category"]].copy()
    actual = enroll[["province", "category", "enrollment", "source", "note"]].copy()
    left = expected.merge(actual, on=["province", "category"], how="left", indicator=True)
    right = actual.merge(expected, on=["province", "category"], how="left", indicator=True)
    rows = []
    for _, r in left.iterrows():
        rows.append(
            {
                "province": r["province"],
                "category": r["category"],
                "status": "matched" if r["_merge"] == "both" else "missing_in_985_table",
                "enrollment": r.get("enrollment"),
                "source": r.get("source"),
                "note": r.get("note"),
            }
        )
    for _, r in right[right["_merge"] != "both"].iterrows():
        rows.append(
            {
                "province": r["province"],
                "category": r["category"],
                "status": "extra_in_985_table",
                "enrollment": r.get("enrollment"),
                "source": r.get("source"),
                "note": r.get("note"),
            }
        )
    return pd.DataFrame(rows)


def plot_category(d: pd.DataFrame, category: str, out_name: str):
    g = d[d["category"].eq(category)].dropna(
        subset=["top100_avg_per_mille_passed_per_point", "985_enrollment_per_10k_undergrad"]
    )
    if g.empty:
        return
    color = base.CATEGORY_COLORS.get(category, base.GREEN)
    fig = base.setup_fig_size(12.4, 10.2)
    base.add_title(
        fig,
        f"{base.category_label(category)}：985名额比例 x 一分分差影响率",
        "横轴为本科线以上全体一分分差影响率；纵轴为 985 名额/本科线以上人数，单位为万分比",
    )
    ax = fig.add_axes([0.13, 0.14, 0.78, 0.68], facecolor=base.BG)
    ax.scatter(
        g["top100_avg_per_mille_passed_per_point"],
        g["985_enrollment_per_10k_undergrad"],
        s=96,
        color=color,
        alpha=0.86,
        edgecolor=base.INK,
        linewidth=0.7,
    )
    for _, r in g.iterrows():
        ax.text(
            r["top100_avg_per_mille_passed_per_point"],
            r["985_enrollment_per_10k_undergrad"],
            r["province_label"],
            fontsize=10,
            color=base.INK,
            alpha=0.9,
        )
    x_mid = float(g["top100_avg_per_mille_passed_per_point"].median())
    y_mid = float(g["985_enrollment_per_10k_undergrad"].median())
    ax.axvline(x_mid, color=base.MUTED, lw=1.2)
    ax.axhline(y_mid, color=base.MUTED, lw=1.2)
    ax.set_xlabel("一分分差影响率（‰）", fontsize=16, color=base.INK)
    ax.set_ylabel("985名额 / 本科线以上人数（万分比）", fontsize=16, color=base.INK)
    ax.tick_params(axis="both", labelsize=13, colors=base.MUTED)
    ax.grid(color=base.GRID, lw=1.0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    base.savefig(fig, out_name)


def main():
    enroll = pd.read_csv(ENROLLMENT)
    enroll["category"] = enroll["category"].map(normalize_category)
    enroll["enrollment"] = pd.to_numeric(enroll["enrollment"], errors="coerce")
    point = pd.read_csv(POINT_GAIN)
    quality = pd.read_csv(QUALITY)
    valid = validate(enroll, point)
    valid.to_csv(VALIDATION, index=False)

    merged = point.merge(
        enroll[["province", "category", "enrollment", "source", "note"]],
        on=["province", "category"],
        how="left",
    )
    merged = merged.merge(
        quality[["province", "category", "line_source"]],
        on=["province", "category"],
        how="left",
    )
    merged = merged.rename(columns={"enrollment": "985_enrollment"})
    merged["985_enrollment_per_10k_undergrad"] = (
        merged["985_enrollment"] / merged["above_undergrad_count"] * 10000
    )
    merged.to_csv(MERGED, index=False)

    display = with_general(merged)
    plot_category(display, "历史类", "25_mobile_985_enrollment_vs_point_gain_history.png")
    plot_category(display, "物理类", "26_mobile_985_enrollment_vs_point_gain_physics.png")
    print(valid["status"].value_counts().to_string())
    print(f"wrote {MERGED}")


if __name__ == "__main__":
    main()
