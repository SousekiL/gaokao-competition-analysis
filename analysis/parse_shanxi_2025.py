from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup


ROOT = Path(__file__).resolve().parents[2]
REPLACEMENT = ROOT / "work" / "gaokao_rollness_v2" / "replacement_score_points.csv"
SOURCES = [
    ("历史类", Path("/tmp/shanxi_history_2025_real.html"), "https://www.dxsbb.com/news/148843.html"),
    ("物理类", Path("/tmp/shanxi_physics_2025_real.html"), "https://www.dxsbb.com/news/148842.html"),
]


def digits(text: str) -> int | None:
    found = re.findall(r"\d+", str(text))
    if not found:
        return None
    return int("".join(found))


def parse_table(category: str, path: Path, source_url: str) -> pd.DataFrame:
    soup = BeautifulSoup(path.read_text(encoding="utf-8", errors="ignore"), "html.parser")
    table = soup.find("table")
    if table is None:
        raise ValueError(f"{path} 没有表格")
    rows = []
    for tr in table.find_all("tr")[1:]:
        cells = [td.get_text("", strip=True).replace("\xa0", "") for td in tr.find_all("td")]
        if len(cells) < 3:
            continue
        score_text, same_text, rank_text = cells[:3]
        score_num = digits(score_text)
        same = digits(same_text)
        rank = digits(rank_text)
        if score_num is None or same is None or rank is None:
            continue
        score = f"{score_num}分以上" if "以上" in score_text else str(score_num)
        rows.append(
            {
                "province": "山西",
                "category": category,
                "score": score,
                "same_score": same,
                "rank": rank,
                "source": source_url,
            }
        )
    out = pd.DataFrame(rows)
    if out.empty:
        raise ValueError(f"{path} 未解析出数据")
    out["score_num"] = out["score"].astype(str).str.extract(r"(\d+)").astype(int)
    out = out.sort_values("score_num", ascending=False).drop(columns=["score_num"]).reset_index(drop=True)
    ranks = out["rank"].to_numpy(dtype=float)
    same = out["same_score"].to_numpy(dtype=float)
    diff = pd.Series(ranks).diff().fillna(ranks[0]).to_numpy() - same
    if len(diff):
        diff[0] = 0
    if not (diff == 0).all():
        bad = out.assign(diff=diff)
        bad = bad[bad["diff"] != 0].head(10)
        raise ValueError(f"{category} 累计差分不匹配:\n{bad}")
    return out


def main() -> None:
    shanxi = pd.concat([parse_table(*args) for args in SOURCES], ignore_index=True)
    existing = pd.read_csv(REPLACEMENT)
    existing = existing[~existing["province"].eq("山西")].copy()
    out = pd.concat([existing, shanxi], ignore_index=True)
    out.to_csv(REPLACEMENT, index=False)
    print(shanxi.groupby("category").agg(rows=("score", "count"), min_rank=("rank", "min"), max_rank=("rank", "max")).to_string())
    print(f"wrote {REPLACEMENT}")


if __name__ == "__main__":
    main()
