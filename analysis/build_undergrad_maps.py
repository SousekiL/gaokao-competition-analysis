from __future__ import annotations

import json
import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs" / "gaokao_rollness_undergrad_only"
os.environ.setdefault("MPLCONFIGDIR", str(OUT / "_matplotlib_cache"))

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import PatchCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Polygon


FIG = OUT / "figures_mobile"
MAP_PATH = ROOT / "work" / "gaokao_rollness_v2" / "source_maps" / "china_provinces_full.json"
METRIC_PATH = OUT / "dimension_metrics_undergrad_only.csv"

BG = "#f7f2e9"
INK = "#273036"
MUTED = "#6f787d"
MISSING = "#eee9df"
EDGE = "#30383d"
HISTORY = "#cf4d72"
PHYSICS = "#2f7897"

mpl.rcParams["font.family"] = "sans-serif"
mpl.rcParams["font.sans-serif"] = [
    "Source Han Sans",
    "Arial Unicode MS",
    "Hiragino Sans GB",
    "Heiti TC",
    "DejaVu Sans",
]
mpl.rcParams["axes.unicode_minus"] = False


def norm_province(name: str) -> str:
    for old in ["特别行政区", "壮族自治区", "回族自治区", "维吾尔自治区", "自治区"]:
        name = name.replace(old, "")
    for old in ["省", "市"]:
        name = name.replace(old, "")
    return name


def albers_project(lon: float, lat: float) -> tuple[float, float]:
    """A China-area Albers-like conic projection in pure Python."""
    lon0 = math.radians(105.0)
    lat0 = math.radians(0.0)
    lat1 = math.radians(25.0)
    lat2 = math.radians(47.0)
    lam = math.radians(lon)
    phi = math.radians(lat)
    n = 0.5 * (math.sin(lat1) + math.sin(lat2))
    c = math.cos(lat1) ** 2 + 2 * n * math.sin(lat1)
    rho = math.sqrt(max(0.0, c - 2 * n * math.sin(phi))) / n
    rho0 = math.sqrt(max(0.0, c - 2 * n * math.sin(lat0))) / n
    theta = n * (lam - lon0)
    return rho * math.sin(theta), rho0 - rho * math.cos(theta)


def iter_polygons(geometry: dict):
    typ = geometry["type"]
    coords = geometry["coordinates"]
    if typ == "Polygon":
        yield coords
    elif typ == "MultiPolygon":
        yield from coords


def project_ring(ring):
    return np.array([albers_project(float(x), float(y)) for x, y in ring], dtype=float)


def build_values(df: pd.DataFrame, category: str, metric: str) -> dict[str, float]:
    values: dict[str, float] = {}
    common = df[df["category"].eq("普通类")]
    for _, row in common.iterrows():
        if pd.notna(row[metric]):
            values[row["province"]] = float(row[metric])
    chosen = df[df["category"].eq(category)]
    for _, row in chosen.iterrows():
        if pd.notna(row[metric]):
            values[row["province"]] = float(row[metric])
    return values


def make_cmap(base: str, name: str) -> LinearSegmentedColormap:
    return LinearSegmentedColormap.from_list(name, ["#fff8ef", base])


def add_map_layer(ax, features, values, cmap, norm, inset: bool = False):
    patches = []
    colors = []
    line_patches = []
    for ft in features:
        props = ft.get("properties", {})
        raw_name = props.get("name", "")
        is_jd = props.get("adchar") == "JD"
        province = norm_province(raw_name) if raw_name else ""

        for poly in iter_polygons(ft["geometry"]):
            outer = project_ring(poly[0])
            if len(outer) < 3:
                continue
            patch = Polygon(outer, closed=True)
            if is_jd:
                line_patches.append(patch)
                continue
            patches.append(patch)
            if province in values:
                colors.append(cmap(norm(values[province])))
            else:
                colors.append(MISSING)

    pc = PatchCollection(
        patches,
        facecolor=colors,
        edgecolor=EDGE,
        linewidth=0.72 if not inset else 0.35,
        zorder=2,
    )
    ax.add_collection(pc)
    if line_patches:
        jd = PatchCollection(
            line_patches,
            facecolor="none",
            edgecolor=EDGE,
            linewidth=0.60 if not inset else 0.35,
            zorder=4,
        )
        ax.add_collection(jd)


