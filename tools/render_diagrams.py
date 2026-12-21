# -*- coding: utf-8 -*-
"""Editorial-рендер ER-диаграмм из model.json.

Диаграммы строятся напрямую из model.json (не из .mmd — .mmd остаётся
источником для Mermaid, тест сверяет его байты). Стиль VISUAL-SPEC v2:

  * бумага #F7F3EA;
  * Source Serif 4 — названия таблиц, Inter — имена столбцов,
    JetBrains Mono — типы;
  * линии связей — RULE_STRONG, 1 pt, без стрелок-«молний»;
  * PK — ACCENT (оранжевый), FK — BLUE (синий), UK — GREEN;
  * кардинальность 1 : N — подписью у линии, без «вороньих лап».

Запуск:
    python tools/render_diagrams.py

Результат:
    diagrams/ER_концептуальная.png
    diagrams/ER_логическая.png
"""
from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict, List, Tuple

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, ROOT)

import theme as th  # noqa: E402

MODEL_PATH = os.path.join(ROOT, "model.json")
OUT_DIR = os.path.join(ROOT, "diagrams")

# Раскладка 4 x 4: (колонка, строка) для каждой таблицы.
LAYOUT: Dict[str, Tuple[int, int]] = {
    "model":           (0, 0),
    "model_material":  (1, 0),
    "material":        (2, 0),
    "assembly_line":   (3, 0),
    "order_line":      (0, 1),
    "sales_order":     (1, 1),
    "production_plan": (2, 1),
    "prototype":       (3, 1),
    "retailer":        (0, 2),
    "shipment":        (1, 2),
    "finished_unit":   (2, 2),
    "test":            (3, 2),
    "shipment_line":   (0, 3),
    "registration":    (1, 3),
    "product_issue":   (2, 3),
    "issue_type":      (3, 3),
}

COLUMNS = 4
ROWS = 4

BOX_W = 3.05
COL_W = 3.62
ROW_GAP = 1.30

HEADER_H = 0.50
LINE_H = 0.245
PAD_TOP = 0.10
PAD_BOTTOM = 0.14

#: Отступы вокруг рисунка в единицах данных (заголовок сверху, подпись снизу).
MARGIN_TOP = 0.95
MARGIN_BOTTOM = 0.30


def box_height(table: Dict[str, Any]) -> float:
    return HEADER_H + PAD_TOP + len(table["columns"]) * LINE_H + PAD_BOTTOM


def key_color(key: str) -> str:
    if "PK" in key:
        return th.ACCENT
    if "FK" in key:
        return th.BLUE
    if "UK" in key:
        return th.GREEN
    return th.INK_SOFT


def key_mark(key: str) -> str:
    if "PK" in key:
        return "PK"
    if "FK" in key:
        return "FK"
    if "UK" in key:
        return "UK"
    return ""


def draw_table(ax, x: float, y_top: float, table: Dict[str, Any], title: str,
               *, logical: bool) -> Tuple[float, float, float, float]:
    """Нарисовать таблицу; вернуть bbox (x, y_bottom, w, h)."""
    h = box_height(table)
    y = y_top - h

    ax.add_patch(FancyBboxPatch(
        (x, y), BOX_W, h,
        boxstyle="round,pad=0,rounding_size=0.05",
        linewidth=0.9, edgecolor=th.RULE_STRONG, facecolor=th.PAPER,
        zorder=2,
    ))
    ax.add_patch(FancyBboxPatch(
        (x, y_top - HEADER_H), BOX_W, HEADER_H,
        boxstyle="round,pad=0,rounding_size=0.05",
        linewidth=0.0, facecolor=th.PAPER_ALT, zorder=3,
    ))
    ax.plot([x, x + BOX_W], [y_top - HEADER_H, y_top - HEADER_H],
            color=th.RULE, linewidth=0.7, zorder=4)

    ax.text(x + 0.12, y_top - HEADER_H / 2, title,
            ha="left", va="center", family=th.SERIF,
            fontsize=8.6 if logical else 8.2, fontweight="semibold",
            color=th.INK, zorder=5)

    for index, column in enumerate(table["columns"]):
        cy = y_top - HEADER_H - PAD_TOP - LINE_H / 2 - index * LINE_H
        mark = key_mark(column["key"])
        ax.text(x + 0.12, cy, column["name"],
                ha="left", va="center", family=th.SANS,
                fontsize=6.1, color=th.INK if mark else th.INK_SOFT,
                fontweight="semibold" if mark else "normal", zorder=5)
        if mark:
            ax.text(x + BOX_W - 0.10, cy, mark,
                    ha="right", va="center", family=th.MONO,
                    fontsize=5.2, color=key_color(column["key"]),
                    fontweight="bold", zorder=5)
        if logical:
            ax.text(x + BOX_W - 0.42, cy, column["type"],
                    ha="right", va="center", family=th.MONO,
                    fontsize=4.5, color=th.INK_FAINT, zorder=5)

    return x, y, BOX_W, h


