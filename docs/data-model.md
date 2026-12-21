# Модель данных

Все 16 таблиц схемы `mmm_production`: назначение, ключи, связи и
примеры строк. Определения столбцов — в [`schema.sql`](../schema.sql),
исходное описание — в [`model.json`](../model.json).

Обозначения: **PK** — первичный ключ, **FK** — внешний ключ,
**UK** — уникальный ключ. Примеры строк — учебные данные из
`examples/`; там, где для таблицы нет отчёта, пример минимальный и
служит только для чтения схемы.

---

## Схема связей

```
retailer ──< sales_order ──< order_line ──< shipment_line ──> shipment
                                  │              │
                                  └──> model     └──> finished_unit ──< registration
                                         │                     │
                                         ├──< prototype ──< test
                                         │                     └──< product_issue >── issue_type
                                         ├──< production_plan >── assembly_line
                                         ├──< model_material >── material
                                         └──< order_line
```

---

## 1. `retailer` — торговое предприятие

Магазины игрушек и предприятия, торгующие по каталогам. Покупатель
оптовой продукции.

| Столбец | Тип | Ключ | Описание |
|---|---|---|---|
| `retailer_id` | `bigint` | PK | Идентификатор торгового предприятия |
| `name` | `varchar` | UK | Наименование предприятия |

**Связи:** один retailer → 0..N `sales_order`.

**Пример:**

| retailer_id | name |
|---|---|
| 1 | Демо магазин МММ |

---

## 2. `sales_order` — заказ клиента

«Шапка» бланка заказа клиента (рис. 3): кто, когда и в каком статусе
заказал. Состав заказа хранится в `order_line`.

| Столбец | Тип | Ключ | Описание |
|---|---|---|---|
| `order_id` | `bigint` | PK | Идентификатор заказа |
| `retailer_id` | `bigint` | FK → retailer | Торговое предприятие |
| `order_date` | `date` | | Дата регистрации заказа |
| `status` | `character varying` | | Статус заказа |

**Связи:** retailer 1 → 0..N; sales_order 1 → 1..N `order_line`;
sales_order 1 → 0..N `shipment`.

**Пример:**

| order_id | retailer_id | order_date | status |
|---|---|---|---|
| 1 | 1 | 2024-03-11 | — |
| 4 | 1 | 2026-12-18 | — |

---

## 3. `order_line` — позиция заказа

Строка бланка заказа: одна модель и заказанное количество.

| Столбец | Тип | Ключ | Описание |
|---|---|---|---|
| `order_line_id` | `bigint` | PK | Идентификатор позиции |
| `order_id` | `bigint` | FK → sales_order | Заказ клиента |
| `model_id` | `bigint` | FK → model | Модель изделия |
| `quantity` | `integer` | | Заказанное количество, шт. |

**Ограничения:** `quantity > 0`.
**Связи:** sales_order 1 → 1..N; model 1 → 0..N; order_line 1 → 0..N
`shipment_line`.

**Пример (заказ №1):**

| order_line_id | order_id | model_id | quantity |
|---|---|---|---|
| 1 | 1 | 1 (001 Вездеход) | 10 |
| 2 | 1 | 2 (002 Полноприводный внедорожник) | 4 |

---

## 4. `shipment` — отгрузка (партия)

Одна отправка части заказа. Заказ отгружается частями, поэтому у
заказа может быть несколько отгрузок.

| Столбец | Тип | Ключ | Описание |
|---|---|---|---|
| `shipment_id` | `bigint` | PK | Идентификатор отгрузки |
| `order_id` | `bigint` | FK → sales_order | Заказ клиента |
| `shipment_date` | `date` | | Дата отгрузки |
| `shipment_number` | `integer` | | Номер отгрузки по заказу |

**Ограничения:** `shipment_number > 0`; `(order_id, shipment_number)`
уникальны.
**Связи:** sales_order 1 → 0..N; shipment 1 → 1..N `shipment_line`.

