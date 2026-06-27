from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs" / "gaokao_rollness_undergrad_only"
RAW_OUT = OUT / "c9_general_plan_raw_2025.csv"
FILTERED_OUT = OUT / "c9_general_plan_filtered_2025.csv"
SUMMARY_OUT = OUT / "c9_general_plan_by_province_category_2025.csv"

API = "https://api.zjzw.cn/web/api/"
C9_SCHOOLS = {
    140: "清华大学",
    31: "北京大学",
    132: "复旦大学",
    125: "上海交通大学",
    114: "浙江大学",
    111: "南京大学",
    66: "中国科学技术大学",
    330: "西安交通大学",
    34: "哈尔滨工业大学",
}

PROVINCES = {
    11: "北京",
    12: "天津",
    13: "河北",
    14: "山西",
    15: "内蒙古",
    21: "辽宁",
    22: "吉林",
    23: "黑龙江",
    31: "上海",
    32: "江苏",
    33: "浙江",
    34: "安徽",
    35: "福建",
    36: "江西",
    37: "山东",
    41: "河南",
    42: "湖北",
    43: "湖南",
    44: "广东",
    45: "广西",
    46: "海南",
    50: "重庆",
    51: "四川",
    52: "贵州",
    53: "云南",
    54: "西藏",
    61: "陕西",
    62: "甘肃",
    63: "青海",
    64: "宁夏",
    65: "新疆",
}

EXCLUDE_TERMS = [
    "强基",
    "专项",
    "提前",
    "艺术",
    "体育",
    "高水平",
    "保送",
    "综合评价",
    "三位一体",
    "中外合作",
    "合作办学",
    "民族班",
    "预科",
    "定向",
]


def request_json(params: dict) -> dict:
    query = urllib.parse.urlencode(params, safe="/")
    url = f"{API}?{query}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Referer": "https://www.gaokao.cn/",
            "Accept": "application/json,text/plain,*/*",
        },
    )
    with urllib.request.urlopen(req, timeout=8) as resp:
        body = resp.read().decode("utf-8", errors="replace")
    try:
        return json.loads(body)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"non-json response for {url}: {body[:200]}") from exc


def fetch_plan(school_id: int, province_id: int, year: int = 2025) -> list[dict]:
    rows: list[dict] = []
    page = 1
    size = 100
    while True:
        data = request_json(
            {
                "school_id": school_id,
                "local_province_id": province_id,
                "year": year,
                "page": page,
                "size": size,
                "uri": "apidata/api/gkv3/plan/school",
            }
        )
        if data.get("code") != "0000":
            raise RuntimeError(f"api error {data}")
        block = data.get("data") or {}
        items = block.get("item") or []
        for item in items:
            item = dict(item)
            item["queried_school_id"] = school_id
            item["queried_school_name"] = C9_SCHOOLS[school_id]
            item["queried_province_id"] = province_id
            item["queried_province_name"] = PROVINCES[province_id]
            rows.append(item)
        num_found = int(block.get("numFound") or 0)
        if page * size >= num_found or not items:
            break
        page += 1
        time.sleep(0.05)
    return rows


def write_outputs(rows: list[dict]) -> None:
    raw = pd.DataFrame(rows)
    raw.to_csv(RAW_OUT, index=False)
    if raw.empty or "local_province_name" not in raw.columns:
        return
    raw["province"] = raw["local_province_name"].fillna(raw["queried_province_name"])
    raw["school"] = raw["queried_school_name"]
    raw["category"] = raw["local_type_name"].map(map_category)
    raw["plan_count"] = pd.to_numeric(raw["num"], errors="coerce").fillna(0).astype(int)
    include = raw.apply(include_reason, axis=1, result_type="expand")
    raw["included_in_c9_general_count"] = include[0]
    raw["exclude_reason"] = include[1]
    cols = [
        "province",
        "category",
        "school",
        "spname",
        "plan_count",
        "local_batch_name",
        "local_type_name",
        "zslx_name",
        "sg_info",
        "remark",
        "included_in_c9_general_count",
        "exclude_reason",
        "queried_school_id",
        "queried_province_id",
        "fetch_error",
    ]
    filtered = raw[[c for c in cols if c in raw.columns]].copy()
    filtered.to_csv(FILTERED_OUT, index=False)
    summary = (
        filtered[filtered["included_in_c9_general_count"]]
        .groupby(["province", "category"], as_index=False)
        .agg(c9_general_plan_count=("plan_count", "sum"), c9_plan_rows=("plan_count", "count"))
        .sort_values(["category", "province"])
    )
    summary.to_csv(SUMMARY_OUT, index=False)


def map_category(local_type_name: str) -> str:
    s = str(local_type_name or "")
    if "历史" in s or s == "文科":
        return "历史类"
    if "物理" in s or s == "理科":
        return "物理类"
    if "综合" in s or "不分" in s:
        return "普通类"
    return s or "未知"


def include_reason(row: pd.Series) -> tuple[bool, str]:
    batch = str(row.get("local_batch_name", "") or "")
    zslx = str(row.get("zslx_name", "") or "")
    text = " ".join(
        str(row.get(c, "") or "")
        for c in ["local_batch_name", "zslx_name", "spname", "sp_name", "remark", "info", "sg_info"]
    )
    if not any(k in batch for k in ["本科批", "本科一批", "本科普通批", "普通类一段", "常规批"]):
        return False, "非普通本科批/常规批"
    if zslx not in ["", "-", "普通类", "普通"]:
        return False, f"招生类型为{zslx}"
    for term in EXCLUDE_TERMS:
        if term in text:
            return False, f"含排除关键词：{term}"
    return True, ""


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for school_id in C9_SCHOOLS:
        for province_id in PROVINCES:
            try:
                rows.extend(fetch_plan(school_id, province_id))
            except Exception as exc:
                rows.append(
                    {
                        "queried_school_id": school_id,
                        "queried_school_name": C9_SCHOOLS[school_id],
                        "queried_province_id": province_id,
                        "queried_province_name": PROVINCES[province_id],
                        "fetch_error": str(exc),
                    }
                )
            time.sleep(0.03)
        write_outputs(rows)
        print(f"fetched {C9_SCHOOLS[school_id]}", flush=True)
    summary = pd.read_csv(SUMMARY_OUT)
    print(summary.to_string(index=False))
    print(f"wrote {SUMMARY_OUT}")


if __name__ == "__main__":
    main()
