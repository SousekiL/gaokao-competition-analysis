import csv
import re
import subprocess
import tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
from bs4 import BeautifulSoup
from PIL import Image, ImageOps


BASE = Path("/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/work/gaokao_rollness_v2")
PAGES = BASE / "source_pages"
IMAGES = BASE / "source_images"
OUT = BASE / "replacement_score_points.csv"


def horizontal_lines(im):
    arr = np.array(im.convert("L"))
    dark = (arr < 85).mean(axis=1)
    ys = np.where(dark > 0.35)[0]
    if len(ys) == 0:
        return []
    groups = []
    start = prev = int(ys[0])
    for y0 in ys[1:]:
        y = int(y0)
        if y <= prev + 1:
            prev = y
        else:
            groups.append((start, prev))
            start = prev = y
    groups.append((start, prev))
    return [int((a + b) / 2) for a, b in groups]


def ocr_digits_from_path(args):
    image_path, box = args
    im = Image.open(image_path).convert("L")
    return ocr_digits(im, box)


def ocr_digits(im, box):
    crop = im.crop(box).convert("L")
    crop = ImageOps.expand(crop, border=8, fill=255)
    crop = crop.resize((crop.width * 5, crop.height * 5))
    with tempfile.NamedTemporaryFile(suffix=".png") as f:
        crop.save(f.name)
        result = subprocess.run(
            [
                "tesseract",
                f.name,
                "stdout",
                "-l",
                "eng",
                "--psm",
                "7",
                "-c",
                "tessedit_char_whitelist=0123456789",
            ],
            check=False,
            capture_output=True,
            text=True,
        )
    nums = re.findall(r"\d+", result.stdout)
    return int(nums[0]) if nums else None


def image_columns(width):
    if width <= 620:
        return {"score": (0, 150), "rank": (450, width)}
    return {"score": (0, 133), "rank": (267, 399)}


def parse_image_rows(path, province, category):
    im = Image.open(path).convert("RGB")
    cols = image_columns(im.width)
    lines = horizontal_lines(im)
    rows = []
    for i in range(len(lines) - 1):
        y1, y2 = lines[i], lines[i + 1]
        if y2 - y1 < 12:
            continue
        score = ocr_digits(im, (cols["score"][0], y1 + 2, cols["score"][1], y2 - 2))
        rank = ocr_digits(im, (cols["rank"][0], y1 + 2, cols["rank"][1], y2 - 2))
        if score is None or rank is None:
            continue
        if score > 750 or rank <= 0:
            continue
        rows.append({"province": province, "category": category, "score_num": score, "rank": rank})
    return rows


def parse_image_rank_only(filename, province, category, first_score, has_header):
    path = IMAGES / filename
    im = Image.open(path).convert("RGB")
    cols = image_columns(im.width)
    lines = horizontal_lines(im)
    tasks = []
    row_bounds = []
    for i in range(len(lines) - 1):
        y1, y2 = lines[i], lines[i + 1]
        if has_header and i == 0:
            continue
        if y2 - y1 < 12:
            continue
        row_bounds.append((y1, y2))
        tasks.append((str(path), (cols["rank"][0], y1 + 2, cols["rank"][1], y2 - 2)))
    ranks = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        for rank in ex.map(ocr_digits_from_path, tasks, chunksize=24):
            ranks.append(rank)
    rows = []
    for offset, rank in enumerate(ranks):
        if rank is None:
            continue
        score = first_score - offset
        rows.append({"province": province, "category": category, "score_num": score, "rank": rank})
    return rows


def parse_images(specs):
    rows = []
    for province, category, filenames in specs:
        raw = []
        for filename in filenames:
            raw.extend(parse_image_rows(IMAGES / filename, province, category))
        # Keep one row per score. If duplicate OCR rows happen at image joins, keep the larger cumulative rank.
        by_score = {}
        for r in raw:
            by_score[r["score_num"]] = max(by_score.get(r["score_num"], 0), r["rank"])
        scores = sorted(by_score, reverse=True)
        prev = 0
        max_score = max(scores) if scores else None
        for score in scores:
            rank = by_score[score]
            same = rank - prev
            prev = rank
            if same < 0:
                continue
            rows.append(
                {
                    "province": province,
                    "category": category,
                    "score": f"{score}及以上" if score == max_score else str(score),
                    "same_score": same,
                    "rank": rank,
                    "source": "image_ocr",
                }
            )
    return rows


def parse_rank_only_specs(specs):
    rows = []
    for province, category, filename, first_score, has_header in specs:
        rows.extend(parse_image_rank_only(filename, province, category, first_score, has_header))
    fixed = []
    for (province, category), group in pd.DataFrame(rows).groupby(["province", "category"]):
        group = group.drop_duplicates("score_num", keep="last").sort_values("score_num", ascending=False)
        prev = 0
        max_score = int(group["score_num"].max())
        for _, r in group.iterrows():
            score = int(r["score_num"])
            rank = int(r["rank"])
            same = rank - prev
            prev = rank
            if same < 0:
                continue
            fixed.append(
                {
                    "province": province,
                    "category": category,
                    "score": f"{score}及以上" if score == max_score else str(score),
                    "same_score": same,
                    "rank": rank,
                    "source": "image_ocr_rank",
                }
            )
    return fixed


