import csv
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps


IMG_DIR = Path("/Users/sousekilyu/Documents/cli-chat/gaokao_2025_data/images")
OUT = Path("/Users/sousekilyu/Documents/Codex/2026-06-25/new-chat/work/gaokao_rollness_v2/xinjiang_score_points.csv")

COLS = {
    "score": (0, 133),
    "same_score": (134, 266),
    "rank": (267, 399),
}


def horizontal_lines(im):
    arr = np.array(im.convert("L"))
    dark = (arr < 80).mean(axis=1)
    ys = np.where(dark > 0.35)[0]
    groups = []
    if len(ys) == 0:
        return groups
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


def ocr_int(im, box):
    crop = im.crop(box).convert("L")
    crop = ImageOps.expand(crop, border=10, fill=255)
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


def parse_image(filename, category, first_score, has_header):
    im = Image.open(IMG_DIR / filename).convert("RGB")
    lines = horizontal_lines(im)
    rows = []
    for i in range(len(lines) - 1):
        y1, y2 = lines[i], lines[i + 1]
        if has_header and i == 0:
            continue
        if y2 - y1 < 10:
            continue
        score = first_score - len(rows)
        same_img = ocr_int(im, (COLS["same_score"][0], y1 + 2, COLS["same_score"][1], y2 - 2))
        rank_img = ocr_int(im, (COLS["rank"][0], y1 + 2, COLS["rank"][1], y2 - 2))
        if rank_img is None:
            continue
        rows.append({"province": "新疆", "category": category, "score": score, "same_score_img": same_img, "rank_img": rank_img})
    return rows


def build():
    specs = [
        ("新疆_1.jpg", "历史类", 641, True),
        ("新疆_2.png", "历史类", 195, False),
        ("新疆_3.jpg", "物理类", 670, True),
        ("新疆_4.png", "物理类", 224, False),
    ]
    all_rows = []
    for spec in specs:
        all_rows.extend(parse_image(*spec))

    fixed = []
    for category in ["历史类", "物理类"]:
        group = [r for r in all_rows if r["category"] == category]
        group.sort(key=lambda r: r["score"], reverse=True)
        prev_rank = 0
        for r in group:
            rank = r["rank_img"]
            same = rank - prev_rank
            prev_rank = rank
            fixed.append(
                {
                    "province": r["province"],
                    "category": r["category"],
                    "score": f"{r['score']}及以上" if r["score"] in (641, 670) else str(r["score"]),
                    "same_score": same,
                    "rank": rank,
                    "same_score_img": r["same_score_img"],
                    "rank_img": r["rank_img"],
                    "same_diff": "" if r["same_score_img"] is None else same - r["same_score_img"],
                }
            )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["province", "category", "score", "same_score", "rank", "same_score_img", "rank_img", "same_diff"])
        writer.writeheader()
        writer.writerows(fixed)
    print(OUT)
    for category in ["历史类", "物理类"]:
        rows = [r for r in fixed if r["category"] == category]
        bad = [r for r in rows if r["same_score"] < 0]
        same_bad = [r for r in rows if r["same_diff"] not in ("", 0)]
        print(category, len(rows), rows[0], rows[-1], "negative diffs", len(bad), "same OCR mismatches", len(same_bad))
        print("first mismatches", bad[:5])


if __name__ == "__main__":
    build()
