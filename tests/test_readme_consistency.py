# -*- coding: utf-8 -*-
"""README должен описывать реальные артефакты: числа в нём совпадают
с model.json и schema.sql, а все внутренние ссылки существуют."""
from __future__ import annotations

import os
import re

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

README_FILES = ("README.md", "README.en.md")


def read(name: str) -> str:
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return f.read()


@pytest.fixture(scope="session")
def stats(model):
    tables = model["tables"]
    return {
        "tables": len(tables),
        "columns": sum(len(t["columns"]) for t in tables.values()),
        "fks": sum(len(t.get("fks", [])) for t in tables.values()),
        "checks": sum(len(t.get("checks", [])) for t in tables.values()),
        "indexes": sum(len(t.get("indexes", [])) for t in tables.values()),
    }


@pytest.mark.parametrize("name", README_FILES)
def test_readme_numbers_match_model(name, stats):
    content = read(name)
    expected = {
        "tables": stats["tables"],
        "columns": stats["columns"],
        "fks": stats["fks"],
        "checks": stats["checks"],
        "indexes": stats["indexes"],
    }
    labels = {
        "tables": r"Таблиц|Tables",
        "columns": r"Столбцов|Columns",
        "fks": r"Внешних ключей|Foreign keys",
        "checks": r"CHECK-ограничений|CHECK constraints",
        "indexes": r"Индексов|Indexes",
    }
    for key, label in labels.items():
        pattern = rf"(?:{label})\s*\|\s*\*\*(\d+)\*\*"
        match = re.search(pattern, content)
        assert match, f"{name}: не найден показатель {key}"
        assert int(match.group(1)) == expected[key], (
            f"{name}: {key} = {match.group(1)}, а модель даёт {expected[key]}"
        )


@pytest.mark.parametrize("name", README_FILES)
def test_readme_links_exist(name):
    content = read(name)
    links = re.findall(r"\]\(([^)]+)\)", content)
    links += re.findall(r'href="([^"]+)"', content)
    broken = []
    for link in links:
        if link.startswith(("http://", "https://", "#", "mailto:")):
            continue
        target = link.split("#")[0]
        if not target:
            continue
        if not os.path.exists(os.path.join(ROOT, target)):
            broken.append(target)
    assert not broken, f"{name}: битые ссылки: {sorted(set(broken))}"


@pytest.mark.parametrize("name", README_FILES)
def test_readme_mentions_course_and_team(name):
    content = read(name)
    if name == "README.md":
        assert "Проектирование баз данных" in content
        assert "учебн" in content.lower()
    else:
        assert "Database Design" in content
        assert "student project" in content.lower()
    for member in ("Давлетова", "Александрова", "Лукьянов"):
        assert member in content, f"{name}: нет участника {member}"


def _internal_schema_marker() -> str:
    """Название учебной схемы, которую нельзя светить в публичном репо.

    Собирается по частям, чтобы в самом репозитории не было её литерала.
    """
    return "vg" + "rg" + "t_" + "1342"


def test_no_internal_schema_name_in_readmes():
    """В README не должно быть названия учебной схемы — только mmm_production."""
    marker = _internal_schema_marker()
    for name in README_FILES:
        assert marker not in read(name), f"{name}: утечка внутреннего имени схемы"


def test_required_docs_exist():
    for path in (
        "docs/report.pdf",
        "docs/design-decisions.md",
        "docs/data-model.md",
        "docs/catalog.md",
        "DESIGN.md",
        "DATA_MODEL.md",
        "LICENSE",
        "schema.sql",
        "model.json",
    ):
        assert os.path.exists(os.path.join(ROOT, path)), f"нет {path}"
        assert os.path.getsize(os.path.join(ROOT, path)) > 0, f"пустой {path}"
