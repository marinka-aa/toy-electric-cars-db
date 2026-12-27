<p align="right">
  <img alt="English" src="https://img.shields.io/badge/English-111111?style=for-the-badge&logo=googletranslate&logoColor=white">
  <a href="../README.md"><img alt="Русский" src="https://img.shields.io/badge/%D0%A0%D1%83%D1%81%D1%81%D0%BA%D0%B8%D0%B9-c2410c?style=for-the-badge&logo=googletranslate&logoColor=white"></a>
</p>

<p align="center">
  <br>
  <img src="../assets/banner.png" alt="Toy Electric Cars — проектирование базы данных" width="100%">
</p>

# Toy Electric Cars — проектирование базы данных

**Одна производственная база для производителя детских электромобилей.**

<p align="center">
  <img alt="PostgreSQL" src="https://img.shields.io/badge/%D0%B1%D0%B0%D0%B7%D0%B0-%D0%94%D0%B0%D0%BD%D0%BD%D1%8B%D0%B5-PostgreSQL%2016-4169e1?style=for-the-badge&logo=postgresql&logoColor=white">
  <img alt="Python" src="https://img.shields.io/badge/%D0%B8%D0%BD%D1%81%D1%82%D1%80%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D1%8B-Python%203.11%2B-3776ab?style=for-the-badge&logo=python&logoColor=white">
  <img alt="Mermaid" src="https://img.shields.io/badge/%D0%B4%D0%B8%D0%B0%D0%B3%D1%80%D0%B0%D0%BC%D0%BC%D1%8B-Mermaid-8b5cf6?style=for-the-badge&logo=mermaid&logoColor=white">
  <img alt="pytest" src="https://img.shields.io/badge/%D1%82%D0%B5%D1%81%D1%82%D1%8B-pytest-2f7a57?style=for-the-badge&logo=pytest&logoColor=white">
  <img alt="Курсовой проект" src="https://img.shields.io/badge/%D0%BF%D1%80%D0%BE%D0%B5%D0%BA%D1%82-%D0%BA%D1%83%D1%80%D1%81%D0%BE%D0%B2%D0%BE%D0%B9-111111?style=for-the-badge">
  <img alt="MIT License" src="https://img.shields.io/badge/%D0%BB%D0%B8%D1%86%D0%B5%D0%BD%D0%B7%D0%B8%D1%8F-MIT-16a34a?style=for-the-badge">
</p>

<p align="center">
  <a href="#что-это">Что это</a> ·
  <a href="#галерея">Галерея</a> ·
  <a href="#возможности">Возможности</a> ·
  <a href="#архитектура">Архитектура</a> ·
  <a href="#запросы">Запросы</a> ·
  <a href="#как-запустить">Как запустить</a> ·
  <a href="#контекст">Контекст</a>
</p>

> [!NOTE]
> Курсовой проект по проектированию баз данных. Данные вымышленные; схема, DDL и запросы — настоящие, и их проверяют тесты.

<div align="center">
<table align="center">
  <tr>
    <td align="center"><strong>16</strong><br>таблиц</td>
    <td align="center"><strong>68</strong><br>столбцов</td>
    <td align="center"><strong>17</strong><br>внешних ключей</td>
    <td align="center"><strong>22</strong><br>индекса</td>
    <td align="center"><strong>6</strong><br>аналитических запросов</td>
  </tr>
</table>
</div>

## Что это

**Toy Electric Cars** — проектирование базы данных PostgreSQL для производителя детских электромобилей. Схема покрывает всю производственную цепочку: от каталога моделей и сборочной линии до склада и частичных отгрузок. Проект учебный, делали втроём.

Курс «Проектирование баз данных». Команда из трёх человек.

Проектирование покрывает весь путь:

