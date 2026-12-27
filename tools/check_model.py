# -*- coding: utf-8 -*-
"""Проверка модели: model.json против живой схемы PostgreSQL.

Сверяет число столбцов и точные имена столбцов каждой из 16 таблиц
в живой базе с model.json. Нужен после ручных правок схемы, чтобы
убедиться, что модель и база не разъехались. В отличие от тестов
(tests/), этот скрипт подключается к живому серверу.

Запуск:
    set PGHOST=localhost
    set PGUSER=postgres
    set PGPASSWORD=postgres
    set PGDATABASE=postgres
    python tools/check_model.py
    python tools/check_model.py --schema tec_production
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
MODEL_PATH = os.path.join(ROOT, "model.json")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--schema",
        default=None,
        help="имя схемы (по умолчанию — из model.json)",
    )
    args = parser.parse_args()

    import psycopg2

    with open(MODEL_PATH, encoding="utf-8") as f:
        model = json.load(f)
    schema = args.schema or model["schema"]

    connection = psycopg2.connect(
        host=os.environ.get("PGHOST", "localhost"),
        port=int(os.environ.get("PGPORT", "5432")),
        user=os.environ.get("PGUSER", "postgres"),
        password=os.environ.get("PGPASSWORD", "postgres"),
        dbname=os.environ.get("PGDATABASE", "postgres"),
    )

    print(f"схема: {schema}")
    print(f"{'таблица':21} | {'модель':>7} | {'база':>5} | статус")
    print("-" * 58)

    mismatches = 0
    with connection.cursor() as cur:
        for name, table in model["tables"].items():
            cur.execute(
                """
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = %s AND table_name = %s
                ORDER BY ordinal_position
                """,
                (schema, name),
            )
            actual = [row[0] for row in cur.fetchall()]
            expected = [column["name"] for column in table["columns"]]
            ok = actual == expected
            if not ok:
                mismatches += 1
            status = "OK" if ok else "РАСХОЖДЕНИЕ"
            print(f"{name:21} | {len(expected):7} | {len(actual):5} | {status}")
            if not ok:
                print(f"    модель: {expected}")
                print(f"    база  : {actual}")

    connection.close()
    print(f"\nрасхождений: {mismatches}")
    return 0 if mismatches == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
