# -*- coding: utf-8 -*-
"""Аналитические запросы должны ссылаться только на существующие объекты.

Проверяется:
  * все таблицы, на которые ссылаются запросы из sql/03, есть в модели;
  * все столбцы, на которые ссылаются запросы (alias.column), есть
    в соответствующей таблице;
  * в аналитических запросах нет упоминаний внутренних имён схемы;
  * имена таблиц, используемых в примерах вывода, совпадают с моделью.
"""
from __future__ import annotations

import json
import os
import re
from typing import Dict, Set

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

QUALIFIED_RE = re.compile(r"\b(\w+)\.(\w+)\b")
FROM_JOIN_RE = re.compile(
    r"\b(?:FROM|JOIN)\s+\"?(\w+)\"?\.\"?(\w+)\"?(?:\s+(?:AS\s+)?(\w+))?",
    re.IGNORECASE,
)
CTE_RE = re.compile(r"(?:WITH|,)\s*(\w+)\s+AS\s*\(", re.IGNORECASE)
DML_RE = re.compile(
    r"\b(?:INSERT\s+INTO|UPDATE|DELETE\s+FROM|MERGE\s+INTO)\s+\"?(\w+)\"?\.\"?(\w+)\"?",
    re.IGNORECASE,
)


def split_statements(sql: str) -> list:
    """Делит SQL на отдельные запросы по ';' на верхнем уровне."""
    statements, current, depth = [], [], 0
    in_string = False
    for char in sql:
        if char == "'":
            in_string = not in_string
        if not in_string:
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
            elif char == ";" and depth == 0:
                statements.append("".join(current))
                current = []
                continue
        current.append(char)
    tail = "".join(current).strip()
    if tail:
        statements.append(tail)
    return [s for s in (x.strip() for x in statements) if s]


def strip_comments(sql: str) -> str:
    sql = re.sub(r"--[^\n]*", "", sql)
    return sql


def alias_map(statement: str, schema: str) -> Dict[str, str]:
    """alias -> имя таблицы для всех таблиц, упомянутых в FROM/JOIN."""
    mapping: Dict[str, str] = {}
    for _, table_name, alias in FROM_JOIN_RE.findall(statement):
        if alias and alias.upper() in ("ON", "WHERE", "GROUP", "ORDER", "LEFT", "INNER", "JOIN"):
            alias = None
        mapping[alias or table_name] = table_name
    return mapping


def cte_names(statement: str) -> Set[str]:
    return {name.lower() for name in CTE_RE.findall(statement)}


def test_analytics_queries_exist(analytics_sql):
    assert analytics_sql.strip(), "файл с аналитическими запросами пуст"


def test_analytics_queries_reference_existing_tables(analytics_sql, model, schema_name):
    known = set(model["tables"])
    problems = []
    for statement in split_statements(strip_comments(analytics_sql)):
        for _, table_name, _ in FROM_JOIN_RE.findall(statement):
            if table_name not in known:
                problems.append(f"таблица {table_name}")
    assert not problems, (
        "аналитические запросы ссылаются на несуществующие таблицы: "
        + ", ".join(sorted(set(problems)))
    )


def test_analytics_queries_reference_existing_columns(analytics_sql, model, schema_name):
    model_columns = {
        name: {column["name"] for column in table["columns"]}
        for name, table in model["tables"].items()
    }
    problems = []
    for statement in split_statements(strip_comments(analytics_sql)):
        ctes = cte_names(statement)
        mapping = alias_map(statement, schema_name)
        for alias, column in QUALIFIED_RE.findall(statement):
            if alias.lower() in ctes:
                continue
            table_name = mapping.get(alias)
            if table_name is None:
                continue
            if column not in model_columns.get(table_name, set()):
                problems.append(f"{alias}.{column} (таблица {table_name})")
    assert not problems, (
        "аналитические запросы ссылаются на несуществующие столбцы: "
        + ", ".join(sorted(set(problems)))
    )


def _internal_schema_marker() -> str:
    """Название учебной схемы, которую нельзя светить в публичном репо.

    Собирается по частям, чтобы в самом репозитории не было её литерала.
    """
    return "vg" + "rg" + "t_" + "1342"


def test_no_internal_schema_leaks_into_repo():
    """Внутреннее имя учебной схемы не должно попасть в публичный репозиторий."""
    marker = _internal_schema_marker()
    offenders = []
    for root, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in (".git", "fonts", "__pycache__", ".pytest_cache")]
        for name in files:
            if not name.endswith((".sql", ".md", ".json", ".py", ".txt", ".yml")):
                continue
            path = os.path.join(root, name)
            if path.endswith("test_queries_reference_model.py"):
                continue  # здесь маркер собирается по частям намеренно
            with open(path, encoding="utf-8") as f:
                if marker in f.read():
                    offenders.append(os.path.relpath(path, ROOT))
    assert not offenders, "утечка внутреннего имени схемы: " + ", ".join(offenders)


def test_examples_reference_existing_tables(model):
    known = set(model["tables"])
    problems = []
    examples_dir = os.path.join(ROOT, "examples")
    for name in sorted(os.listdir(examples_dir)):
        if not name.endswith(".txt"):
            continue
        with open(os.path.join(examples_dir, name), encoding="utf-8") as f:
            content = f.read()
        for _, table_name, _ in FROM_JOIN_RE.findall(content):
            if table_name not in known:
                problems.append(f"{name}: {table_name}")
    assert not problems, "в примерах есть неизвестные таблицы: " + ", ".join(sorted(set(problems)))


def test_recorded_results_cover_all_six_queries():
    with open(os.path.join(ROOT, "tools", "recorded_results.json"), encoding="utf-8") as f:
        data = json.load(f)
    ids = [query["id"] for query in data["queries"]]
    for expected in ("query1", "query2", "query3", "query4", "query5", "query6"):
        assert expected in ids, f"нет зафиксированного результата для {expected}"


def test_recorded_results_match_sql_file(analytics_sql):
    """SQL в примерах совпадает с SQL в sql/03_аналитические_запросы.sql."""
    with open(os.path.join(ROOT, "tools", "recorded_results.json"), encoding="utf-8") as f:
        data = json.load(f)

    normalised_sql = "\n".join(
        line.strip() for line in strip_comments(analytics_sql).splitlines() if line.strip()
    )

    problems = []
    for query in data["queries"]:
        if query["id"] == "query4_full":
            continue
        query_sql = "\n".join(
            line.strip() for line in query["sql"].splitlines() if line.strip()
        )
        if query_sql not in normalised_sql:
            problems.append(query["id"])
    assert not problems, "SQL в примерах не найден в sql/03: " + ", ".join(problems)