**Пример (заказ №1):**

| shipment_id | order_id | shipment_date | shipment_number |
|---|---|---|---|
| 1 | 1 | 2024-03-13 | 1 |
| 2 | 1 | 2024-03-13 | 2 |

---

## 5. `shipment_line` — строка отгрузки

Сколько единиц конкретной позиции заказа ушло в конкретной партии.
Сумма строк по позиции — нарастающий итог отгрузок.

| Столбец | Тип | Ключ | Описание |
|---|---|---|---|
| `shipment_line_id` | `bigint` | PK | Идентификатор строки отгрузки |
| `shipment_id` | `bigint` | FK → shipment | Отгрузка (партия) |
| `order_line_id` | `bigint` | FK → order_line | Позиция заказа |
| `quantity` | `integer` | | Отгружено единиц в этой партии |

**Ограничения:** `quantity > 0`.
**Связи:** shipment 1 → 1..N; order_line 1 → 0..N; shipment_line 1 →
0..N `finished_unit`.

**Пример (заказ №1, позиция 001):**

| shipment_line_id | shipment_id | order_line_id | quantity |
|---|---|---|---|
| 1 | 1 | 1 | 4 |
| 2 | 2 | 1 | 4 |

---

## 6. `model` — модель изделия (каталог)

Позиция каталога продукции (рис. 1): то, что продаётся и производится.
Конкретные изделия с серийными номерами — в `finished_unit`.

| Столбец | Тип | Ключ | Описание |
|---|---|---|---|
| `model_id` | `bigint` | PK | Идентификатор модели |
| `model_code` | `varchar` | UK | Код модели из каталога — однозначный |
| `model_name` | `varchar` | | Наименование модели |
| `category` | `varchar` | | Категория |
| `price` | `numeric` | | Рекомендуемая розничная цена, долл. США |

**Ограничения:** `price IS NULL OR price >= 0`.
**Связи:** model 1 → 0..N `order_line`, `finished_unit`,
`model_material`, `production_plan`, `prototype`.

**Пример (каталог):**

| model_id | model_code | model_name |
|---|---|---|
| 1 | 001 | Вездеход |
| 2 | 002 | Полноприводный внедорожник |
| 3 | 003 | Санта-Фе |
| 4 | 006 | Порше |
| 5 | 008 | Двухтонный пикап |
| 6 | 009 | Поезд |

---

## 7. `finished_unit` — складское изделие

Конкретный экземпляр, выпущенный по модели. При отгрузке статус
меняется на `shipped`, а `shipment_line_id` фиксирует партию.

| Столбец | Тип | Ключ | Описание |
|---|---|---|---|
| `unit_id` | `bigint` | PK | Идентификатор изделия |
| `model_id` | `bigint` | FK → model | Модель изделия |
| `serial_number` | `varchar` | | Серийный номер |
| `manufacture_date` | `date` | | Дата изготовления |
| `status` | `varchar` | | Статус: in_stock / shipped |
| `shipment_line_id` | `bigint` | FK → shipment_line | Строка отгрузки, которой отгружено |

**Ограничения:** `status IN ('in_stock', 'shipped')`.
**Связи:** model 1 → 0..N; shipment_line 1 → 0..N; finished_unit 1 →
0..1 `registration`; finished_unit 1 → 0..N `product_issue`.

**Пример:**

| unit_id | model_id | status | shipment_line_id |
|---|---|---|---|
| 1 | 1 | in_stock | NULL |
| 2 | 1 | shipped | 1 |

---

## 8. `material` — материал (сырьё)

Складской ресурс производства: пластик, аккумулятор, мотор, колесо,
краска, руль, пульт.

| Столбец | Тип | Ключ | Описание |
|---|---|---|---|
| `material_id` | `bigint` | PK | Идентификатор материала |
| `material_code` | `varchar` | UK | Код материала |
| `material_name` | `varchar` | | Наименование материала |
| `unit` | `varchar` | | Единица измерения |
| `quantity_on_hand` | `numeric` | | Текущий остаток на складе |
| `reorder_point` | `numeric` | | Точка заказа |

