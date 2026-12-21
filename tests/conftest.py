# -*- coding: utf-8 -*-
"""Общие фикстуры и разбор DDL для тестов.

Тесты проверяют согласованность артефактов репозитория:

  model.json  <- источник правды
  schema.sql  <- сгенерирован из model.json
  diagrams/*.mmd <- сгенерированы из model.json
  sql/*.sql   <- написаны руками и ссылаются на таблицы схемы

Ничего из этого не требует запущенного сервера: парсер DDL работает
по тексту schema.sql. Отдельный интеграционный тест
(tests/test_ddl_applies.py) поднимает схему в живой PostgreSQL, если
сервер доступен, и пропускается иначе.
"""
from __future__ import annotations

import json
import os
import re
import sys
from typing import Any, Dict, List, NamedTuple

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

MODEL_PATH = os.path.join(ROOT, "model.json")
SCHEMA_PATH = os.path.join(ROOT, "schema.sql")
SQL_DIR = os.path.join(ROOT, "sql")
DIAGRAM_DIR = os.path.join(ROOT, "diagrams")


class Column(NamedTuple):
    name: str
    type: str
    nullable: bool
    identity: bool


class ForeignKey(NamedTuple):
    name: str
    column: str
    ref_table: str
    ref_column: str
    on_delete: str
    on_update: str


class Table(NamedTuple):
    name: str
    columns: List[Column]
    primary_key: List[str]
    unique: List[List[str]]
    checks: List[str]
    foreign_keys: List[ForeignKey]


# ---------------------------------------------------------------------
# model.json
# ---------------------------------------------------------------------

@pytest.fixture(scope="session")
def model() -> Dict[str, Any]:
    with open(MODEL_PATH, encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="session")
def schema_name(model: Dict[str, Any]) -> str:
    return model["schema"]


# ---------------------------------------------------------------------
# разбор schema.sql
# ---------------------------------------------------------------------

def split_top_level(text: str) -> List[str]:
    """Разбивает тело CREATE TABLE по запятым верхнего уровня.

    запятые внутри скобок (например, в CHECK (... IN ('a', 'b')))
    не считаются разделителями.
    """
    parts: List[str] = []
    depth = 0
    current: List[str] = []
    in_string = False
    for char in text:
        if char == "'":
            in_string = not in_string
        if not in_string:
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
            elif char == "," and depth == 0:
                parts.append("".join(current).strip())
                current = []
                continue
        current.append(char)
    tail = "".join(current).strip()
    if tail:
        parts.append(tail)
    return parts


CREATE_TABLE_RE = re.compile(
    r'CREATE TABLE\s+"([^"]+)"\."([^"]+)"\s*\((.*?)\n\);',
    re.DOTALL,
)


def parse_schema(sql_text: str) -> Dict[str, Table]:
    """Разбирает schema.sql в структуру {имя таблицы: Table}."""
    tables: Dict[str, Table] = {}

    for schema, table_name, body in CREATE_TABLE_RE.findall(sql_text):
        columns: List[Column] = []
        primary_key: List[str] = []
        unique: List[List[str]] = []
        checks: List[str] = []
        foreign_keys: List[ForeignKey] = []

        for entry in split_top_level(body):
            if entry.upper().startswith("CONSTRAINT"):
                name = re.match(r'CONSTRAINT\s+"([^"]+)"', entry).group(1)
                rest = entry[len(f'CONSTRAINT "{name}"'):].strip()

                pk_match = re.match(r"PRIMARY KEY\s*\((.*?)\)", rest, re.DOTALL)
                if pk_match:
                    primary_key = re.findall(r'"([^"]+)"', pk_match.group(1))
                    continue

                uq_match = re.match(r"UNIQUE\s*\((.*?)\)", rest, re.DOTALL)
                if uq_match:
                    unique.append(re.findall(r'"([^"]+)"', uq_match.group(1)))
                    continue

                chk_match = re.match(r"CHECK\s*\((.*)\)\s*$", rest, re.DOTALL)
                if chk_match:
                    checks.append(chk_match.group(1))
                    continue

                fk_match = re.match(
                    r'FOREIGN KEY\s*\("([^"]+)"\)\s*'
                    r'REFERENCES\s+"([^"]+)"\s*\("([^"]+)"\)\s*'
                    r"ON DELETE\s+(CASCADE|RESTRICT|SET NULL|SET DEFAULT)\s*"
                    r"ON UPDATE\s+(CASCADE|RESTRICT|SET NULL|SET DEFAULT)",
                    rest,
                    re.DOTALL,
                )
                if fk_match:
                    foreign_keys.append(
                        ForeignKey(
                            name=name,
                            column=fk_match.group(1),
                            ref_table=fk_match.group(2),
                            ref_column=fk_match.group(3),
                            on_delete=fk_match.group(4),
                            on_update=fk_match.group(5),
                        )
                    )
                    continue

                raise AssertionError(
                    f"неизвестный вид ограничения в таблице {table_name}: {rest!r}"
                )

            name_match = re.match(r'"([^"]+)"\s+(.*)', entry, re.DOTALL)
            assert name_match, f"не разобрана колонка в {table_name}: {entry!r}"
            column_name = name_match.group(1)
            rest = name_match.group(2).strip()
            type_match = re.match(r"(\w+(?:\s+\w+)*?)(?=\s+(?:GENERATED|NOT NULL|NULL)\b|$)",
                                   rest)
            sql_type = type_match.group(1).strip() if type_match else rest
            nullable = "NOT NULL" not in rest
            identity = "GENERATED" in rest
            columns.append(
                Column(column_name, sql_type, nullable, identity)
            )

        tables[table_name] = Table(
            name=table_name,
            columns=columns,
            primary_key=primary_key,
            unique=unique,
            checks=checks,
            foreign_keys=foreign_keys,
        )

    return tables


@pytest.fixture(scope="session")
def schema_sql() -> str:
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        return f.read()


@pytest.fixture(scope="session")
def ddl_tables(schema_sql: str) -> Dict[str, Table]:
    return parse_schema(schema_sql)


# ---------------------------------------------------------------------
# sql/*.sql
# ---------------------------------------------------------------------

def read_sql(name: str) -> str:
    with open(os.path.join(SQL_DIR, name), encoding="utf-8") as f:
        return f.read()


@pytest.fixture(scope="session")
def analytics_sql() -> str:
    return read_sql("03_аналитические_запросы.sql")
