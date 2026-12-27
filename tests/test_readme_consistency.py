# -*- coding: utf-8 -*-
"""README должен описывать реальные артефакты: числа в нём совпадают
с model.json и schema.sql, а все внутренние ссылки существуют."""
from __future__ import annotations

import os
import re

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

#: Английский README — основной, русский лежит в docs/ (как в остальных
#: репозиториях портфолио).
README_FILES = ("README.md", "docs/README.ru.md")

#: Баннеры: основной и русский.
BANNERS = {
    "README.md": "assets/banner.png",
    "docs/README.ru.md": "../assets/banner.ru.png",
}


def read(name: str) -> str:
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return f.read()


def is_russian(name: str) -> bool:
    return name.endswith(".ru.md")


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
    """Числа в плашке README совпадают с model.json."""
    content = read(name)
    expected = {
        "tables": stats["tables"],
        "columns": stats["columns"],
        "fks": stats["fks"],
        "indexes": stats["indexes"],
    }
    labels = {
        "tables": r"таблиц|tables",
        "columns": r"столбцов|columns",
        "fks": r"внешних ключей|foreign keys",
        "indexes": r"индексов|индекса|indexes",
    }
    for key, label in labels.items():
        # Плашка: <strong>16</strong><br>tables
        pattern = rf"<strong>(\d+)</strong><br>\s*(?:{label})"
        match = re.search(pattern, content, re.IGNORECASE)
        assert match, f"{name}: не найден показатель {key}"
        assert int(match.group(1)) == expected[key], (
            f"{name}: {key} = {match.group(1)}, а модель даёт {expected[key]}"
        )


@pytest.mark.parametrize("name", README_FILES)
def test_readme_links_exist(name):
    """Все локальные ссылки README ведут в существующие файлы."""
    content = read(name)
    base = os.path.dirname(os.path.join(ROOT, name))
    links = re.findall(r"\]\(([^)]+)\)", content)
    links += re.findall(r'href="([^"]+)"', content)
    broken = []
    for link in links:
        if link.startswith(("http://", "https://", "#", "mailto:")):
            continue
        target = link.split("#")[0]
        if not target:
            continue
        if not os.path.exists(os.path.normpath(os.path.join(base, target))):
            broken.append(target)
    assert not broken, f"{name}: битые ссылки: {sorted(set(broken))}"


@pytest.mark.parametrize("name", README_FILES)
def test_readme_mentions_course_and_team(name):
    """README честно называет учебный характер и состав команды."""
    content = read(name)
    if is_russian(name):
        assert "Проектирование баз данных" in content
        assert "учебн" in content.lower()
        assert "втроём" in content
        for member in ("Лилия", "Санир"):
            assert member in content, f"{name}: нет участника {member}"
    else:
        assert "Database Design" in content or "database design" in content
        assert "course project" in content.lower()
        for member in ("Liya", "Sanir"):
            assert member in content, f"{name}: нет участника {member}"


@pytest.mark.parametrize("name", README_FILES)
def test_readme_fits_visual_limits(name):
    """README укладывается в рамки VISUAL-SPEC: H2, картинки, таблицы.

    Формат — витрина в стиле KroJIak: тёмный баннер, галерея реальных
    скриншотов, таблицы-возможности. Поэтому лимиты мягче прежних.
    """
    content = read(name)
    lines = content.splitlines()
    assert len(lines) <= 210, f"{name}: {len(lines)} строк (лимит 210)"
    h2 = re.findall(r"^## (.+)$", content, re.MULTILINE)
    assert 6 <= len(h2) <= 8, f"{name}: {len(h2)} разделов H2 (нужно 6–8)"
    images = [m for m in re.findall(r'<img\b[^>]*src="([^"]+)"', content)
              if not m.startswith("http")]
    assert 5 <= len(images) <= 10, f"{name}: {len(images)} картинок (нужно 5–10)"
    table_lines = sum(1 for line in lines if line.strip().startswith("|"))
    assert table_lines <= 20, f"{name}: {table_lines} строк таблиц (лимит 20)"


def test_license_is_last_section():
    """Лицензия — последняя строка README, после «О проекте»/«Context»."""
    for name in README_FILES:
        content = read(name)
        tail = content.rstrip().splitlines()[-1]
        assert "MIT" in tail or "LICENSE" in tail, f"{name}: последняя строка не про лицензию"
        about = content.rfind("## О проекте") if is_russian(name) else content.rfind("## Context")
        if about < 0 and is_russian(name):
            about = content.rfind("## Контекст")
        assert about > 0, f"{name}: нет раздела о проекте"
        assert content.rfind("MIT") > about, f"{name}: лицензия не в конце"


@pytest.mark.parametrize("name", README_FILES)
def test_banner_is_first_local_image(name):
    """Шапка: баннер — первое локальное изображение README."""
    content = read(name)
    images = re.findall(r'<img\b[^>]*src="([^"]+)"', content)
    local = [src for src in images if not src.startswith("http")]
    assert local, f"{name}: нет локальных изображений"
    first = local[0].lstrip("./")
    assert first == BANNERS[name].lstrip("./"), f"{name}: первый локальный img — {local[0]}"


@pytest.mark.parametrize("name", README_FILES)
def test_language_switcher_present(name):
    """В README есть переключатель языков."""
    content = read(name)
    assert "googletranslate" in content, f"{name}: нет переключателя языков"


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
        "theme.py",
        "pyproject.toml",
    ):
        assert os.path.exists(os.path.join(ROOT, path)), f"нет {path}"
        assert os.path.getsize(os.path.join(ROOT, path)) > 0, f"пустой {path}"


def test_theme_fonts_and_licences_present():
    """Шрифты темы лежат в assets/fonts/ вместе с OFL-лицензиями."""
    fonts_dir = os.path.join(ROOT, "assets", "fonts")
    for name in (
        "SourceSerif4-Regular.otf",
        "SourceSerif4-Semibold.otf",
        "SourceSerif4-Bold.otf",
        "Inter-Regular.ttf",
        "Inter-SemiBold.ttf",
        "Inter-Bold.ttf",
        "JetBrainsMono-Regular.ttf",
        "OFL-Inter.txt",
        "OFL-JetBrainsMono.txt",
    ):
        path = os.path.join(fonts_dir, name)
        assert os.path.exists(path), f"нет assets/fonts/{name}"
        assert os.path.getsize(path) > 0, f"пустой assets/fonts/{name}"


def test_theme_registers_fonts():
    """theme.py из корня репозитория находит шрифты и регистрирует семейства."""
    import theme as th

    families = th.register_fonts()
    assert families["serif"] == "Source Serif 4", families
    assert families["sans"] == "Inter", families
    assert families["mono"] == "JetBrains Mono", families


def test_og_banner_is_1280x640():
    from PIL import Image

    path = os.path.join(ROOT, "assets", "og-banner.png")
    size = Image.open(path).size
    assert size == (1280, 640), f"OG-баннер {size}, нужен 1280x640"
    assert os.path.getsize(path) < 1024 * 1024, "OG-баннер больше 1 МБ"


def test_no_dark_theme_leftovers():
    """Палитра v1 (тёмная) не должна вернуться в генераторы графиков."""
    for name in ("tools/make_charts.py", "tools/make_pipeline.py",
                 "tools/render_diagrams.py", "tools/make_og_banner.py"):
        with open(os.path.join(ROOT, name), encoding="utf-8") as f:
            content = f.read()
        for old in ("#0B1220", "#6366F1", "#22D3EE", "#131C2E"):
            assert old not in content, f"{name}: остался цвет старой палитры {old}"
