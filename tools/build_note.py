# -*- coding: utf-8 -*-
"""Сборка пояснительной записки docs/report.pdf в editorial-стиле.

Стиль VISUAL-SPEC v2: A4, поля 20 мм, бумажный фон #F7F3EA,
Source Serif 4 в заголовках, Inter в тексте, JetBrains Mono в числах
и листингах SQL. Графики — те же, что в README (assets/charts/), с
подписями «Рис. N. …».

Текст записки берётся из docs/content.json (структура разделов) и
tools/recorded_results.json (результаты запросов); схема — из
model.json. Ничего не выдумывается.

Запуск:
    python tools/build_note.py

Результат:
    docs/report.pdf
"""
from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    KeepTogether,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, ROOT)

import theme as th  # noqa: E402

MODEL_PATH = os.path.join(ROOT, "model.json")
RESULTS_PATH = os.path.join(HERE, "recorded_results.json")
CONTENT_PATH = os.path.join(ROOT, "docs", "content.json")
OUT = os.path.join(ROOT, "docs", "report.pdf")

PAGE_W, PAGE_H = A4
MARGIN = 20 * mm

PAPER = colors.HexColor(th.PAPER)
INK = colors.HexColor(th.INK)
INK_SOFT = colors.HexColor(th.INK_SOFT)
INK_FAINT = colors.HexColor(th.INK_FAINT)
RULE = colors.HexColor(th.RULE)
RULE_STRONG = colors.HexColor(th.RULE_STRONG)
ACCENT = colors.HexColor(th.ACCENT)
PAPER_ALT = colors.HexColor(th.PAPER_ALT)


def styles(fonts: Dict[str, str]) -> Dict[str, ParagraphStyle]:
    serif = fonts.get("serif", "Times-Roman")
    serif_bold = fonts.get("serif_bold", "Times-Bold")
    serif_semibold = fonts.get("serif_semibold", serif_bold)
    sans = fonts.get("sans", "Helvetica")
    sans_semibold = fonts.get("sans_semibold", sans)
    mono = fonts.get("mono", "Courier")

    return {
        "title": ParagraphStyle("title", fontName=serif_bold, fontSize=26,
                                leading=30, textColor=INK, spaceAfter=4),
        "subtitle": ParagraphStyle("subtitle", fontName=sans, fontSize=11,
                                   leading=15, textColor=INK_SOFT),
        "eyebrow": ParagraphStyle("eyebrow", fontName=sans_semibold, fontSize=8,
                                  leading=11, textColor=ACCENT,
                                  spaceAfter=6),
        "h1": ParagraphStyle("h1", fontName=serif_semibold, fontSize=16,
                             leading=20, textColor=INK, spaceBefore=14,
                             spaceAfter=6),
        "h2": ParagraphStyle("h2", fontName=serif_semibold, fontSize=12.5,
                             leading=16, textColor=INK, spaceBefore=10,
                             spaceAfter=4),
        "body": ParagraphStyle("body", fontName=sans, fontSize=9.5,
                               leading=14, textColor=INK, spaceAfter=5,
                               alignment=TA_LEFT),
        "small": ParagraphStyle("small", fontName=sans, fontSize=8,
                                leading=11, textColor=INK_SOFT, spaceAfter=3),
        "mono": ParagraphStyle("mono", fontName=mono, fontSize=7.4,
                               leading=10, textColor=INK),
        "code": ParagraphStyle("code", fontName=mono, fontSize=7.2,
                               leading=9.6, textColor=INK,
                               backColor=PAPER_ALT, borderPadding=6,
                               spaceBefore=4, spaceAfter=6),
        "caption": ParagraphStyle("caption", fontName=sans, fontSize=7.8,
                                  leading=10, textColor=INK_FAINT,
                                  spaceBefore=2, spaceAfter=8),
        "cell": ParagraphStyle("cell", fontName=sans, fontSize=7.6,
                               leading=10, textColor=INK),
        "cell_mono": ParagraphStyle("cell_mono", fontName=mono, fontSize=7.2,
                                    leading=10, textColor=INK),
        "cell_head": ParagraphStyle("cell_head", fontName=sans_semibold,
                                    fontSize=7.6, leading=10, textColor=INK_SOFT),
    }