def parse_dxsbb(path, province, category):
    soup = BeautifulSoup(path.read_text(errors="ignore"), "html.parser")
    table = soup.find("table")
    rows = []
    for tr in table.find_all("tr")[1:]:
        cells = [c.get_text("", strip=True) for c in tr.find_all(["td", "th"])]
        # Dxsbb often lays out two score/count/rank blocks in one table row:
        # 分数 本分人数 累计人数 [blank] 分数 本分人数 累计人数.
        # Parse both blocks so the lower-score right half is not dropped.
        for start in (0, 4):
            if len(cells) < start + 3:
                continue
            nums_score = re.findall(r"\d+", cells[start])
            nums_same = re.findall(r"\d+", cells[start + 1])
            nums_rank = re.findall(r"\d+", cells[start + 2])
            if not (nums_score and nums_same and nums_rank):
                continue
            score_num = int(nums_score[0])
            score = f"{score_num}及以上" if "以上" in cells[start] else str(score_num)
            rows.append(
                {
                    "province": province,
                    "category": category,
                    "score": score,
                    "same_score": int(nums_same[0]),
                    "rank": int(nums_rank[0]),
                    "source": "html_table",
                }
            )
    return rows


def apply_manual_overrides(rows):
    overrides = [
        {"province": "云南", "category": "历史类", "score": "655及以上", "same_score": 51, "rank": 51, "source": "image_manual_check"},
        {"province": "云南", "category": "物理类", "score": "683及以上", "same_score": 52, "rank": 52, "source": "image_manual_check"},
        {"province": "湖北", "category": "历史类", "score": "669", "same_score": 5, "rank": 27, "source": "image_manual_check"},
        {"province": "湖北", "category": "历史类", "score": "585", "same_score": 161, "rank": 5552, "source": "image_manual_check"},
        {"province": "湖北", "category": "历史类", "score": "584", "same_score": 194, "rank": 5746, "source": "image_manual_check"},
        {"province": "贵州", "category": "历史类", "score": "356", "same_score": 245, "rank": 77397, "source": "image_manual_check"},
        {"province": "贵州", "category": "物理类", "score": "470", "same_score": 938, "rank": 77497, "source": "image_manual_check"},
    ]
    key = lambda r: (r["province"], r["category"], int(re.findall(r"\d+", str(r["score"]))[0]))
    by_key = {key(r): r for r in rows}
    for r in overrides:
        by_key[key(r)] = r
    return list(by_key.values())


def fill_zero_score_rows(rows):
    out = []
    df = pd.DataFrame(rows)
    for (province, category), g in df.groupby(["province", "category"]):
        g = g.copy()
        g["score_num"] = g["score"].astype(str).str.extract(r"(\d+)").astype(int)
        by_score = {int(r["score_num"]): r for _, r in g.iterrows()}
        prev_rank = 0
        max_score = int(g["score_num"].max())
        min_score = int(g["score_num"].min())
        for score in range(max_score, min_score - 1, -1):
            if score in by_score:
                r = dict(by_score[score])
                r["same_score"] = int(r["rank"]) - prev_rank
                prev_rank = int(r["rank"])
                r["score"] = f"{score}及以上" if score == max_score and "以上" in str(r["score"]) else str(score)
                out.append({k: r[k] for k in ["province", "category", "score", "same_score", "rank", "source"]})
            else:
                out.append(
                    {
                        "province": province,
                        "category": category,
                        "score": str(score),
                        "same_score": 0,
                        "rank": prev_rank,
                        "source": "filled_zero",
                    }
                )
    return out


def validate(rows):
    df = pd.DataFrame(rows)
    print(df.groupby(["province", "category"]).agg(rows=("score", "size"), n_total=("rank", "max"), min_rank=("rank", "min")).to_string())
    for (province, category), g in df.groupby(["province", "category"]):
        g = g.copy()
        g["score_num"] = g["score"].astype(str).str.extract(r"(\d+)").astype(int)
        g = g.sort_values("score_num", ascending=False)
        rank = g["rank"].to_numpy()
        same = g["same_score"].to_numpy()
        ok = np.isclose(np.diff(rank), same[1:], atol=1e-6).mean() if len(g) > 1 else 1
        print(province, category, "diff_match", round(float(ok), 4), "score", int(g["score_num"].max()), int(g["score_num"].min()))


def main():
    rank_only_specs = [
        ("云南", "历史类", "yunnan_history.png", 655, True),
        ("云南", "物理类", "yunnan_physics.png", 683, True),
        ("湖北", "历史类", "hubei_history_1.png", 674, True),
        ("湖北", "历史类", "hubei_history_2.png", 375, False),
        ("湖北", "物理类", "hubei_physics_1.png", 692, True),
        ("湖北", "物理类", "hubei_physics_2.png", 393, False),
        ("贵州", "历史类", "guizhou_history.png", 668, True),
        ("贵州", "物理类", "guizhou_physics.png", 683, True),
    ]
    rows = []
    rows.extend(parse_rank_only_specs(rank_only_specs))
    rows.extend(parse_dxsbb(PAGES / "jiangxi_history.html", "江西", "历史类"))
    rows.extend(parse_dxsbb(PAGES / "jiangxi_physics.html", "江西", "物理类"))
    rows = fill_zero_score_rows(apply_manual_overrides(rows))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["province", "category", "score", "same_score", "rank", "source"])
        writer.writeheader()
        writer.writerows(rows)
    print(OUT)
    validate(rows)


if __name__ == "__main__":
    main()
