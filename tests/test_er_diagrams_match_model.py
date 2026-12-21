# -*- coding: utf-8 -*-
"""ER-диаграммы должны соответствовать model.json.

Диаграммы в diagrams/*.mmd генерируются из model.json скриптом
tools/gen_mermaid.py. Тест проверяет, что закоммиченные .mmd — это
именно то, что даёт генератор, и что состав таблиц и столбцов на
диаграммах совпадает с моделью.
"""
from __future__ import annotations

import os
import re
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import gen_mermaid  # noqa: E402

DIAGRAMS = ("ER_концептуальная.mmd", "ER_логическая.mmd")


def read(name: str) -> str:
    with open(os.path.join(ROOT, "diagrams", name), encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


@pytest.mark.parametrize("name", DIAGRAMS)
def test_diagram_is_regenerated_from_model(name, model):
    """Закоммиченная диаграмма совпадает с результатом генерации."""
    if name == "ER_логическая.mmd":
        expected = gen_mermaid.build_logical(model)
    else:
        expected = gen_mermaid.build_conceptual(model)
    assert read(name) == expected, (
        f"{name} разошёлся с model.json — пересоберите: python tools/gen_mermaid.py"
    )


@pytest.mark.parametrize("name", DIAGRAMS)
def test_diagram_has_all_tables(name, model):
    content = read(name)
    if name == "ER_логическая.mmd":
        names = {t["name"].upper() for t in model["tables"].values()}
    else:
        names = set(model["conceptual_names"].values())
    missing = [n for n in names if n not in content]
    assert not missing, "на диаграмме нет сущностей: " + ", ".join(sorted(missing))


@pytest.mark.parametrize("name", DIAGRAMS)
def test_diagram_has_all_columns(name, model):
    """Каждый столбец каждой таблицы присутствует на диаграмме."""
    content = read(name)
    missing = []
    for table in model["tables"].values():
        for column in table["columns"]:
            pattern = rf"^\s+\S+\s+{re.escape(column['name'])}\b"
            if not re.search(pattern, content, re.MULTILINE):
                missing.append(f"{table['name']}.{column['name']}")
    assert not missing, "на диаграмме нет столбцов: " + ", ".join(missing)


def test_conceptual_diagram_has_no_data_types(model):
    """Концептуальная диаграмма не содержит типов данных — только сущности."""
    content = read("ER_концептуальная.mmd")
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("string "):
            continue
        if stripped.startswith("bigint ") or stripped.startswith("varchar "):
            raise AssertionError(
                f"в концептуальной диаграмме остался тип данных: {stripped!r}"
            )


def test_relations_are_consistent_with_model(model):
    """Каждое отношение модели согласовано с парой таблиц и их FK."""
    table_names = set(model["tables"])
    for a, b, *_ in model["relations"]:
        assert a in table_names, f"в отношении участвует неизвестная таблица {a}"
        assert b in table_names, f"в отношении участвует неизвестная таблица {b}"

    # для каждой пары «родитель — ребёнок» должен существовать FK
    for a, b, *_ in model["relations"]:
        child = model["tables"][b]
        fk_targets = {fk["ref_table"] for fk in child.get("fks", [])}
        assert a in fk_targets, (
            f"в таблице {b} нет внешнего ключа на {a}, хотя отношение объявлено"
        )


def test_diagrams_have_png_counterparts():
    """Рядом с .mmd лежит отрендеренная PNG-версия."""
    for name in DIAGRAMS:
        png = os.path.join(ROOT, "diagrams", name.replace(".mmd", ".png"))
        assert os.path.exists(png), f"нет {os.path.basename(png)}"
        assert os.path.getsize(png) > 10_000, "PNG-файл подозрительно маленький"
