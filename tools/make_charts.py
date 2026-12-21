# -*- coding: utf-8 -*-
"""Построение графиков для README из зафиксированных результатов запросов.

Графики рисуются по реальным значениям из tools/recorded_results.json —
это тот же вывод, что лежит в examples/. Ничего не выдумывается: скрипт
не содержит ни одной цифры, кроме палитры и размеров.

Запуск:
    python tools/make_charts.py

Результат:
    assets/charts/*.png

Шрифты (Inter, JetBrains Mono) скачиваются при первом запуске в fonts/
(папка в .gitignore). Если скачивание невозможно, используются системные
шрифты — вид графиков меняется, данные нет.
"""
from __future__ import annotations

import json
import os
import urllib.request
from typing import Any, Dict, List

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
DATA = os.path.join(HERE, "recorded_results.json")
FONT_DIR = os.path.join(ROOT, "fonts")
OUT_DIR = os.path.join(ROOT, "assets", "charts")

# палитра STYLE-SPEC
INK = "#0B1220"
SURFACE = "#131C2E"
LINE = "#22304D"
ACCENT = "#6366F1"
ACCENT2 = "#22D3EE"
OK = "#34D399"
WARN = "#FBBF24"
TEXT = "#E6EDF7"
MUTED = "#8FA3BF"

FONT_SANS = "DejaVu Sans"
FONT_MONO = "DejaVu Sans Mono"

FONT_FILES = {
    "Inter": (
        "https://github.com/google/fonts/raw/main/ofl/inter/Inter%5Bopsz,wght%5D.ttf",
        "Inter.ttf",
    ),
    "JetBrainsMono": (
        "https://github.com/JetBrains/JetBrainsMono/raw/master/fonts/ttf/"
        "JetBrainsMono-Regular.ttf",
        "JetBrainsMono-Regular.ttf",
    ),
}

INTER_WEIGHTS = {400: ("Inter-Regular.ttf", "Regular"),
                 500: ("Inter-Medium.ttf", "Medium"),
                 600: ("Inter-SemiBold.ttf", "SemiBold"),
                 700: ("Inter-Bold.ttf", "Bold")}


def _existing_fonts() -> List[str]:
    folder = FONT_DIR
    found = []
    for filename, _style in INTER_WEIGHTS.values():
        candidate = os.path.join(folder, filename)
        if os.path.exists(candidate):
            found.append(candidate)
    mono = os.path.join(folder, "JetBrainsMono-Regular.ttf")
    if os.path.exists(mono):
        found.append(mono)
    return found


def expand_variable_inter(path: str) -> None:
    """Inter поставляется вариативным шрифтом, а matplotlib берёт только
    статические файлы. Режем переменный шрифт на статические начертания
    (wght 400/500/600/700) и сводим их в одно семейство Inter, иначе
    bold-заголовки падают в regular."""
    try:
        from fontTools.ttLib import TTFont
        from fontTools.varLib.instancer import instantiateVariableFont
    except ImportError:  # pragma: no cover - без fontTools остаёмся на regular
        return
    folder = os.path.dirname(path)
    for weight, (filename, style) in INTER_WEIGHTS.items():
        target = os.path.join(folder, filename)
        if os.path.exists(target):
            continue
        instance = instantiateVariableFont(TTFont(path), {"wght": weight, "opsz": 20})
        instance["OS/2"].usWeightClass = weight
        instance["OS/2"].fsSelection = (
            (instance["OS/2"].fsSelection & ~0x41) | (0x20 if weight == 700 else 0x40)
        )
        instance["head"].macStyle = 1 if weight == 700 else 0
        for name_id, value in ((1, "Inter"), (2, style), (4, f"Inter {style}"),
                               (6, f"Inter-{style}"), (16, "Inter"), (17, style)):
            instance["name"].setName(value, name_id, 3, 1, 0x409)
        instance.save(target)


