# -*- coding: utf-8 -*-
"""Схема (schema.sql) должна в точности соответствовать model.json.

Проверяется:
  * число таблиц и имена таблиц;
  * число столбцов каждой таблицы;
  * имена столбцов — посимвольно, включая порядок;
  * типы столбцов — по model.json;
  * первичные ключи (в том числе составной);
  * уникальные ограничения;
  * CHECK-ограничения;
  * все FOREIGN KEY указывают на существующие таблицы и столбцы,
    и для каждого задана стратегия ON DELETE / ON UPDATE;
  * NOT NULL проставлен там, где модель это требует.
"""
from __future__ import annotations

import re
from typing import Dict

import pytest

TABLE_COUNT = 16


def test_model_has_16_tables(model):
    assert len(model["tables"]) == TABLE_COUNT


def test_schema_has_16_tables(ddl_tables):
    assert len(ddl_tables) == TABLE_COUNT


def test_table_names_match(ddl_tables, model):
    assert set(ddl_tables) == set(model["tables"])


def test_column_count_matches(ddl_tables, model):
    mismatches = []
    for name, table in model["tables"].items():
        expected = len(table["columns"])
        actual = len(ddl_tables[name].columns)
        if expected != actual:
            mismatches.append(f"{name}: в модели {expected}, в DDL {actual}")
    assert not mismatches, "расхождение по числу столбцов:\n" + "\n".join(mismatches)


def test_column_names_match_verbatim(ddl_tables, model):
    mismatches = []
    for name, table in model["tables"].items():
        expected = [c["name"] for c in table["columns"]]
        actual = [c.name for c in ddl_tables[name].columns]
        if expected != actual:
            mismatches.append(
                f"{name}:\n  модель: {expected}\n  DDL   : {actual}"
            )
    assert not mismatches, "расхождение по именам столбцов:\n" + "\n".join(mismatches)


def test_column_types_match(ddl_tables, model):
    mismatches = []
    for name, table in model["tables"].items():
        expected = [c["type"] for c in table["columns"]]
        actual = [c.type for c in ddl_tables[name].columns]
        if expected != actual:
            mismatches.append(
                f"{name}:\n  модель: {expected}\n  DDL   : {actual}"
            )
    assert not mismatches, "расхождение по типам столбцов:\n" + "\n".join(mismatches)


def test_not_null_matches_model(ddl_tables, model):
    mismatches = []
    for name, table in model["tables"].items():
        ddl_nullability = {c.name: c.nullable for c in ddl_tables[name].columns}
        for column in table["columns"]:
            expected_nullable = column.get("null", True)
            actual_nullable = ddl_nullability[column["name"]]
            if expected_nullable != actual_nullable:
                mismatches.append(
                    f"{name}.{column['name']}: "
                    f"модель null={expected_nullable}, DDL null={actual_nullable}"
                )
    assert not mismatches, "расхождение по NOT NULL:\n" + "\n".join(mismatches)


def test_primary_keys_match(ddl_tables, model):
    mismatches = []
    for name, table in model["tables"].items():
        expected = [c["name"] for c in table["columns"] if "PK" in c["key"]]
        actual = ddl_tables[name].primary_key
        if expected != actual:
            mismatches.append(f"{name}: модель {expected}, DDL {actual}")
    assert not mismatches, "расхождение по PRIMARY KEY:\n" + "\n".join(mismatches)


def test_unique_constraints_match(ddl_tables, model):
    mismatches = []
    for name, table in model["tables"].items():
        expected = {c["name"] for c in table["columns"] if c["key"] == "UK"}
        actual = {col for group in ddl_tables[name].unique for col in group}
        if expected != actual:
            mismatches.append(f"{name}: модель {sorted(expected)}, DDL {sorted(actual)}")
    assert not mismatches, "расхождение по UNIQUE:\n" + "\n".join(mismatches)


def test_checks_match(ddl_tables, model):
    mismatches = []
    for name, table in model["tables"].items():
        expected = [c["expression"] for c in table.get("checks", [])]
        actual = ddl_tables[name].checks
        if expected != actual:
            mismatches.append(f"{name}:\n  модель: {expected}\n  DDL   : {actual}")
    assert not mismatches, "расхождение по CHECK:\n" + "\n".join(mismatches)