**Ограничения:** `quantity_on_hand >= 0`; `reorder_point IS NULL OR
reorder_point >= 0`.
**Связи:** material 1 → 0..N `model_material`.

**Пример (8 материалов, Запрос 1):**

| material_id | material_code | material_name | unit | quantity_on_hand |
|---|---|---|---|---|
| 1 | M01 | Пластик ABS чёрный | кг | 120 |
| 3 | M03 | Аккумулятор 6В AA | шт | 150 |
| 6 | M06 | Краска эмаль белая | л | 15 |

---

## 9. `model_material` — норма расхода материала

Связь «модель ↔ материал» многие ко многим: сколько материала уходит
на одно изделие модели.

| Столбец | Тип | Ключ | Описание |
|---|---|---|---|
| `model_id` | `bigint` | PK/FK → model | Модель изделия |
| `material_id` | `bigint` | PK/FK → material | Материал |
| `usage_norm` | `numeric` | | Норма расхода на одно изделие |

**Первичный ключ:** составной `(model_id, material_id)`.
**Ограничения:** `usage_norm > 0`.

**Пример:**

| model_id | material_id | usage_norm |
|---|---|---|
| 1 | 1 | 0.8 |
| 1 | 3 | 2 |

---

## 10. `assembly_line` — сборочная линия

Производственный ресурс, на который распределяется план выпуска.

| Столбец | Тип | Ключ | Описание |
|---|---|---|---|
| `line_id` | `bigint` | PK | Идентификатор линии |
| `name` | `varchar` | UK | Наименование линии |

**Связи:** assembly_line 1 → 0..N `production_plan`.

**Пример:**

| line_id | name |
|---|---|
| 1 | Линия 1 |
| 2 | Линия 2 |

---

## 11. `production_plan` — план выпуска

Производственный график (рис. 6): что, когда и сколько выпускается на
конкретной линии. Одна модель в один день может идти по нескольким
линиям.

| Столбец | Тип | Ключ | Описание |
|---|---|---|---|
| `plan_id` | `bigint` | PK | Идентификатор записи плана |
| `plan_date` | `date` | | Дата выпуска |
| `line_id` | `bigint` | FK → assembly_line | Сборочная линия |
| `model_id` | `bigint` | FK → model | Модель изделия |
| `quantity` | `integer` | | Плановое количество, шт. |

**Ограничения:** `quantity > 0`.
**Связи:** model 1 → 0..N; assembly_line 1 → 0..N.

**Пример (04.03–08.03.2024, Запрос 4):**

| plan_date | line_id | model_id | quantity |
|---|---|---|---|
| 2024-03-04 | 1 | 1 | 6 |
| 2024-03-04 | 2 | 1 | 6 |
| 2024-03-07 | 1 | 2 | 8 |
| 2024-03-08 | 1 | 1 | 6 |
| 2024-03-08 | 2 | 1 | 6 |

---

## 12. `prototype` — опытный образец

Экземпляр модели, изготовленный до начала продаж для испытаний.

| Столбец | Тип | Ключ | Описание |
|---|---|---|---|
| `prototype_id` | `bigint` | PK | Идентификатор опытного образца |
| `model_id` | `bigint` | FK → model | Модель изделия |
| `sample_code` | `character varying` | | Код образца |
| `built_date` | `date` | | Дата изготовления образца |

**Связи:** model 1 → 0..N; prototype 1 → 1..N `test`.

**Пример:**

| prototype_id | model_id | sample_code | built_date |
|---|---|---|---|
| 1 | 1 | OB-001 | 2024-02-20 |

---

## 13. `test` — результат испытания

Протокол испытания опытного образца (рис. 10). Испытание может
состояться до начала продаж.