def setup_fonts() -> None:
    global FONT_SANS, FONT_MONO
    os.makedirs(FONT_DIR, exist_ok=True)
    for name, (url, filename) in FONT_FILES.items():
        path = os.path.join(FONT_DIR, filename)
        if not os.path.exists(path):
            try:
                urllib.request.urlretrieve(url, path)
            except Exception as exc:  # pragma: no cover - зависит от сети
                print(f"  ! {name}: не скачан ({exc}) — будет системный шрифт")
                continue
        if name == "Inter":
            expand_variable_inter(path)
        for static in _existing_fonts():
            font_manager.fontManager.addfont(static)

    available = {f.name for f in font_manager.fontManager.ttflist}
    if "Inter" in available:
        FONT_SANS = "Inter"
    if "JetBrains Mono" in available:
        FONT_MONO = "JetBrains Mono"

    plt.rcParams.update(
        {
            "font.family": FONT_SANS,
            "figure.facecolor": INK,
            "axes.facecolor": INK,
            "savefig.facecolor": INK,
            "text.color": TEXT,
            "axes.labelcolor": MUTED,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "axes.edgecolor": LINE,
            "grid.color": LINE,
            "grid.linewidth": 0.8,
            "axes.linewidth": 1.0,
            "font.size": 12,
        }
    )


def style_axes(ax, title: str, subtitle: str = "") -> None:
    ax.set_title(title, color=TEXT, fontsize=16, fontweight="bold", loc="left", pad=22)
    if subtitle:
        ax.text(
            0.0, 1.02, subtitle, transform=ax.transAxes, color=MUTED, fontsize=11
        )
    ax.grid(axis="y", alpha=0.55)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color(LINE)
    ax.spines["bottom"].set_color(LINE)


def save(fig, name: str) -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, name)
    fig.savefig(path, dpi=160, bbox_inches="tight", pad_inches=0.35)
    plt.close(fig)
    print(f"saved {os.path.relpath(path, ROOT)}")


# ---------------------------------------------------------------------
# графики
# ---------------------------------------------------------------------

def chart_ready_stock(query: Dict[str, Any]) -> None:
    rows = query["rows"]
    names = [r[1] for r in rows]
    values = [int(r[2]) for r in rows]
    colors = [WARN if v == 0 else ACCENT2 for v in values]

    fig, ax = plt.subplots(figsize=(10, 4.6))
    positions = list(range(len(names)))
    bars = ax.bar(positions, values, color=colors, width=0.56)
    for bar, value, name in zip(bars, values, names):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + 0.12,
            f"{value}",
            ha="center",
            color=TEXT,
            fontsize=12,
            fontweight="bold",
        )
    ax.set_xticks(positions)
    ax.set_xticklabels(
        [f"{code}\n{name}" for code, name in zip([r[0] for r in rows], names)],
        fontsize=8.5,
    )
    style_axes(
        ax,
        "Остатки готовой продукции по моделям",
        "Запрос 2 · у модели 006 складских записей нет, поэтому остаток 0",
    )
    ax.set_ylabel("изделий на складе")
    ax.set_ylim(0, max(values) * 1.28)
    save(fig, "01_остатки_готовой_продукции.png")


def chart_materials(query: Dict[str, Any]) -> None:
    rows = query["rows"]
    labels = [f"{r[0]} {r[1]}" for r in rows]
    values = [float(r[2]) for r in rows]
    units = [r[3] for r in rows]

    fig, ax = plt.subplots(figsize=(9, 4.8))
    positions = range(len(labels))
    bars = ax.barh(list(positions), values, color=ACCENT, height=0.62)
    for bar, value, unit in zip(bars, values, units):
        ax.text(
            bar.get_width() + 2.5,
            bar.get_y() + bar.get_height() / 2,
            f"{value:g} {unit}",
            va="center",
            color=TEXT,
            fontsize=11,
        )
    ax.set_yticks(list(positions))
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    style_axes(
        ax,
        "Остатки сырья и материалов",
        "Запрос 1 · остаток в собственной единице измерения каждого материала",
    )
    ax.set_xlabel("остаток")
    ax.grid(axis="x", alpha=0.55)
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, max(values) * 1.28)
    save(fig, "02_остатки_материалов.png")