- **Каталог** → `model`, `material`, `model_material` — производственная модель как набор детских электромобилей, у каждого свой серийный номер и свой маршрут сборки.
- **Продажи** → `retailer`, `sales_order`, `order_line` — заказ разбит на шапку и позиции, поэтому в одном заказе может быть несколько моделей в разных количествах.
- **Производство** → `assembly_line`, `production_plan`, `prototype` — план по каждой модели, маршрут по каждому прототипу и сами сборочные операции.
- **Склад** → `finished_unit`, `material` — готовый детский электромобиль либо лежит на полке (`in_stock`), либо уже отгружен.
- **Отгрузки** → `shipment`, `shipment_line` — отгрузки идут партиями, и одна позиция заказа может уехать несколькими партиями.
- **Сервис и неисправности** → `product_issue`, `issue_type`, `test` — что ломается, на каком серийном номере и что по этому поводу делать.

Всё держится на одном источнике правды. `model.json` описывает таблицы, столбцы, типы, ключи, `CHECK`-ограничения и индексы; `schema.sql` и обе ER-диаграммы генерируются из него скриптами `tools/generate_schema.py` и `tools/gen_mermaid.py`. DDL руками не правится: правка в одном месте разъезжается с диаграммами и тестами, а так они совпадают по построению.

## Галерея

<p align="center"><sub>Схема и конвейер</sub></p>

<table>
  <tr>
    <td colspan="2">
      <img src="../assets/pipeline.png" alt="Конвейер: заказ → производство → склад → отгрузка" width="100%">
    </td>
  </tr>
  <tr>
    <td colspan="2" align="center">Конвейер: продажи → производство → склад → отгрузка, связан общими model_id, order_id и unit_id</td>
  </tr>
  <tr>
    <td>
      <img src="../diagrams/ER_логическая.png" alt="Логическая ER-диаграмма" width="100%">
    </td>
    <td>
      <img src="../diagrams/ER_концептуальная.png" alt="Концептуальная ER-диаграмма" width="100%">
    </td>
  </tr>
  <tr>
    <td align="center">Логическая модель: 16 таблиц, ключи и связи</td>
    <td align="center">Концептуальная модель: сущности и их отношения</td>
  </tr>
</table>

<p align="center"><sub>Аналитические запросы</sub></p>

<table>
  <tr>
    <td>
      <img src="../assets/charts/01_остатки_готовой_продукции.png" alt="Остатки готовой продукции" width="100%">
    </td>
    <td>
      <img src="../assets/charts/02_остатки_материалов.png" alt="Остатки материалов" width="100%">
    </td>
  </tr>
  <tr>
    <td align="center">Запрос 2: остатки готовой продукции по моделям</td>
    <td align="center">Запрос 1: остатки материалов против точки заказа</td>
  </tr>
  <tr>
    <td>
      <img src="../assets/charts/03_динамика_частичной_отгрузки.png" alt="Динамика частичной отгрузки" width="100%">
    </td>
    <td>
      <img src="../assets/charts/04_план_выпуска.png" alt="План выпуска" width="100%">
    </td>
  </tr>
  <tr>
    <td align="center">Запрос 5: динамика частичной отгрузки</td>
    <td align="center">Запрос 4: план выпуска по дням</td>
  </tr>
</table>

## Возможности

<table>
  <tr>
    <td width="33%"><strong>Каталог</strong><br>Производственная модель, серийные номера детских электромобилей, маршрут сборки, материалы и их нормы по моделям.</td>
    <td width="33%"><strong>Заказы</strong><br>Шапка и позиции, продавец, статус и дата заказа. Позиция несёт модель, количество и цену.</td>
    <td width="33%"><strong>Производство</strong><br>План по модели и дате, маршруты прототипов, сборочные линии со своей длительностью и мощностью.</td>
  </tr>
  <tr>
    <td width="33%"><strong>Склад</strong><br>Готовые изделия со статусом <code>in_stock</code> или <code>shipped</code>, остатки материалов и точки заказа.</td>
    <td width="33%"><strong>Отгрузки</strong><br>Шапка отгрузки плюс строки: одна партия везёт несколько позиций, одна позиция может уехать несколькими партиями.</td>
    <td width="33%"><strong>Сервис</strong><br>Неисправности по серийному номеру, типы неисправностей и проверка, которую требует каждый тип.</td>
  </tr>
  <tr>
    <td width="33%"><strong>3НФ</strong><br>Нет повторяющихся групп, нет вычисляемых атрибутов, каждый неключевой атрибут зависит от всего ключа.</td>
    <td width="33%"><strong>Явные действия ссылочной целостности</strong><br>У всех 17 внешних ключей задан <code>ON DELETE</code>: CASCADE там, где строка без родителя не существует, RESTRICT для справочников, SET NULL в одном месте.</td>
    <td width="33%"><strong>Индексы</strong><br>По одному на каждый внешний ключ — PostgreSQL сам их не создаёт — плюс составные и отчётные поверх.</td>
  </tr>
