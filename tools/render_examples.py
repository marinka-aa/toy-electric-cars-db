# -*- coding: utf-8 -*-
"""Пересборка examples/ из зафиксированных результатов запросов.

Примеры вывода в examples/*.txt — реальный вывод запросов, снятый с
рабочей схемы. Чтобы не хранить его в двух местах, исходные значения
лежат в tools/recorded_results.json, а этот скрипт renders их в формат
вывода psql.

Запуск:
    python tools/render_examples.py
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
DATA = os.path.join(HERE, "recorded_results.json")
OUT_DIR = os.path.join(ROOT, "examples")


def table(headers: List[str], rows: List[List[str]]) -> str:
    """Таблица в формате вывода psql (выравнивание по колонкам)."""
    columns = list(zip(*([headers] + rows))) if rows else [[h] for h in headers]
    widths = [max(len(str(cell)) for cell in column) for column in columns]

    def render_row(cells: List[str]) -> str:
        return " | ".join(
            str(cell).ljust(width) for cell, width in zip(cells, widths)
        ).rstrip()

    separator = "-+-".join("-" * width for width in widths)
    lines = [render_row(headers), separator]
    lines.extend(render_row(row) for row in rows)
    return "\n".join(lines)


def render(query: Dict[str, Any], source: str) -> str:
    out: List[str] = []
    out.append("=" * 74)
    out.append(query["title"])
    out.append("=" * 74)
    out.append("")
    out.append(f"Вопрос       : {query['question']}")
    out.append(f"Что означает : {query['meaning']}")
    out.append("")
    out.append("SQL")
    out.append("-" * 74)
    out.append(query["sql"])
    out.append("")
    out.append("Вывод")
    out.append("-" * 74)
    out.append(table(query["headers"], query["rows"]))
    out.append("")
    out.append(f"({len(query['rows'])} строк)")
    out.append("")
    out.append("-" * 74)
    out.append(source)
    out.append("")
    return "\n".join(out)


def main() -> int:
    with open(DATA, encoding="utf-8") as f:
        data = json.load(f)

    os.makedirs(OUT_DIR, exist_ok=True)
    source = data["source"]

    for query in data["queries"]:
        path = os.path.join(OUT_DIR, query["file"])
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(render(query, source))
        print(f"saved {os.path.relpath(path, ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
