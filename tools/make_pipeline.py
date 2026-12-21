# -*- coding: utf-8 -*-
"""Диаграмма потока «заказ → производство → склад → отгрузка» на бумаге.

Editorial-стиль (VISUAL-SPEC v2): прямоугольники с подписями засечным
шрифтом, тонкие стрелки, ровно **одна** оранжевая стрелка — точка, где
заказ теряется (между продажами и производством), и подпись под ней.

Это схема предметной области, а не график данных: числа не рисуются.

Запуск:
    python tools/make_pipeline.py

Результат:
    assets/pipeline.png
"""
from __future__ import annotations

import os
import sys

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, ROOT)

import theme as th  # noqa: E402

OUT = os.path.join(ROOT, "assets", "pipeline.png")

#: Четыре звена конвейера: (заголовок, подпись, таблицы схемы)
STAGES = [
    ("Заказ", "sales_order · order_line", "продажи"),
    ("Производство", "production_plan · assembly_line", "цех"),
    ("Склад", "finished_unit · material", "склад"),
    ("Отгрузка", "shipment · shipment_line", "логистика"),
]


def build() -> str:
    th.register_fonts()

    fig, ax = plt.subplots(figsize=(12.8, 2.9))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    fig.patch.set_facecolor(th.PAPER)

    # 4 блока + 3 промежутка должны ровно вписаться в ширину 100
    margin = 2.5
    gap = 8.5
    box_w = (100 - 2 * margin - 3 * gap) / 4
    box_h = 34.0
    left = margin
    top = 44.0

    centers = []
    for index, (title, tables, role) in enumerate(STAGES):
        x = left + index * (box_w + gap)
        y = top
        box = FancyBboxPatch(
            (x, y), box_w, box_h,
            boxstyle="round,pad=0,rounding_size=1.0",
            linewidth=1.0, edgecolor=th.RULE_STRONG,
            facecolor=th.PAPER_ALT if index == 0 else th.PAPER,
            zorder=2,
        )
        ax.add_patch(box)
        ax.text(x + box_w / 2, y + box_h - 10.5, title,
                ha="center", va="center", family=th.SERIF,
                fontsize=13.0, fontweight="semibold", color=th.INK)
        ax.text(x + box_w / 2, y + box_h - 19.5, tables,
                ha="center", va="center", family=th.MONO,
                fontsize=6.6, color=th.INK_SOFT)
        ax.text(x + box_w / 2, y + box_h - 27.0, role,
                ha="center", va="center", family=th.SANS,
                fontsize=8.0, color=th.INK_FAINT)
        centers.append((x, y, box_w, box_h))

    # стрелки между блоками; вторая (производство -> склад) — оранжевая:
    # точка, где заказ теряется, когда системы изолированы
    for index in range(len(STAGES) - 1):
        x0 = centers[index][0] + box_w
        x1 = centers[index + 1][0]
        y = top + box_h / 2
        is_lost = index == 1
        arrow = FancyArrowPatch(
            (x0 + 0.8, y), (x1 - 0.8, y),
            arrowstyle="-|>", mutation_scale=10,
            linewidth=1.7 if is_lost else 0.9,
            color=th.ACCENT if is_lost else th.RULE_STRONG,
            shrinkA=0, shrinkB=0, zorder=3,
        )
        ax.add_patch(arrow)

        if is_lost:
            ax.text((x0 + x1) / 2, y + 9.0, "заказ\nтеряется",
                    ha="center", va="bottom", family=th.SANS,
                    fontsize=8.0, fontweight="semibold", color=th.ACCENT,
                    linespacing=1.15)
            ax.text((x0 + x1) / 2, y - 9.0, "нет общей\nбазы",
                    ha="center", va="top", family=th.SANS,
                    fontsize=7.2, color=th.INK_SOFT, linespacing=1.15)

    # нижняя строка: что связывает звенья
    ax.text(2.5, 10.0,
            "общие ключи:  model_id · order_id · unit_id",
            ha="left", va="center", family=th.MONO,
            fontsize=8.0, color=th.INK_SOFT)
    ax.text(97.5, 10.0,
            "одна схема mmm_production · 16 таблиц",
            ha="right", va="center", family=th.MONO,
            fontsize=8.0, color=th.INK_FAINT)

    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    fig.savefig(OUT, dpi=150, facecolor=th.PAPER, bbox_inches=None)
    plt.close(fig)
    return OUT


if __name__ == "__main__":
    path = build()
    from PIL import Image

    size = Image.open(path).size
    print(f"saved {os.path.relpath(path, ROOT)}  {size[0]}x{size[1]}  "
          f"{os.path.getsize(path) // 1024} КБ")
