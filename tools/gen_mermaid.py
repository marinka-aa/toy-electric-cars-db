# -*- coding: utf-8 -*-
"""Генерация Mermaid ER-диаграмм (.mmd) из model.json.

Диаграммы всегда соответствуют описанию модели: правки вносятся в
model.json, потом пересобираются диаграммы.

Запуск:
    python tools/gen_mermaid.py

Результат:
    diagrams/ER_концептуальная.mmd
    diagrams/ER_логическая.mmd

PNG-версии (diagrams/*.png) перерисовываются из .mmd в Mermaid Live
Editor (mermaid.live) и кладутся рядом вручную — в репозитории лежат
обе версии, а тест tests/test_er_diagrams.py проверяет, что .mmd
пересобирается из model.json байт в байт.
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
MODEL_PATH = os.path.join(ROOT, "model.json")
DIAG = os.path.join(ROOT, "diagrams")

HEADER = """---
config:
  theme: base
  themeVariables:
    primaryColor: "#EAF1F8"
    primaryTextColor: "#1F3A5F"
    primaryBorderColor: "#2E6DA4"
    lineColor: "#4A6484"
    fontSize: 15px
---
erDiagram
"""

# кратность и обязательность: (обязательность от A, обязательность от B)
# "1" — ровно один, "0..N" — ноль или более, "1..N" — один или более
MMD_CARD = {"1": "||", "0..N": "o{", "1..N": "|{"}


def card(label: str) -> str:
    """'0..N (обязательно)' -> 'o{' ; '1' -> '||' ; '1..N (обязательно)' -> '|{'"""
    base = label.split(" ")[0]
    return MMD_CARD.get(base, "|{")


def rel_label(la: str, lb: str, va: str, vb: str) -> str:
    return f'"{la} : {va} — {lb} : {vb}"'


def key_marker(key: str) -> str:
    """Mermaid поддерживает только один маркер: PK, FK или UK."""
    if "PK" in key:
        return "PK"
    if "FK" in key:
        return "FK"
    if "UK" in key:
        return "UK"
    return ""


def build_logical(model: Dict[str, Any]) -> str:
    lines = [HEADER]
    for a, b, ca, cb, va, vb in model["relations"]:
        lines.append(
            f"    {a.upper()} {card(ca)}--{card(cb)} {b.upper()} : "
            f"{rel_label(ca, cb, va, vb)}"
        )
    lines.append("")
    for table in model["tables"].values():
        lines.append(f'    {table["name"].upper()} {{')
        for column in table["columns"]:
            marker = key_marker(column["key"])
            extra = " (составной PK)" if "PK/FK" in column["key"] else ""
            # в Mermaid тип не должен содержать пробелов
            type_mermaid = column["type"].replace(" ", "_")
            label = column["name"] + ("  " + marker if marker else "")
            lines.append(f'        {type_mermaid} {label} "{column["comment"]}{extra}"')
        lines.append("    }")
    return "\n".join(lines) + "\n"


def build_conceptual(model: Dict[str, Any]) -> str:
    names = model["conceptual_names"]
    lines = [HEADER]
    for a, b, ca, cb, va, vb in model["relations"]:
        lines.append(
            f"    {names[a]} {card(ca)}--{card(cb)} {names[b]} : "
            f"{rel_label(ca, cb, va, vb)}"
        )
    lines.append("")
    for table in model["tables"].values():
        lines.append(f'    {names[table["name"]]} {{')
        for column in table["columns"]:
            lines.append(f'        string {column["name"]} "{column["comment"]}"')
        lines.append("    }")
    return "\n".join(lines) + "\n"


def main() -> int:
    with open(MODEL_PATH, encoding="utf-8") as f:
        model = json.load(f)

    os.makedirs(DIAG, exist_ok=True)

    for filename, content in (
        ("ER_концептуальная.mmd", build_conceptual(model)),
        ("ER_логическая.mmd", build_logical(model)),
    ):
        path = os.path.join(DIAG, filename)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        print(f"saved {os.path.relpath(path, ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
