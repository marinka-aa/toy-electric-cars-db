# -*- coding: utf-8 -*-
"""OG-баннер репозитория в editorial-стиле (VISUAL-SPEC v2, §8).

Ровно 1280×640, бумажный фон #F7F3EA, слева — заголовок засечным
шрифтом и подзаголовок моноширинным, справа — фрагмент ER-диаграммы
из model.json (не абстрактное свечение). < 1 МБ.

Запуск:
    python tools/make_og_banner.py

Результат:
    assets/og-banner.png
"""
from __future__ import annotations

import json
import os
import sys

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, ROOT)

import theme as th  # noqa: E402

MODEL_PATH = os.path.join(ROOT, "model.json")
OUT = os.path.join(ROOT, "assets", "og-banner.png")

W, H = 12.8, 6.4  # дюймы при dpi=100 → ровно 1280×640


def draw_mini_table(ax, x: float, y: float, title: str,
                    columns: list[str], keys: list[str]) -> None:
    """Мини-таблица ER-фрагмента: заголовок засечным, столбцы гротеском."""
    w = 2.25
    line_h = 0.30
    header_h = 0.42
    h = header_h + len(columns) * line_h + 0.12

    ax.add_patch(FancyBboxPatch(
        (x, y - h), w, h, boxstyle="round,pad=0,rounding_size=0.04",
        linewidth=0.9, edgecolor=th.RULE_STRONG, facecolor=th.PAPER, zorder=2,
    ))
    ax.add_patch(FancyBboxPatch(
        (x, y - header_h), w, header_h,
        boxstyle="round,pad=0,rounding_size=0.04",
        linewidth=0, facecolor=th.PAPER_ALT, zorder=3,
    ))
    ax.plot([x, x + w], [y - header_h, y - header_h],
            color=th.RULE, linewidth=0.7, zorder=4)
    ax.text(x + 0.10, y - header_h / 2, title, ha="left", va="center",
            family=th.SERIF, fontsize=8.6, fontweight="semibold",
            color=th.INK, zorder=5)

    for i, (col, key) in enumerate(zip(columns, keys)):
        cy = y - header_h - 0.09 - line_h / 2 - i * line_h
        ax.text(x + 0.10, cy, col, ha="left", va="center",
                family=th.SANS, fontsize=5.9,
                color=th.INK if key else th.INK_SOFT,
                fontweight="semibold" if key else "normal", zorder=5)
        if key:
            color = th.ACCENT if "PK" in key else th.BLUE
            ax.text(x + w - 0.08, cy, key, ha="right", va="center",
                    family=th.MONO, fontsize=5.2, color=color,
                    fontweight="bold", zorder=5)


def build() -> str:
    th.register_fonts()

    with open(MODEL_PATH, encoding="utf-8") as f:
        model = json.load(f)
    tables = model["tables"]

    fig = plt.figure(figsize=(W, H), dpi=100)
    fig.patch.set_facecolor(th.PAPER)

    # ---- правая половина: фрагмент ER-диаграммы --------------------
    ax = fig.add_axes([0.50, 0.04, 0.49, 0.92])
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.axis("off")
    ax.set_facecolor(th.PAPER)

    def cols(name: str):
        t = tables[name]
        return [c["name"] for c in t["columns"]], [c["key"] for c in t["columns"]]

    # sales_order -> order_line -> shipment_line <- shipment
    c1, k1 = cols("sales_order")
    c2, k2 = cols("order_line")
    c3, k3 = cols("shipment_line")
    c4, k4 = cols("shipment")

    draw_mini_table(ax, 0.25, 9.6, "sales_order", c1, k1)
    draw_mini_table(ax, 3.55, 9.6, "order_line", c2, k2)
    draw_mini_table(ax, 3.55, 5.4, "shipment_line", c3, k3)
    draw_mini_table(ax, 6.85, 5.4, "shipment", c4, k4)

    # связи: RULE_STRONG 1 pt, без стрелок
    ax.plot([2.50, 3.55], [9.2, 9.2], color=th.RULE_STRONG, lw=1.0, zorder=1)
    ax.plot([4.675, 4.675], [8.5, 5.4], color=th.RULE_STRONG, lw=1.0, zorder=1)
    ax.plot([5.80, 6.85], [4.9, 4.9], color=th.RULE_STRONG, lw=1.0, zorder=1)
    # sales_order -> shipment: обходной путь снизу
    ax.plot([2.50, 2.50, 7.97, 7.97], [8.2, 1.3, 1.3, 2.4],
            color=th.RULE_STRONG, lw=1.0, ls=(0, (3, 3)), zorder=1)

    # подписи кардинальности у концов
    for tx, ty, label in (
        (2.62, 9.55, "1"), (3.40, 9.55, "0..N"),
        (4.80, 8.25, "1"), (4.80, 5.65, "0..N"),
        (5.92, 5.15, "0..N"), (6.72, 5.15, "1"),
        (2.62, 8.05, "1"), (7.85, 2.72, "0..N"),
    ):
        ax.text(tx, ty, label, family=th.MONO, fontsize=6.0,
                color=th.INK_SOFT, ha="left", va="center", zorder=8,
                bbox=dict(boxstyle="round,pad=0.12", facecolor=th.PAPER,
                          edgecolor="none"))

    # ---- левая половина: текст ------------------------------------
    fig.text(0.055, 0.80, "ПРОЕКТИРОВАНИЕ БАЗЫ ДАННЫХ",
             color=th.ACCENT, fontsize=9.5, family=th.SANS, fontweight="bold")
    fig.text(0.052, 0.56, "Mighty-Mite\nMotors",
             color=th.INK, fontsize=30, family=th.SERIF, fontweight="bold",
             linespacing=1.05, va="center")
    fig.text(0.055, 0.40, "16 таблиц · 68 столбцов · 6 запросов",
             color=th.INK_SOFT, fontsize=11.5, family=th.MONO)
    fig.text(0.055, 0.345, "PostgreSQL 16 · схема mmm_production",
             color=th.INK_FAINT, fontsize=10, family=th.MONO)

    fig.add_artist(plt.Line2D([0.055, 0.30], [0.29, 0.29],
                              color=th.ACCENT, lw=2.2, transform=fig.transFigure))

    fig.text(0.055, 0.16, "MARINA ALEXANDROVA",
             color=th.INK, fontsize=8.5, family=th.MONO)
    fig.text(0.055, 0.11, "DATA / ANALYTICS",
             color=th.INK_FAINT, fontsize=8.5, family=th.MONO)

    # Ровно 1280×640: отключаем tight-обрезку на время сохранения.
    previous = plt.rcParams["savefig.bbox"]
    plt.rcParams["savefig.bbox"] = None
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    fig.savefig(OUT, dpi=100, facecolor=th.PAPER)
    plt.rcParams["savefig.bbox"] = previous
    plt.close(fig)
    return OUT


if __name__ == "__main__":
    path = build()
    from PIL import Image

    size = Image.open(path).size
    print(f"saved {os.path.relpath(path, ROOT)}  {size[0]}x{size[1]}  "
          f"{os.path.getsize(path) // 1024} КБ")