def card_label(ax, x: float, y: float, text: str, *, ha: str = "center") -> None:
    ax.text(x, y, text, ha=ha, va="center", family=th.MONO,
            fontsize=5.6, color=th.INK_SOFT, zorder=8,
            bbox=dict(boxstyle="round,pad=0.14", facecolor=th.PAPER,
                      edgecolor="none"))


def _side_toward(box: Tuple[float, float, float, float],
                 target: Tuple[float, float]) -> str:
    x, y, w, h = box
    cx, cy = x + w / 2, y + h / 2
    dx, dy = target[0] - cx, target[1] - cy
    if abs(dx) * h >= abs(dy) * w:
        return "right" if dx > 0 else "left"
    return "top" if dy > 0 else "bottom"


def _anchor(box: Tuple[float, float, float, float], side: str) -> Tuple[float, float]:
    x, y, w, h = box
    cx, cy = x + w / 2, y + h / 2
    if side == "left":
        return x, cy
    if side == "right":
        return x + w, cy
    if side == "top":
        return cx, y + h
    return cx, y


def draw_relations(ax, model: Dict[str, Any],
                   boxes: Dict[str, Tuple[float, float, float, float]]) -> None:
    """Линии связей RULE_STRONG 1 pt без стрелок + подписи кардинальности.

    Маршрут — ортогональный: выход из бокса по стороне, к которой
    стремится цель, «полка» посередине промежутка, вход в бокс.
    Подписи «1» и «0..N» ставятся вплотную к концу линии, но снаружи
    бокса — в зазоре, чтобы не перекрывать текст таблицы.
    """
    for a, b, ca, cb, _va, _vb in model["relations"]:
        box_a = boxes[a]
        box_b = boxes[b]
        ax_c, ay_c = box_a[0] + box_a[2] / 2, box_a[1] + box_a[3] / 2
        bx_c, by_c = box_b[0] + box_b[2] / 2, box_b[1] + box_b[3] / 2

        side_a = _side_toward(box_a, (bx_c, by_c))
        side_b = _side_toward(box_b, (ax_c, ay_c))
        p0 = _anchor(box_a, side_a)
        p1 = _anchor(box_b, side_b)

        if side_a in ("left", "right") and side_b in ("left", "right"):
            mid_x = (p0[0] + p1[0]) / 2
            xs = [p0[0], mid_x, mid_x, p1[0]]
            ys = [p0[1], p0[1], p1[1], p1[1]]
            direction = 1 if side_a == "right" else -1
            # подпись снаружи бокса: отступ в зазор, а не внутрь
            card_a_pos = (p0[0] + direction * 0.18, p0[1] + 0.20)
            card_b_pos = (p1[0] - direction * 0.18, p1[1] + 0.20)
            ha_a = "left" if direction > 0 else "right"
            ha_b = "right" if direction > 0 else "left"
        elif side_a in ("top", "bottom") and side_b in ("top", "bottom"):
            mid_y = (p0[1] + p1[1]) / 2
            xs = [p0[0], p0[0], p1[0], p1[0]]
            ys = [p0[1], mid_y, mid_y, p1[1]]
            direction = 1 if side_a == "bottom" else -1
            card_a_pos = (p0[0] + 0.18, p0[1] + direction * 0.20)
            card_b_pos = (p1[0] + 0.18, p1[1] - direction * 0.20)
            ha_a = "left"
            ha_b = "left"
        else:
            xs = [p0[0], p1[0], p1[0]]
            ys = [p0[1], p0[1], p1[1]]
            if side_a == "right":
                card_a_pos = (p0[0] + 0.18, p0[1] + 0.20)
                ha_a = "left"
            elif side_a == "left":
                card_a_pos = (p0[0] - 0.18, p0[1] + 0.20)
                ha_a = "right"
            else:
                card_a_pos = (p0[0] + 0.18, p0[1] + 0.20)
                ha_a = "left"
            card_b_pos = (p1[0] + 0.18, p1[1] + 0.20)
            ha_b = "left"

        ax.plot(xs, ys, color=th.RULE_STRONG, linewidth=1.0,
                solid_capstyle="round", zorder=1)

        card_label(ax, card_a_pos[0], card_a_pos[1], ca.split(" ")[0], ha=ha_a)
        card_label(ax, card_b_pos[0], card_b_pos[1], cb.split(" ")[0], ha=ha_b)