| Столбец | Тип | Ключ | Описание |
|---|---|---|---|
| `test_id` | `bigint` | PK | Идентификатор испытания |
| `prototype_id` | `bigint` | FK → prototype | Опытный образец |
| `test_date` | `date` | | Дата испытания |
| `result` | `character varying` | | Результат испытания |
| `description` | `character varying` | | Описание испытания |

**Связи:** prototype 1 → 1..N.

**Пример:**

| test_id | prototype_id | test_date | result |
|---|---|---|---|
| 1 | 1 | 2024-02-25 | пройдено |

---

## 14. `registration` — регистрация покупателя

Карточка после покупки (рис. 8): покупатель и основной пользователь.

| Столбец | Тип | Ключ | Описание |
|---|---|---|---|
| `registration_id` | `bigint` | PK | Идентификатор регистрации |
| `unit_id` | `bigint` | FK → finished_unit | Складское изделие |
| `purchaser` | `character varying` | | Покупатель |
| `user_age` | `integer` | | Возраст основного пользователя |
| `user_sex` | `character varying` | | Пол основного пользователя |
| `relation_to_child` | `character varying` | | Кем покупатель приходится ребёнку |

**Ограничения:** `user_age IS NULL OR user_age BETWEEN 0 AND 120`.
**Связи:** finished_unit 1 → 0..1.

**Пример:**

| registration_id | unit_id | purchaser | user_age | relation_to_child |
|---|---|---|---|---|
| 1 | 2 | Покупатель A | 35 | мама |

---

## 15. `issue_type` — вид неисправности

Справочник видов неисправностей — чтобы обращения можно было
обобщать и считать статистику.

| Столбец | Тип | Ключ | Описание |
|---|---|---|---|
| `issue_type_id` | `bigint` | PK | Идентификатор вида неисправности |
| `code` | `character varying` | | Код неисправности |
| `name` | `character varying` | | Наименование вида неисправности |

**Связи:** issue_type 1 → 0..N `product_issue`.

**Пример:**

| issue_type_id | code | name |
|---|---|---|
| 1 | T01 | Не заряжается аккумулятор |

---

## 16. `product_issue` — обращение о неисправности

Сообщение покупателя о неисправности конкретного изделия (рис. 9).

| Столбец | Тип | Ключ | Описание |
|---|---|---|---|
| `issue_id` | `bigint` | PK | Идентификатор обращения |
| `unit_id` | `bigint` | FK → finished_unit | Складское изделие |
| `issue_type_id` | `bigint` | FK → issue_type | Вид неисправности |
| `reported_date` | `date` | | Дата обращения |
| `description` | `varchar` | | Описание неисправности |

**Связи:** finished_unit 1 → 0..N; issue_type 1 → 0..N.

**Пример:**

| issue_id | unit_id | issue_type_id | reported_date | description |
|---|---|---|---|---|
| 1 | 2 | 1 | 2024-04-01 | Не держит заряд |

---

## Сводная таблица связей

| # | Родитель | Ребёнок | Кардинальность |
|---|---|---|---|
| 1 | retailer | sales_order | 1 : 0..N |
| 2 | sales_order | order_line | 1 : 1..N |
| 3 | model | order_line | 1 : 0..N |
| 4 | sales_order | shipment | 1 : 0..N |
| 5 | shipment | shipment_line | 1 : 1..N |
| 6 | order_line | shipment_line | 1 : 0..N |
| 7 | model | finished_unit | 1 : 0..N |
| 8 | material | model_material | 1 : 0..N |
| 9 | model | model_material | 1 : 0..N |
| 10 | model | production_plan | 1 : 0..N |
| 11 | assembly_line | production_plan | 1 : 0..N |
| 12 | finished_unit | registration | 1 : 0..1 |
| 13 | finished_unit | product_issue | 1 : 0..N |
| 14 | issue_type | product_issue | 1 : 0..N |
| 15 | model | prototype | 1 : 0..N |
| 16 | prototype | test | 1 : 1..N |
