# -*- coding: utf-8 -*-
"""Графики для README и отчёта — в editorial-стиле (VISUAL-SPEC v2).

Графики строятся по реальным значениям из tools/recorded_results.json —
это тот же вывод, что лежит в examples/. Ни одной цифры, кроме палитры
и размеров, в скрипте нет.

Стиль задаёт theme.py в корне репозитория: бумага #F7F3EA, заголовок
Source Serif 4 слева, подзаголовок Inter серым, сетка только по Y,
подпись «источник» моноширинным внизу слева.

Смысл цвета:
  * «заказано»      — графит (INK_SOFT)  — контекст;
  * «отгружено»     — зелёный (GREEN)     — сделано;
  * «осталось»      — оранжевый (ACCENT)  — требует внимания;
  * «нет остатка»   — оранжевый (ACCENT)  — главный вывод.

Запуск:
    python tools/make_charts.py

Результат:
    assets/charts/*.png
"""
from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, ROOT)

import theme as th  # noqa: E402

DATA = os.path.join(HERE, "recorded_results.json")
OUT_DIR = os.path.join(ROOT, "assets", "charts")

SOURCE = "источник: examples/ — вывод запросов, PostgreSQL 16"


def save(fig, name: str) -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, name)
    fig.savefig(path, dpi=150, bbox_inches="tight", pad_inches=0.30,
                facecolor=th.PAPER)
    plt.close(fig)
    print(f"saved {os.path.relpath(path, ROOT)}")


def _bar_label(ax, x, y, text: str, *, size: float = 10) -> None:
    """Значение над столбцом: Inter полужирным, INK."""
    th.annotate(ax, x, y, text, color=th.INK, size=size, weight="bold")


def _wrap_name(name: str, width: int = 14) -> str:
    """Перенос длинного названия модели на две строки для подписи оси."""
    if len(name) <= width:
        return name
    words = name.split()
    lines, current = [], ""
    for word in words:
        if current and len(current) + 1 + len(word) > width:
            lines.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        lines.append(current)
    return "\n".join(lines)


# ---------------------------------------------------------------------
# графики
# ---------------------------------------------------------------------

def chart_ready_stock(query: Dict[str, Any]) -> None:
    """Запрос 2: остатки готовой продукции; модель 006 — ноль, оранжевая."""
    rows = query["rows"]
    codes = [r[0] for r in rows]
    names = [r[1] for r in rows]
    values = [int(r[2]) for r in rows]

    fig, ax = plt.subplots(figsize=(9.6, 4.5))
    positions = list(range(len(names)))

    # Оранжевый — только там, где остаток нулевой: это главный вывод.
    colors = [th.ACCENT if v == 0 else th.INK_SOFT for v in values]
    bars = ax.bar(positions, values, color=colors, width=0.52, zorder=3)

    for bar, value in zip(bars, values):
        if value == 0:
            # нулевой столбец не виден — рисуем короткую оранжевую метку
            ax.bar(bar.get_x() + bar.get_width() / 2, 0.10, width=0.52,
                   color=th.ACCENT, zorder=4)
        _bar_label(ax, bar.get_x() + bar.get_width() / 2,
                   value + (0.16 if value == 0 else 0.0), str(value),
                   size=11 if value == 0 else 10)

    ax.set_xticks(positions)
    ax.set_xticklabels(
        [f"{code}\n{_wrap_name(name)}" for code, name in zip(codes, names)],
        fontsize=8.8, color=th.INK_SOFT, linespacing=1.25,
    )

    th.style_axes(
        ax,
        "Остатки готовой продукции по моделям",
        "запрос 2 · модель 006 «Порше» без складских записей — остаток 0",
        SOURCE,
    )
    ax.set_ylabel("изделий на складе")
    ax.set_ylim(0, max(values) * 1.34)
    ax.set_yticks(range(0, max(values) + 2))
    save(fig, "01_остатки_готовой_продукции.png")