</table>

## Архитектура

```mermaid
flowchart LR
  M["model.json<br/>источник правды"] --> S["schema.sql"]
  M --> D["diagrams/*.mmd"]
  M --> Q["sql/03_аналитические_запросы.sql"]
  S --> E["examples/*.txt<br/>записанный вывод"]
  Q --> E
  M --> T["tests"]
  S --> T
  D --> T
```

| Слой | Где живёт |
|-------|-----------|
| Источник правды | `model.json` — таблицы, столбцы, ключи, ограничения, индексы |
| DDL | `schema.sql` — собирается `tools/generate_schema.py` |
| Диаграммы | `diagrams/*.mmd` → `.png`, собираются `tools/gen_mermaid.py` |
| Аналитический SQL | `sql/03_аналитические_запросы.sql` — шесть запросов |
| Записанный вывод | `examples/*.txt` — реальный вывод, лежит в репозитории для сверки |
| Проверки | `tests/` — 51 тест на модель, DDL, запросы, диаграммы и README |

Схема чисто применяется к PostgreSQL 16, запросы на ней выполнялись, а их фактический вывод лежит рядом с SQL — так числа в репозитории можно проверить, а не поверить на слово.

## Запросы

| № | Вопрос | Что отвечает |
|---|--------|---------------|
| 1 | Остатки материалов | Какие материалы ниже точки заказа |
| 2 | Остатки готовой продукции | Сколько готовых машин каждой модели на полке |
| 3 | Заказы по моделям | Какие модели заказывали, в каком количестве, кому |
| 4 | План выпуска | Дневной план по моделям, включая полный период |
| 5 | Динамика частичной отгрузки | Как менялся остаток позиции заказа по времени |
| 6 | Аналитика процесса | На каком шаге процесса ждёт текущий заказ |

Пятый запрос — самый интересный. В заказе №1 позиция 001 была заказана в количестве 10, уехала двумя партиями по 4, и остаток менялся **6 → 2**. Это число считается оконной функцией по истории отгрузок, соединённой с позициями заказа, — то есть в той точке, где связь многие-ко-многим приходится обрабатывать правильно.

## Как запустить

```bash
git clone https://github.com/marinka-aa/toy-electric-cars-db.git
cd toy-electric-cars-db

psql -d postgres -f schema.sql          # применить DDL к чистой базе
python -m pytest -v                     # тесты
python tools/generate_schema.py         # пересобрать schema.sql из model.json
python tools/gen_mermaid.py             # пересобрать ER-диаграммы
python tools/check_model.py             # сверить model.json с живой базой
```

Интеграционные тесты требуют сервер PostgreSQL и пропускаются, если сервера нет; остальные идут по закоммиченным `model.json` и `schema.sql`.

## Контекст

Курсовой проект по проектированию баз данных, выполненный в команде из трёх человек: Лилия отвечала за проектирование базы и ER-диаграммы, я — за таблицы и данные в PostgreSQL, Санир — за бизнес-процесс, аналитику и видеоролик. Данные учебные и вымышленные, а индексы обоснованы запросами — но на больших объёмах не измерялись, и это честно сказано в записке.

Подробности: [описание модели данных](../docs/data-model.md) · [проектные решения](../docs/design-decisions.md) ·
[предметная область](../docs/catalog.md) · [пояснительная записка](../docs/report.pdf) ·
[схема](../schema.sql) · [ER-диаграммы](../diagrams/)

MIT © 2026 Марина Александрова
