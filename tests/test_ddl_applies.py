# -*- coding: utf-8 -*-
"""Интеграционный тест: DDL применяется к живой PostgreSQL без ошибок.

Тест требует доступного сервера PostgreSQL 16 и параметров подключения
в переменных окружения. Если сервера нет — тест пропускается, чтобы
не ломать сборку в среде без базы.

    set PGHOST=localhost
    set PGUSER=postgres
    set PGPASSWORD=postgres
    set PGDATABASE=postgres
    pytest tests/test_ddl_applies.py

Схема из schema.sql подставляется под временное имя, поэтому рабочая
схема mmm_production не затрагивается.
"""
from __future__ import annotations

import os
import re

import pytest

psycopg2 = pytest.importorskip("psycopg2")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

CONNECTION = {
    "host": os.environ.get("PGHOST", "localhost"),
    "port": int(os.environ.get("PGPORT", "5432")),
    "user": os.environ.get("PGUSER", "postgres"),
    "password": os.environ.get("PGPASSWORD", "postgres"),
    "dbname": os.environ.get("PGDATABASE", "postgres"),
}


@pytest.fixture(scope="module")
def connection():
    try:
        conn = psycopg2.connect(**CONNECTION)
    except Exception as exc:  # pragma: no cover - зависит от окружения
        pytest.skip(f"PostgreSQL недоступен: {exc}")
    conn.autocommit = True
    yield conn
    conn.close()


@pytest.fixture(scope="module")
def applied(connection, schema_name):
    """Применяет schema.sql под временным именем схемы и отдаёт его."""
    test_schema = "mmm_ddl_test"
    with open(os.path.join(ROOT, "schema.sql"), encoding="utf-8") as f:
        ddl = f.read()
    ddl = ddl.replace(f'"{schema_name}"', f'"{test_schema}"')

    with connection.cursor() as cur:
        cur.execute(f'DROP SCHEMA IF EXISTS "{test_schema}" CASCADE')
        cur.execute(ddl)
    yield test_schema
    with connection.cursor() as cur:
        cur.execute(f'DROP SCHEMA IF EXISTS "{test_schema}" CASCADE')


def test_ddl_applies_without_errors(applied):
    """Схема создаётся целиком — без падений и предупреждений."""
    with psycopg2.connect(**CONNECTION) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT count(*) FROM information_schema.tables
            WHERE table_schema = %s AND table_type = 'BASE TABLE'
            """,
            (applied,),
        )
        assert cur.fetchone()[0] == 16


def test_live_columns_match_model(applied, model):
    """В живой базе ровно те столбцы, что описаны в model.json."""
    problems = []
    with psycopg2.connect(**CONNECTION) as conn, conn.cursor() as cur:
        for name, table in model["tables"].items():
            cur.execute(
                """
                SELECT column_name, data_type, is_nullable
                FROM information_schema.columns
                WHERE table_schema = %s AND table_name = %s
                ORDER BY ordinal_position
                """,
                (applied, name),
            )
            rows = cur.fetchall()
            expected = [c["name"] for c in table["columns"]]
            actual = [r[0] for r in rows]
            if expected != actual:
                problems.append(f"{name}: модель {expected}, база {actual}")
    assert not problems, "расхождение с живой базой:\n" + "\n".join(problems)


def test_live_foreign_keys_resolve(applied, model):
    """Каждый внешний ключ в живой базе указывает на существующий объект."""
    with psycopg2.connect(**CONNECTION) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT tc.table_name, kcu.column_name,
                   ccu.table_name AS ref_table, ccu.column_name AS ref_column
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON kcu.constraint_name = tc.constraint_name
             AND kcu.constraint_schema = tc.constraint_schema
            JOIN information_schema.constraint_column_usage ccu
              ON ccu.constraint_name = tc.constraint_name
             AND ccu.constraint_schema = tc.constraint_schema
            WHERE tc.table_schema = %s AND tc.constraint_type = 'FOREIGN KEY'
            """,
            (applied,),
        )
        rows = cur.fetchall()

    known = set(model["tables"])
    problems = [
        f"{table}.{column} -> {ref_table}.{ref_column}"
        for table, column, ref_table, ref_column in rows
        if ref_table not in known
    ]
    assert not problems, "битые внешние ключи в живой базе:\n" + "\n".join(problems)
    assert len(rows) == 17, f"ожидалось 17 внешних ключей, найдено {len(rows)}"


def test_live_comments_present(applied, model):
    """Комментарии COMMENT ON доехали до базы."""
    with psycopg2.connect(**CONNECTION) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT count(*) FROM pg_description d
            JOIN pg_class c ON c.oid = d.objoid
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = %s AND d.objsubid = 0
            """,
            (applied,),
        )
        table_comments = cur.fetchone()[0]
        cur.execute(
            """
            SELECT count(*) FROM pg_description d
            JOIN pg_class c ON c.oid = d.objoid
            JOIN pg_namespace n ON n.oid = c.relnamespace
            JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum = d.objsubid
            WHERE n.nspname = %s AND d.objsubid > 0 AND NOT a.attisdropped
            """,
            (applied,),
        )
        column_comments = cur.fetchone()[0]

    assert table_comments == 16, f"комментариев к таблицам: {table_comments}, ожидалось 16"
    assert column_comments == 68, f"комментариев к столбцам: {column_comments}, ожидалось 68"
