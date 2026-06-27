from __future__ import annotations

import csv
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "processed"
VIDEO = Path(__file__).resolve().parents[1]
SRC = VIDEO / "src"


def read_csv(name: str) -> list[dict]:
    with (OUT / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(row: dict, key: str) -> float:
    value = row.get(key, "")
    if value in ("", "nan", "NaN", None):
        return float("nan")
    return float(value)


def clean_float(value: float, digits: int = 4) -> float | None:
    if not math.isfinite(value):
        return None
    return round(float(value), digits)


def top(rows: list[dict], key: str, n: int) -> list[dict]:
    valid = [r for r in rows if math.isfinite(num(r, key))]
    return sorted(valid, key=lambda r: num(r, key), reverse=True)[:n]


def main() -> None:
    point = read_csv("point_gain_undergrad_only.csv")
    province = read_csv("province_framework_metrics.csv")
    dim = read_csv("dimension_metrics_undergrad_only.csv")
    beta = read_csv("beta_undergrad_only_metrics.csv")

    def map_values(category: str) -> dict[str, float | None]:
        out: dict[str, float | None] = {}
        for r in dim:
            if r["category"] != category:
                continue
            out[r["province"]] = clean_float(num(r, "top100_avg_per_mille_passed_per_point"), 2)
        for r in dim:
            if r["category"] != "普通类":
                continue
            val = clean_float(num(r, "top100_avg_per_mille_passed_per_point"), 2)
            out.setdefault(r["province"], val)
        return out

    map_history = map_values("历史类")
    map_physics = map_values("物理类")

    point = [r for r in point if str(r.get("include_in_main", "")).lower() == "true"]
    province = [r for r in province if math.isfinite(num(r, "top25_influence_per_mille"))]

    overall_examples = []
    for p, c in [("江西", "历史类"), ("江苏", "历史类"), ("江苏", "物理类")]:
        row = next(r for r in point if r["province"] == p and r["category"] == c)
        overall_examples.append(
            {
                "label": f"{p}{c.replace('类', '组')}",
                "people": round(num(row, "top100_avg_people_passed_per_point")),
                "permille": clean_float(num(row, "top100_avg_per_mille_passed_per_point"), 2),
            }
        )

    top25_examples = []
    for p, c in [("江苏", "历史类"), ("云南", "历史类"), ("江苏", "物理类")]:
        row = next(r for r in point if r["province"] == p and r["category"] == c)
        top25_examples.append(
            {
                "label": f"{p}{c.replace('类', '组')}",
                "people": round(num(row, "top25_avg_people_passed_per_point")),
                "permille": clean_float(num(row, "top25_avg_per_mille_passed_per_point"), 2),
            }
        )

    overall_bars = [
        {
            "label": r["province"],
            "value": clean_float(num(r, "top100_influence_per_mille"), 2),
        }
        for r in top(province, "top100_influence_per_mille", 9)
    ]

    top25_bars = [
        {
            "label": r["province"],
            "value": clean_float(num(r, "top25_influence_per_mille"), 2),
        }
        for r in top(province, "top25_influence_per_mille", 9)
    ]

    matrix_provinces = ["江苏", "浙江", "安徽", "河北", "云南", "江西", "广东", "上海"]
    matrix = []
    for name in matrix_provinces:
        r = next(row for row in province if row["province"] == name)
        matrix.append(
            {
                "province": name,
                "values": [
                    clean_float(num(r, "top25_influence_per_mille"), 2),
                    clean_float(num(r, "top50_influence_per_mille"), 2),
                    clean_float(num(r, "top75_influence_per_mille"), 2),
                    clean_float(num(r, "top100_influence_per_mille"), 2),
                ],
            }
        )

    tail_rows = []
    for r in top(province, "mass_top20", 9):
        tail_rows.append(
            {
                "label": r["province"],
                "value": clean_float(num(r, "mass_top20") * 100, 2),
            }
        )

    rate_rows = []
    for r in sorted(province, key=lambda x: num(x, "a29_985_rate_per_10k"), reverse=True)[:9]:
        rate_rows.append(
            {
                "label": r["province"],
                "value": clean_float(num(r, "a29_985_rate_per_10k"), 0),
            }
        )

    bubble = []
    highlight = {"江苏", "安徽", "云南", "河北", "江西"}
    for r in province:
        bubble.append(
            {
                "province": r["province"],
                "x": clean_float(num(r, "top25_influence_per_mille"), 4),
                "y": clean_float(num(r, "a29_985_rate_per_10k"), 4),
                "size": clean_float(num(r, "mass_top20"), 5),
                "highlight": r["province"] in highlight,
            }
        )

    # One mixed curve screen: keep the most relevant/right-shifted examples and use a label suffix
    # for comprehensive provinces.
    curve_names = [
        ("江苏", "历史类"),
        ("江苏", "物理类"),
        ("上海", "普通类"),
        ("天津", "普通类"),
        ("浙江", "普通类"),
        ("重庆", "物理类"),
        ("云南", "历史类"),
        ("安徽", "物理类"),
    ]
    curves = []
    for p, c in curve_names:
        r = next(row for row in beta if row["province"] == p and row["category"] == c)
        suffix = "（综合）" if c == "普通类" else ("物理" if c == "物理类" else "历史")
        curves.append(
            {
                "label": f"{p}{suffix}",
                "alpha": clean_float(num(r, "alpha"), 6),
                "beta": clean_float(num(r, "beta"), 6),
                "mean": clean_float(num(r, "beta_mean"), 4),
                "highlight": p in {"江苏", "上海", "天津", "浙江"},
            }
        )

    payload = {
        "overallExamples": overall_examples,
        "top25Examples": top25_examples,
        "overallBars": overall_bars,
        "top25Bars": top25_bars,
        "matrix": matrix,
        "tailRows": tail_rows,
        "rateRows": rate_rows,
        "bubble": bubble,
        "curves": curves,
        "mapHistory": map_history,
        "mapPhysics": map_physics,
        "tiers": [
            {"name": "高压窄口型", "items": ["江苏", "安徽", "云南", "河北", "江西", "山东", "河南"]},
            {"name": "高压宽口型", "items": ["上海", "天津", "广东", "四川", "重庆", "福建", "宁夏", "湖北"]},
            {"name": "竞争密集型", "items": ["其他省份"]},
        ],
    }

    SRC.mkdir(parents=True, exist_ok=True)
    text = "export const videoData = " + json.dumps(payload, ensure_ascii=False, indent=2) + " as const;\n"
    (SRC / "videoData.ts").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