def set_extent(ax, features, inset: bool = False):
    xs, ys = [], []
    for ft in features:
        if ft.get("properties", {}).get("adchar") == "JD":
            continue
        for poly in iter_polygons(ft["geometry"]):
            for lon, lat in poly[0]:
                if not inset and lat < 17:
                    continue
                if inset and not (103 <= lon <= 126 and 2 <= lat <= 26):
                    continue
                x, y = albers_project(float(lon), float(lat))
                xs.append(x)
                ys.append(y)
    if not xs:
        return
    pad_x = (max(xs) - min(xs)) * (0.035 if not inset else 0.04)
    pad_y = (max(ys) - min(ys)) * (0.035 if not inset else 0.04)
    ax.set_xlim(min(xs) - pad_x, max(xs) + pad_x)
    ax.set_ylim(min(ys) - pad_y, max(ys) + pad_y)
    ax.set_aspect("equal")
    ax.axis("off")


def draw_map(
    *,
    features,
    df: pd.DataFrame,
    category: str,
    metric: str,
    title: str,
    subtitle: str,
    output: Path,
    base_color: str,
    unit: str,
):
    values = build_values(df, category, metric)
    vals = np.array(list(values.values()), dtype=float)
    lo, hi = np.nanpercentile(vals, [5, 95]) if len(vals) else (0.0, 1.0)
    if math.isclose(float(lo), float(hi)):
        lo, hi = float(np.nanmin(vals)), float(np.nanmax(vals))
    norm = Normalize(vmin=float(lo), vmax=float(hi), clip=True)
    cmap = make_cmap(base_color, f"{category}_{metric}")

    fig = plt.figure(figsize=(10.8, 9.6), dpi=220)
    fig.patch.set_facecolor(BG)
    ax = fig.add_axes([0.04, 0.19, 0.92, 0.61])
    ax.set_facecolor(BG)
    add_map_layer(ax, features, values, cmap, norm)
    set_extent(ax, features)

    fig.text(0.08, 0.94, title, fontsize=26, fontweight="bold", color=INK)
    fig.text(0.08, 0.907, subtitle, fontsize=13.5, color=MUTED)
    fig.text(
        0.08,
        0.052,
        "说明：普通/综合省份在历史组、物理组图中共用综合值；浅灰为无可用本科线以上样本。",
        fontsize=11.5,
        color=MUTED,
    )
    fig.text(
        0.08,
        0.031,
        "边界底图：DataV 省级 GeoJSON；公开传播建议替换为审图标准底图。",
        fontsize=10.5,
        color="#8a8177",
    )

    sm = mpl.cm.ScalarMappable(norm=norm, cmap=cmap)
    cax = fig.add_axes([0.20, 0.105, 0.60, 0.018])
    cbar = fig.colorbar(sm, cax=cax, orientation="horizontal")
    cbar.outline.set_visible(False)
    cbar.ax.tick_params(labelsize=10, colors=MUTED, length=0)
    fig.text(0.815, 0.103, unit, fontsize=10.5, color=MUTED, va="center")

    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, facecolor=BG, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)


def main():
    with MAP_PATH.open("r", encoding="utf-8") as f:
        features = json.load(f)["features"]
    df = pd.read_csv(METRIC_PATH)

    jobs = [
        (
            "历史类",
            "top100_avg_per_mille_passed_per_point",
            "本科线上一分分差影响率｜历史组",
            "本科线以上全体样本：平均提高 1 分可超过的人数占比",
            FIG / "21_mobile_map_point_gain_history.png",
            HISTORY,
            "千分比",
        ),
        (
            "物理类",
            "top100_avg_per_mille_passed_per_point",
            "本科线上一分分差影响率｜物理组",
            "本科线以上全体样本：平均提高 1 分可超过的人数占比",
            FIG / "22_mobile_map_point_gain_physics.png",
            PHYSICS,
            "千分比",
        ),
        (
            "历史类",
            "beta_mean",
            "Beta右移程度｜历史组",
            "本科线映射为 0、最高分映射为 1；数值越高表示线上分布越靠高分端",
            FIG / "23_mobile_map_beta_right_shift_history.png",
            HISTORY,
            "Beta mean",
        ),
        (
            "物理类",
            "beta_mean",
            "Beta右移程度｜物理组",
            "本科线映射为 0、最高分映射为 1；数值越高表示线上分布越靠高分端",
            FIG / "24_mobile_map_beta_right_shift_physics.png",
            PHYSICS,
            "Beta mean",
        ),
    ]
    for category, metric, title, subtitle, output, color, unit in jobs:
        draw_map(
            features=features,
            df=df,
            category=category,
            metric=metric,
            title=title,
            subtitle=subtitle,
            output=output,
            base_color=color,
            unit=unit,
        )
        print(output)


if __name__ == "__main__":
    main()