def chart_shipment_dynamics(query: Dict[str, Any]) -> None:
    rows = query["rows"]
    stages = []
    for row in rows:
        model, name, ordered, date, number, shipped, total, remaining = row
        if number:
            stages.append((f"{model} {name}\nпартия №{number}", int(ordered), int(total), int(remaining)))
        else:
            stages.append((f"{model} {name}\nбез отгрузки", int(ordered), int(total), int(remaining)))

    labels = [s[0] for s in stages]
    ordered = [s[1] for s in stages]
    shipped = [s[2] for s in stages]
    remaining = [s[3] for s in stages]

    x = range(len(labels))
    width = 0.26
    fig, ax = plt.subplots(figsize=(9, 4.8))

    b1 = ax.bar([i - width for i in x], ordered, width, label="заказано", color=ACCENT)
    b2 = ax.bar(list(x), shipped, width, label="отгружено нарастающим итогом", color=OK)
    b3 = ax.bar([i + width for i in x], remaining, width, label="осталось к отгрузке", color=WARN)

    for bars in (b1, b2, b3):
        for bar in bars:
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.2,
                str(int(bar.get_height())),
                ha="center",
                color=TEXT,
                fontsize=10,
                fontweight="bold",
            )

    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=10)
    style_axes(
        ax,
        "Динамика частичной отгрузки по заказу №1",
        "Запрос 5 · остаток по позиции 001 менялся 6 → 2, позиция 002 не отгружена",
    )
    ax.set_ylabel("изделий")
    ax.set_ylim(0, max(ordered) * 1.35)
    legend = ax.legend(frameon=False, loc="upper right", fontsize=10)
    for text in legend.get_texts():
        text.set_color(MUTED)
    save(fig, "03_динамика_частичной_отгрузки.png")


def chart_production_plan(query: Dict[str, Any]) -> None:
    rows = query["rows"]
    labels = [f"{r[0]} {r[1]}" for r in rows]
    totals = [int(r[2]) for r in rows]
    maxima = [int(r[3]) for r in rows]

    x = range(len(labels))
    width = 0.34
    fig, ax = plt.subplots(figsize=(9, 4.6))

    b1 = ax.bar([i - width / 2 for i in x], totals, width, label="всего за период", color=ACCENT)
    b2 = ax.bar([i + width / 2 for i in x], maxima, width, label="максимум за день", color=ACCENT2)

    for bars in (b1, b2):
        for bar in bars:
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.6,
                str(int(bar.get_height())),
                ha="center",
                color=TEXT,
                fontsize=12,
                fontweight="bold",
            )

    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=11)
    style_axes(
        ax,
        "План выпуска за период 04.03–08.03.2024",
        "Запрос 4 · по модели 001 максимум 12 достигнут в две даты: 04.03 и 08.03",
    )
    ax.set_ylabel("изделий")
    ax.set_ylim(0, max(totals) * 1.28)
    legend = ax.legend(frameon=False, loc="upper right", fontsize=10)
    for text in legend.get_texts():
        text.set_color(MUTED)
    save(fig, "04_план_выпуска.png")


def main() -> int:
    setup_fonts()
    print(f"шрифты: {FONT_SANS} / {FONT_MONO}")

    with open(DATA, encoding="utf-8") as f:
        data = json.load(f)
    queries = {query["id"]: query for query in data["queries"]}

    chart_ready_stock(queries["query2"])
    chart_materials(queries["query1"])
    chart_shipment_dynamics(queries["query5"])
    chart_production_plan(queries["query4_full"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