def test_foreign_keys_target_existing_tables_and_columns(ddl_tables, model):
    problems = []
    for name, table in ddl_tables.items():
        for fk in table.foreign_keys:
            if fk.ref_table not in ddl_tables:
                problems.append(
                    f"{name}.{fk.column} -> таблица {fk.ref_table} не существует"
                )
                continue
            target_columns = {c.name for c in ddl_tables[fk.ref_table].columns}
            if fk.ref_column not in target_columns:
                problems.append(
                    f"{name}.{fk.column} -> {fk.ref_table}.{fk.ref_column} "
                    "не существует"
                )
            if fk.column not in {c.name for c in table.columns}:
                problems.append(f"{name}.{fk.column}: столбца нет в таблице")
    assert not problems, "битые внешние ключи:\n" + "\n".join(problems)


def test_every_foreign_key_has_delete_strategy(ddl_tables):
    problems = []
    for name, table in ddl_tables.items():
        for fk in table.foreign_keys:
            if fk.on_delete not in ("CASCADE", "RESTRICT", "SET NULL", "SET DEFAULT"):
                problems.append(f"{name}.{fk.column}: ON DELETE {fk.on_delete}")
            if fk.on_update not in ("CASCADE", "RESTRICT", "SET NULL", "SET DEFAULT"):
                problems.append(f"{name}.{fk.column}: ON UPDATE {fk.on_update}")
    assert not problems, "не задана стратегия ссылочной целостности:\n" + "\n".join(problems)


def test_model_foreign_keys_all_present_in_ddl(ddl_tables, model):
    """Каждый FK, описанный в model.json, присутствует в DDL."""
    problems = []
    for name, table in model["tables"].items():
        ddl_fks = {(fk.column, fk.ref_table, fk.ref_column) for fk in ddl_tables[name].foreign_keys}
        for fk in table.get("fks", []):
            key = (fk["column"], fk["ref_table"], fk["ref_column"])
            if key not in ddl_fks:
                problems.append(f"{name}: {key} отсутствует в DDL")
    assert not problems, "FK из model.json не попали в DDL:\n" + "\n".join(problems)


def test_columns_have_comments(ddl_tables, schema_sql):
    """Каждая таблица и каждый столбец документированы комментарием."""
    missing = []
    for name, table in ddl_tables.items():
        if f'COMMENT ON TABLE "{schema_sql_schema(schema_sql)}"."{name}" IS' not in schema_sql:
            missing.append(f"таблица {name}")
        for column in table.columns:
            needle = (
                f'COMMENT ON COLUMN "{schema_sql_schema(schema_sql)}".'
                f'"{name}"."{column.name}" IS'
            )
            if needle not in schema_sql:
                missing.append(f"{name}.{column.name}")
    assert not missing, "нет COMMENT ON:\n" + "\n".join(missing)


def schema_sql_schema(schema_sql: str) -> str:
    match = re.search(r'CREATE SCHEMA\s+"([^"]+)"', schema_sql)
    assert match, "в schema.sql нет CREATE SCHEMA"
    return match.group(1)


def test_indexes_cover_all_foreign_keys(ddl_tables, schema_sql):
    """На каждый внешний ключ есть индекс — иначе JOIN идёт по sequential scan.

    Индексом считается и явный CREATE INDEX, и индекс, который
    PostgreSQL создаёт вместе с PRIMARY KEY / UNIQUE: составной
    первичный ключ model_material (model_id, material_id) покрывает
    внешний ключ по model_id.
    """
    indexed: Dict[str, set] = {}
    for match in re.finditer(
        r'CREATE (?:UNIQUE )?INDEX\s+"([^"]+)"\s+ON\s+"[^"]+"\."([^"]+)"\s*\(([^)]*)\)',
        schema_sql,
    ):
        _, table_name, cols = match.groups()
        names = {c.strip().strip('"') for c in cols.split(",")}
        indexed.setdefault(table_name, set()).update(names)

    for name, table in ddl_tables.items():
        indexed.setdefault(name, set()).update(table.primary_key)
        for group in table.unique:
            indexed[name].update(group)

    problems = []
    for name, table in ddl_tables.items():
        for fk in table.foreign_keys:
            if fk.column not in indexed.get(name, set()):
                problems.append(f"{name}.{fk.column}")
    assert not problems, "нет индекса по внешнему ключу:\n" + "\n".join(problems)