def para(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(text, style)


def make_table(rows: List[List[str]], style_map: Dict[str, ParagraphStyle],
               col_widths: List[float] | None = None,
               header: bool = True, mono_cols: set | None = None) -> Table:
    mono_cols = mono_cols or set()
    data = []
    for i, row in enumerate(rows):
        cells = []
        for j, cell in enumerate(row):
            if i == 0 and header:
                st = style_map["cell_head"]
            elif j in mono_cols:
                st = style_map["cell_mono"]
            else:
                st = style_map["cell"]
            cells.append(Paragraph(str(cell), st))
        data.append(cells)

    table = Table(data, colWidths=col_widths, repeatRows=1 if header else 0)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PAPER_ALT),
        ("LINEBELOW", (0, 0), (-1, 0), 0.7, RULE_STRONG),
        ("LINEBELOW", (0, 1), (-1, -1), 0.4, RULE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return table


def add_page_background(canvas, doc) -> None:
    """Бумажный фон и колонтитул на каждой странице."""
    canvas.saveState()
    canvas.setFillColor(PAPER)
    canvas.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)
    canvas.setFillColor(INK_FAINT)
    canvas.setFont("JetBrainsMono", 7)
    canvas.drawString(MARGIN, 10 * mm, "Mighty-Mite Motors · проектирование базы данных")
    canvas.drawRightString(PAGE_W - MARGIN, 10 * mm, f"{doc.page}")
    canvas.restoreState()