def chart_materials(query: Dict[str, Any]) -> None:
    """Запрос 1: остатки сырья; горизонтальные столбцы, единицы измерения."""
    rows = query["rows"]
    labels = [f"{r[0]}  {r[1]}" for r in rows]
    values = [float(r[2]) for r in rows]
    units = [r[3] for r in rows]

    fig, ax = plt.subplots(figsize=(9.2, 4.6))
    positions = list(range(len(labels)))
    bars = ax.barh(positions, values, color=th.INK_SOFT, height=0.56, zorder=3)
    for bar, value, unit in zip(bars, values, units):
        ax.text(
            bar.get_width() + max(values) * 0.015,
            bar.get_y() + bar.get_height() / 2,
            f"{value:g} {unit}",
            va="center", ha="left",
            color=th.INK, fontsize=9.5, fontweight="semibold", family=th.SANS,
        )

    ax.set_yticks(positions)
    ax.set_yticklabels(labels, fontsize=9.5, color=th.INK_SOFT)
    ax.invert_yaxis()
    ax.set_xlim(0, max(values) * 1.24)
    th.style_axes(
        ax,
        "Остатки сырья и материалов",
        "запрос 1 · остаток в собственной единице измерения каждого материала",
        SOURCE,
    )
    # style_axes включает сетку по Y; для горизонтальных столбцов
    # значение — по X, поэтому сетка переезжает на X
    ax.grid(False, axis="y")
    ax.grid(True, axis="x", color=th.RULE, alpha=0.9, linewidth=0.7)
    ax.set_xlabel("остаток")
    save(fig, "02_остатки_материалов.png")


def chart_shipment_dynamics(query: Dict[str, Any]) -> None:
    """Запрос 5: частичная отгрузка; заказано/отгружено/осталось."""
    rows = query["rows"]
    stages = []
    for row in rows:
        model, name, ordered, _date, number, _shipped, total, remaining = row
        tail = f"партия №{number}" if number else "без отгрузки"
        stages.append((f"{model} {name}\n{tail}", int(ordered), int(total), int(remaining)))

    labels = [s[0] for s in stages]
    ordered = [s[1] for s in stages]
    shipped = [s[2] for s in stages]
    remaining = [s[3] for s in stages]

    x = list(range(len(labels)))
    width = 0.26
    fig, ax = plt.subplots(figsize=(9.2, 4.6))

    b1 = ax.bar([i - width for i in x], ordered, width,
                label="заказано", color=th.INK_SOFT, zorder=3)
    b2 = ax.bar(x, shipped, width,
                label="отгружено (нарастающий итог)", color=th.GREEN, zorder=3)
    b3 = ax.bar([i + width for i in x], remaining, width,
                label="осталось к отгрузке", color=th.ACCENT, zorder=3)

    for bars in (b1, b2, b3):
        for bar in bars:
            _bar_label(ax, bar.get_x() + bar.get_width() / 2,
                       bar.get_height(), str(int(bar.get_height())), size=9.5)

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9, color=th.INK_SOFT, linespacing=1.25)
    th.style_axes(
        ax,
        "Динамика частичной отгрузки по заказу №1",
        "запрос 5 · остаток по позиции 001: 6 → 2; позиция 002 не отгружена",
        SOURCE,
    )
    ax.set_ylabel("изделий")
    ax.set_ylim(0, max(ordered) * 1.42)
    ax.set_yticks(range(0, max(ordered) + 2, 2))
    ax.legend(loc="upper right", ncol=3, frameon=False,
              fontsize=8.5, handlelength=1.2, columnspacing=1.2,
              labelcolor=th.INK_SOFT)
    save(fig, "03_динамика_частичной_отгрузки.png")


def chart_production_plan(query: Dict[str, Any]) -> None:
    """Запрос 4: план выпуска за период; всего и максимум за день."""
    rows = query["rows"]
    labels = [f"{r[0]}  {r[1]}" for r in rows]
    totals = [int(r[2]) for r in rows]
    maxima = [int(r[3]) for r in rows]

    x = list(range(len(labels)))
    width = 0.32
    fig, ax = plt.subplots(figsize=(9.2, 4.4))

    b1 = ax.bar([i - width / 2 for i in x], totals, width,
                label="всего за период", color=th.INK_SOFT, zorder=3)
    b2 = ax.bar([i + width / 2 for i in x], maxima, width,
                label="максимум за день", color=th.ACCENT, zorder=3)

    for bars in (b1, b2):
        for bar in bars:
            _bar_label(ax, bar.get_x() + bar.get_width() / 2,
                       bar.get_height(), str(int(bar.get_height())), size=11)

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=10, color=th.INK_SOFT)
    th.style_axes(
        ax,
        "План выпуска за период 04.03–08.03.2024",
        "запрос 4 · по модели 001 максимум 12 достигнут в две даты: 04.03 и 08.03",
        SOURCE,
    )
    ax.set_ylabel("изделий")
    ax.set_ylim(0, max(totals) * 1.30)
    ax.legend(loc="upper right", ncol=2, frameon=False,
              fontsize=8.5, handlelength=1.2, labelcolor=th.INK_SOFT)
    save(fig, "04_план_выпуска.png")


def main() -> int:
    families = th.register_fonts()
    print("шрифты:", families)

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
