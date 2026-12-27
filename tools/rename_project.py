# -*- coding: utf-8 -*-
"""Переименование проекта: Toy Electric Cars → Toy Electric Cars.

Меняет по всему репозиторию:
  * название компании «Toy Electric Cars» → «Toy Electric Cars»;
  * имя схемы `tec_production` → `tec_production`;
  * slug репозитория `toy-electric-cars-db` → `toy-electric-cars-db`.

Затем пересобирает производные файлы:
  * `schema.sql` — из `model.json` (tools/generate_schema.py);
  * `examples/*.txt` — из `tools/recorded_results.json` (tools/render_examples.py).

Запуск:
    python tools/rename_project.py
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

OLD_BRAND = "Toy Electric Cars"
NEW_BRAND = "Toy Electric Cars"

OLD_SCHEMA = "tec_production"
NEW_SCHEMA = "tec_production"

OLD_SLUG = "toy-electric-cars-db"
NEW_SLUG = "toy-electric-cars-db"

#: Расширения файлов, в которых ищем и заменяем.
SUFFIXES = (".py", ".md", ".json", ".sql", ".txt", ".toml", ".yml", ".mmd", ".cfg", ".ini")

#: Куда не лезем.
SKIP_DIRS = {".git", "fonts", "__pycache__", ".pytest_cache", ".ruff_cache"}


def iter_files():
    """Все текстовые файлы репозитория, кроме служебных папок."""
    for root, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            if name.endswith(SUFFIXES):
                yield Path(root) / name


def substitute(text: str) -> str:
    """Замены в одном тексте. Порядок важен: сначала схема, потом бренд."""
    text = text.replace(OLD_SCHEMA, NEW_SCHEMA)
    text = text.replace(OLD_BRAND, NEW_BRAND)
    text = text.replace(OLD_SLUG, NEW_SLUG)
    return text


def main() -> int:
    changed = []

    for path in iter_files():
        original = path.read_text(encoding="utf-8")
        updated = substitute(original)
        if updated != original:
            path.write_text(updated, encoding="utf-8", newline="\n")
            changed.append(path.relative_to(ROOT))

    print(f"обновлено файлов: {len(changed)}")
    for path in changed:
        print(f"  {path}")

    # Пересобрать производные файлы: DDL и записанные примеры.
    for script in ("tools/generate_schema.py", "tools/render_examples.py"):
        print(f"\n$ python {script}")
        result = subprocess.run(
            [sys.executable, "-X", "utf8", script],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        print(result.stdout.strip()[-500:] or "(без вывода)")
        if result.returncode != 0:
            print(result.stderr.strip()[-500:], file=sys.stderr)
            return result.returncode

    # Контроль: старое имя не должно остаться.
    left = []
    for path in iter_files():
        text = path.read_text(encoding="utf-8")
        if OLD_BRAND in text or OLD_SCHEMA in text or OLD_SLUG in text:
            left.append(str(path.relative_to(ROOT)))
    if left:
        print("\nОСТАЛИСЬ старые упоминания:", file=sys.stderr)
        for path in left:
            print(f"  {path}", file=sys.stderr)
        return 1

    print("\nстарых упоминаний не осталось")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