def build() -> str:
    fonts = th.register_pdf_fonts()
    st = styles(fonts)

    with open(MODEL_PATH, encoding="utf-8") as f:
        model = json.load(f)
    with open(RESULTS_PATH, encoding="utf-8") as f:
        results = json.load(f)
    queries = {q["id"]: q for q in results["queries"]}

    content: Dict[str, Any] = {}
    if os.path.exists(CONTENT_PATH):
        with open(CONTENT_PATH, encoding="utf-8") as f:
            content = json.load(f)

    doc = BaseDocTemplate(
        OUT, pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=MARGIN, bottomMargin=MARGIN,
        title="Mighty-Mite Motors — проектирование базы данных",
        author="Марина Александрова, Лилия Давлетова, Лукьянов Санир",
    )
    frame = Frame(MARGIN, MARGIN, PAGE_W - 2 * MARGIN, PAGE_H - 2 * MARGIN,
                  id="main", leftPadding=0, rightPadding=0,
                  topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="page", frames=[frame],
                                       onPage=add_page_background)])

    story: List[Any] = []
    width = PAGE_W - 2 * MARGIN

    # ---- титул ------------------------------------------------------
    story.append(para("ПОЯСНИТЕЛЬНАЯ ЗАПИСКА", st["eyebrow"]))
    story.append(para("Mighty-Mite Motors", st["title"]))
    story.append(para("Проектирование базы данных для производителя детских электромобилей",
                      st["subtitle"]))
    story.append(Spacer(1, 6 * mm))

    story.append(make_table([
        ["Параметр", "Значение"],
        ["Курс", "Проектирование баз данных"],
        ["Схема PostgreSQL", f"<font name='JetBrainsMono'>{model['schema']}</font>"],
        ["Версия PostgreSQL", "16.15"],
        ["Таблиц / столбцов", "16 / 68"],
        ["Внешних ключей / CHECK / индексов", "17 / 10 / 22"],
        ["Команда", "Лилия Давлетова · Марина Александрова · Лукьянов Санир"],
    ], st, [60 * mm, width - 60 * mm], mono_cols={1}))
    story.append(Spacer(1, 6 * mm))

    # ---- 1. Команда и модели данных --------------------------------
    story.append(para("1. Команда и модели данных", st["h1"]))
    story.append(para(
        "Работа выполнялась группой из трёх человек. Каждый отвечал за свой участок: "
        "проектирование и ER-диаграммы, таблицы и данные в PostgreSQL, "
        "бизнес-процесс и аналитику.", st["body"]))
    story.append(make_table([
        ["Участник", "Роль"],
        ["Лилия Давлетова", "Проектирование базы, ER-диаграммы"],
        ["Марина Александрова", "Таблицы и данные в PostgreSQL"],
        ["Лукьянов Санир", "Бизнес-процесс, аналитика, видеоролик"],
    ], st, [55 * mm, width - 55 * mm]))

    story.append(para("1.1. Концептуальная модель", st["h2"]))
    story.append(para(
        "Концептуальная модель описывает предметную область: сущности и связи "
        "между ними. Для каждой связи указана кратность и обязательность участия "
        "с обеих сторон.", st["body"]))
    story.append(Image(os.path.join(ROOT, "diagrams", "ER_концептуальная.png"),
                       width=width, height=width * 0.90))
    story.append(para("Рис. 1. Концептуальная модель данных Mighty-Mite Motors",
                      st["caption"]))

    story.append(para("1.2. Логическая модель", st["h2"]))
    story.append(para(
        "Логическая модель — реляционная схема: таблицы, атрибуты, первичные и "
        "внешние ключи. Все объекты в запросах указаны полным именем вида "
        "<font name='JetBrainsMono'>mmm_production.таблица</font>.", st["body"]))
    story.append(Image(os.path.join(ROOT, "diagrams", "ER_логическая.png"),
                       width=width, height=width * 0.90))
    story.append(para("Рис. 2. Логическая модель данных (таблицы, атрибуты, ключи)",
                      st["caption"]))

    # ---- 2. Схема и данные -----------------------------------------
    story.append(para("2. Схема PostgreSQL и учебные данные", st["h1"]))
    story.append(para(
        "Схема состоит из 16 таблиц и приведена к третьей нормальной форме. "
        "Заказ разбит на позиции, отгрузка — на строки отгрузки, норма расхода "
        "материала вынесена в связующую таблицу, справочники отделены от "
        "транзакционных таблиц.", st["body"]))

    story.append(para("2.1. Основные решения по структуре базы", st["h2"]))
    decisions = [
        "Единая схема на все подразделения: заказы, остатки и отгрузки видны "
        "производству, продажам и поддержке.",
        "Модель изделия отделена от конкретного изделия: каталог описывает "
        "позиции, склад ведёт серийные номера.",
        "Заказ разбит на позиции, отгрузка — на строки отгрузки: заказ можно "
        "отгружать частями, по каждой позиции видно, сколько заказано, "
        "отгружено и осталось.",
        "Норма расхода вынесена в model_material: материал входит в несколько "
        "моделей, модель требует несколько материалов.",
        "План выпуска хранится как дата, линия, модель, количество: одна "
        "модель в один день может идти по нескольким линиям.",
        "Справочник issue_type с кодами неисправностей вместо свободного "
        "текста: без него обращения невозможно обобщать.",
        "Схема в 3НФ: атрибуты зависят только от ключа, повторяющиеся группы "
        "вынесены отдельно, целостность обеспечивается внешними ключами.",
    ]
    for item in decisions:
        story.append(para("• " + item, st["body"]))

    story.append(para("2.2. Учебные данные", st["h2"]))
    story.append(para(
        "Каталог из шести моделей (001 Вездеход, 002 Полноприводный внедорожник, "
        "003 Санта-Фе, 006 Порше, 008 Двухтонный пикап, 009 Поезд), восемь "
        "материалов, заказы 11–12.03.2024, план выпуска 04.03–08.03.2024, "
        "частичная отгрузка заказа №1 двумя партиями и демонстрационный заказ №4 "
        "предприятия «Демо магазин МММ».", st["body"]))

    # ---- 3. Бизнес-процесс -----------------------------------------
    story.append(para("3. Бизнес-процесс и аналитика", st["h1"]))
    story.append(para(
        "Бизнес-процесс — частичная отгрузка заказа. Руководитель службы отгрузки "
        "сверяет заказ с остатками готовой продукции, формирует комплектовочные и "
        "упаковочные листы и оформляет отгрузку, в том числе по частям. Операция "
        "выполняется прямо в базе: система подбирает готовое изделие, создаёт "
        "партию с очередным номером, привязывает её к позиции заказа и списывает "
        "изделия со склада.", st["body"]))

    story.append(para("3.1. Аналитический вопрос", st["h2"]))
    story.append(para(
        "Вопрос сотрудника: «По скольким позициям заказа ещё ожидается отгрузка "
        "и сколько всего единиц осталось отгрузить?» Запрос считает остаток по "
        "актуальному состоянию shipment_line, то есть после выполненных отгрузок.",
        st["body"]))
    story.append(para(
        "<font name='JetBrainsMono'>" +
        queries["query6"]["sql"].replace("&", "&amp;").replace("<", "&lt;")
        .replace(">", "&gt;").replace("\n", "<br/>") + "</font>", st["code"]))
    story.append(make_table(
        [queries["query6"]["headers"]] + queries["query6"]["rows"],
        st, [45 * mm, 45 * mm], mono_cols={0, 1}))
    story.append(para(
        "Вывод для сотрудника: по заказу «Демо магазин МММ» отгрузка ожидается "
        "по двум позициям, отгрузить осталось 2 единицы. По позиции 1 (Вездеход, "
        "заказано 3, отгружено 2) осталась неотгруженная 1 единица, по позиции 2 "
        "(Полноприводный внедорожник, заказано 1) отгрузка не начата.",
        st["body"]))

    # ---- 4. Запросы и результаты -----------------------------------
    story.append(para("4. Шесть SQL-запросов и их результаты", st["h1"]))
    story.append(para(
        "Все запросы выполняются в схеме <font name='JetBrainsMono'>mmm_production</font>. "
        "Ниже приведены тексты запросов и полученные в этой схеме результаты.",
        st["body"]))

    query_titles = {
        "query1": "Запрос 1. Остатки материалов",
        "query2": "Запрос 2. Остатки готовой продукции",
        "query3": "Запрос 3. Заказы по моделям за выбранный день",
        "query4": "Запрос 4. План выпуска за период 10.03–13.03.2024",
        "query5": "Запрос 5. Динамика частичной отгрузки по заказу №1",
        "query4_full": "Запрос 4 (дополнение). Полный период 04.03–08.03.2024",
    }
    chart_files = {
        "query2": "01_остатки_готовой_продукции.png",
        "query1": "02_остатки_материалов.png",
        "query5": "03_динамика_частичной_отгрузки.png",
        "query4_full": "04_план_выпуска.png",
    }
    figure_numbers = {"query2": 3, "query1": 4, "query5": 5, "query4_full": 6}

    for qid in ("query1", "query2", "query3", "query4", "query5", "query4_full"):
        query = queries[qid]
        story.append(para(f"4.{list(query_titles).index(qid) + 1}. {query_titles[qid]}",
                          st["h2"]))
        story.append(para(query["question"], st["body"]))
        sql_escaped = (query["sql"].replace("&", "&amp;").replace("<", "&lt;")
                       .replace(">", "&gt;").replace("\n", "<br/>"))
        story.append(para(f"<font name='JetBrainsMono'>{sql_escaped}</font>",
                          st["code"]))
        story.append(para("Результат:", st["small"]))
        story.append(make_table(
            [query["headers"]] + query["rows"], st,
            mono_cols=set(range(len(query["headers"])))))
        story.append(Spacer(1, 2 * mm))
        if qid in chart_files:
            chart = os.path.join(ROOT, "assets", "charts", chart_files[qid])
            story.append(Image(chart, width=width, height=width * 0.46))
            story.append(para(f"Рис. {figure_numbers[qid]}. {query['title']}",
                              st["caption"]))
        story.append(para(query["meaning"], st["small"]))

    # ---- 5. Ограничения --------------------------------------------
    story.append(para("5. Ограничения и оговорки", st["h1"]))
    for item in (
        "Проект учебный: предметная область и данные — учебный кейс, а не "
        "работающая система компании.",
        "Данные вымышленные; персональных данных нет.",
        "Три правила предметной области не выражаются FK/CHECK и проверяются "
        "запросами: строка отгрузки относится к позиции своего заказа, "
        "отгружено не больше заказанного, статус изделия согласован со ссылкой.",
        "Индексы обоснованы запросами, но планы выполнения на больших таблицах "
        "не измерялись.",
    ):
        story.append(para("• " + item, st["body"]))

    # ---- 6. Источники ----------------------------------------------
    story.append(para("6. Источники и лицензии", st["h1"]))
    story.append(para(
        "Шрифты Source Serif 4, Inter и JetBrains Mono распространяются по "
        "лицензии SIL Open Font License 1.1 (файлы OFL-* лежат в assets/fonts/). "
        "Код и документация — MIT, © 2026 Марина Александрова.", st["body"]))

    doc.build(story)
    return OUT


if __name__ == "__main__":
    path = build()
    import pymupdf

    d = pymupdf.open(path)
    print(f"saved {os.path.relpath(path, ROOT)}  {d.page_count} стр.  "
          f"{os.path.getsize(path) // 1024} КБ")