def render(model: Dict[str, Any], *, logical: bool, out_name: str) -> str:
    th.register_fonts()

    row_heights = [0.0] * ROWS
    for name, table in model["tables"].items():
        _col, row = LAYOUT[name]
        row_heights[row] = max(row_heights[row], box_height(table))

    row_tops: List[float] = []
    cursor = 0.0
    for row in range(ROWS):
        cursor -= row_heights[row] + ROW_GAP
        row_tops.append(cursor)

    # Верх содержимого — это верх первой строки (row_tops[0]),
    # а не произвольный MARGIN_TOP: считаем от него.
    content_top = row_tops[0]
    content_bottom = row_tops[-1] - row_heights[-1]
    total_w = COLUMNS * COL_W

    y_min = content_bottom - MARGIN_BOTTOM
    y_max = content_top + MARGIN_TOP

    fig_w = total_w + 0.9
    fig_h = (y_max - y_min) * fig_w / (total_w + 0.9)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    ax.set_xlim(-0.45, total_w + 0.45)
    ax.set_ylim(y_min, y_max)
    ax.axis("off")
    fig.patch.set_facecolor(th.PAPER)
    fig.subplots_adjust(left=0.0, right=1.0, bottom=0.0, top=1.0)

    boxes: Dict[str, Tuple[float, float, float, float]] = {}
    for name, table in model["tables"].items():
        col, row = LAYOUT[name]
        x = 0.35 + col * COL_W
        title = model["conceptual_names"][name] if not logical else name.upper()
        boxes[name] = draw_table(ax, x, row_tops[row], table, title,
                                 logical=logical)

    draw_relations(ax, model, boxes)

    # Заголовок и подпись — координаты фигуры (0..1), а не данных:
    # ax.axis("off") не влияет на fig.text.
    fig.text(0.012, 0.992,
             "Концептуальная модель данных" if not logical
             else "Логическая модель данных",
             ha="left", va="top", family=th.SERIF,
             fontsize=16, fontweight="semibold", color=th.INK)
    fig.text(0.012, 0.962,
             "сущности и связи, без типов данных" if not logical
             else "таблицы, столбцы, ключи · 16 таблиц",
             ha="left", va="top", family=th.SANS,
             fontsize=9, color=th.INK_SOFT)

    fig.text(0.012, 0.008,
             "источник: model.json · PostgreSQL 16 · схема mmm_production",
             ha="left", va="bottom", family=th.MONO,
             fontsize=7.2, color=th.INK_FAINT)

    legend = [
        Line2D([0], [0], marker="s", color="none", markerfacecolor=th.ACCENT,
               markersize=7, label="PK"),
        Line2D([0], [0], marker="s", color="none", markerfacecolor=th.BLUE,
               markersize=7, label="FK"),
        Line2D([0], [0], marker="s", color="none", markerfacecolor=th.GREEN,
               markersize=7, label="UK"),
        Line2D([0], [0], color=th.RULE_STRONG, linewidth=1.0, label="связь 1 : N"),
    ]
    leg = fig.legend(handles=legend, loc="upper right",
                     bbox_to_anchor=(0.995, 0.995), ncol=4, frameon=False,
                     fontsize=7.2, handlelength=1.2, columnspacing=1.2,
                     labelcolor=th.INK_SOFT)
    for text in leg.get_texts():
        text.set_family(th.MONO)

    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, out_name)
    # bbox_inches=None: иначе tight-обрезка снова растягивает картинку
    # под заголовок и оставляет пустую полосу сверху.
    fig.savefig(path, dpi=150, facecolor=th.PAPER)
    plt.close(fig)
    return path


def main() -> int:
    with open(MODEL_PATH, encoding="utf-8") as f:
        model = json.load(f)

    for logical, out_name in ((False, "ER_концептуальная.png"),
                              (True, "ER_логическая.png")):
        path = render(model, logical=logical, out_name=out_name)
        print(f"saved {os.path.relpath(path, ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
