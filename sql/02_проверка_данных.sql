-- =====================================================================
-- 02. ПРОВЕРКА УЧЕБНЫХ ДАННЫХ
--
-- Ничего не меняет, только показывает. Подтверждает, что наполнение
-- схемы соответствует требованиям к учебным данным, и печатает те же
-- значения, что приведены в пояснительной записке.
--
-- Схема: mmm_production (PostgreSQL 16)
-- Запуск: psql -d <db> -f sql/02_проверка_данных.sql
-- =====================================================================


-- ---------------------------------------------------------------------
-- 1. КАТАЛОГ МОДЕЛЕЙ
--    Сверка кодов с примечанием к исходным данным каталога (рис. 1):
--      - в тексте каталога у Porsche и поезда Santa Fe указан номер 008,
--        но рядом с рисунками напечатаны 006 и 009 -> команда взяла
--        номера у рисунков: 006 — Porsche, 009 — поезд Santa Fe;
--      - 003 — «Классический родстер», 008 — «Двухтонный пикап».
--    Коды однозначны, ведущие нули сохранены.
-- ---------------------------------------------------------------------
SELECT model_code, model_name, category, price
FROM mmm_production.model
ORDER BY model_code;


-- ---------------------------------------------------------------------
-- 2. МАТЕРИАЛЫ
--    Несколько материалов с разными единицами измерения; каждый связан
--    с моделями, для которых он расходуется (норма расхода) и имеет
--    точку заказа.
-- ---------------------------------------------------------------------
SELECT material_code, material_name, unit, quantity_on_hand, reorder_point
FROM mmm_production.material
ORDER BY material_code;

SELECT m.model_code, mm.material_code, mm.usage_norm
FROM mmm_production.model_material mm
JOIN mmm_production.model m ON m.model_id = mm.model_id
ORDER BY m.model_code, mm.material_code;


-- ---------------------------------------------------------------------
-- 3. КАТАЛОГ И СКЛАД
--    Требование п.4: оставить модель с положительным остатком и модель
--    без записей в складском учёте. Модель без записей — 006 «Porsche»
--    (в finished_unit по ней нет ни одной строки), положительный
--    остаток — у остальных моделей.
-- ---------------------------------------------------------------------
SELECT m.model_code, m.model_name,
       COUNT(u.unit_id) AS quantity_on_hand
FROM mmm_production.model m
LEFT JOIN mmm_production.finished_unit u
       ON u.model_id = m.model_id
      AND u.status = 'in_stock'
GROUP BY m.model_code, m.model_name
ORDER BY m.model_code;


-- ---------------------------------------------------------------------
-- 4. ЗАКАЗЫ
--    Требование п.4: два заказа, зарегистрированных в один день,
--    с общей моделью; в один из них добавлена ещё одна модель; в другой
--    день — заказ на первую модель.
-- ---------------------------------------------------------------------
SELECT o.order_id, o.order_date, r.name AS retailer,
       m.model_code, m.model_name, ol.quantity
FROM mmm_production.sales_order o
JOIN mmm_production.retailer r ON r.retailer_id = o.retailer_id
JOIN mmm_production.order_line ol ON ol.order_id = o.order_id
JOIN mmm_production.model m ON m.model_id = ol.model_id
ORDER BY o.order_date, o.order_id, m.model_code;


-- ---------------------------------------------------------------------
-- 5. ПЛАН ВЫПУСКА — проверка требований п.4
--    Период планирования: 04.03–08.03.2024, обе граничные даты включены.
--      - 04.03 модель 001 идёт по двум линиям (6 и 6 шт., итого 12);
--      - 08.03 модель 001 идёт по двум линиям (итого 12);
--      - дневные итоги по модели 001: 12, 10, 8, 12 -> максимум 12
--        достигнут в ДВЕ даты (04.03 и 08.03), 05.03 и 06.03 — дни
--        с меньшим планом; 07.03 по модели 001 плана нет;
--      - выпуск предусмотрен в первый (04.03) и последний (08.03) дни;
--      - в периоде есть другая модель — 002 «Полноприводный внедорожник»;
--      - запись за пределами периода: 11.03.2024, модель 006 «Porsche».
-- ---------------------------------------------------------------------

-- 5.1. Дневной итог по модели и дате (линии схлопываются в один итог)
SELECT m.model_code, m.model_name,
       p.plan_date,
       SUM(p.quantity) AS daily_total,
       COUNT(*)         AS lines_used
FROM mmm_production.production_plan p
JOIN mmm_production.model m ON m.model_id = p.model_id
WHERE p.plan_date BETWEEN DATE '2024-03-04' AND DATE '2024-03-08'
GROUP BY m.model_code, m.model_name, p.plan_date
ORDER BY m.model_code, p.plan_date;

-- 5.2. Итог за период, максимальный дневной план и все даты максимума
WITH daily_plan AS (
    SELECT model_id, plan_date, SUM(quantity) AS daily_quantity
    FROM mmm_production.production_plan
    WHERE plan_date BETWEEN DATE '2024-03-04' AND DATE '2024-03-08'
    GROUP BY model_id, plan_date
),
plan_with_max AS (
    SELECT model_id, plan_date, daily_quantity,
           MAX(daily_quantity) OVER (PARTITION BY model_id) AS max_daily_quantity
    FROM daily_plan
)
SELECT m.model_code, m.model_name,
       SUM(p.daily_quantity)                                     AS total_quantity,
       MAX(p.max_daily_quantity)                                 AS max_daily_quantity,
       ARRAY_AGG(p.plan_date ORDER BY p.plan_date)
           FILTER (WHERE p.daily_quantity = p.max_daily_quantity) AS max_dates
FROM plan_with_max p
JOIN mmm_production.model m ON m.model_id = p.model_id
GROUP BY m.model_code, m.model_name
ORDER BY m.model_code;

-- 5.3. Запись за пределами периода
SELECT p.plan_date, m.model_code, l.name AS line_name, p.quantity
FROM mmm_production.production_plan p
JOIN mmm_production.model m ON m.model_id = p.model_id
JOIN mmm_production.assembly_line l ON l.line_id = p.line_id
WHERE p.plan_date NOT BETWEEN DATE '2024-03-04' AND DATE '2024-03-08'
ORDER BY p.plan_date;


-- ---------------------------------------------------------------------
-- 6. ЧАСТИЧНЫЕ ОТГРУЗКИ
--    Требование п.4: в одном заказе две позиции с разными моделями;
--    по первой позиции две отгрузки в один день под разными номерами;
--    запаса хватает на обе партии; отгружено меньше единиц, чем заказано;
--    вторая позиция без отгрузок.
--    Заказ №1: позиция 001 «Вездеход» заказано 10, партии №1 и №2
--    по 4 шт. от 13.03.2024 (отгружено 8, осталось 2);
--    позиция 002 «Полноприводный внедорожник» заказано 4, без отгрузок.
-- ---------------------------------------------------------------------
SELECT o.order_id, o.order_date, r.name AS retailer,
       m.model_code, m.model_name,
       ol.quantity AS ordered,
       COALESCE(SUM(sl.quantity), 0) AS shipped,
       ol.quantity - COALESCE(SUM(sl.quantity), 0) AS remaining
FROM mmm_production.sales_order o
JOIN mmm_production.retailer r ON r.retailer_id = o.retailer_id
JOIN mmm_production.order_line ol ON ol.order_id = o.order_id
JOIN mmm_production.model m ON m.model_id = ol.model_id
LEFT JOIN mmm_production.shipment_line sl ON sl.order_line_id = ol.order_line_id
WHERE o.order_id = 1
GROUP BY o.order_id, o.order_date, r.name, m.model_code, m.model_name, ol.quantity
ORDER BY m.model_code;

SELECT s.shipment_id, s.order_id, s.shipment_date, s.shipment_number,
       sl.order_line_id, sl.quantity
FROM mmm_production.shipment s
LEFT JOIN mmm_production.shipment_line sl ON sl.shipment_id = s.shipment_id
WHERE s.order_id = 1
ORDER BY s.shipment_number, sl.order_line_id;


-- ---------------------------------------------------------------------
-- 7. ДЕМО-ЗАКАЗ (раздел 3 записки)
--    Торговое предприятие «Демо магазин МММ», заказ №4 от 18.12.2026:
--    позиция 001 «Вездеход» заказано 3, отгружено 2 (партии №3 и №4),
--    осталось 1; позиция 002 «Полноприводный внедорожник» заказано 1,
--    отгружено 0, осталось 1. Всего ожидают отгрузки 2 позиции, 2 изделия.
-- ---------------------------------------------------------------------
SELECT o.order_id, o.order_date, r.name AS retailer,
       m.model_code, m.model_name,
       ol.quantity AS ordered,
       COALESCE(SUM(sl.quantity), 0) AS shipped,
       ol.quantity - COALESCE(SUM(sl.quantity), 0) AS remaining
FROM mmm_production.sales_order o
JOIN mmm_production.retailer r ON r.retailer_id = o.retailer_id
JOIN mmm_production.order_line ol ON ol.order_id = o.order_id
JOIN mmm_production.model m ON m.model_id = ol.model_id
LEFT JOIN mmm_production.shipment_line sl ON sl.order_line_id = ol.order_line_id
WHERE o.order_id = 4
GROUP BY o.order_id, o.order_date, r.name, m.model_code, m.model_name, ol.quantity
ORDER BY m.model_code;

SELECT s.shipment_id, s.shipment_date, s.shipment_number,
       sl.order_line_id, sl.quantity
FROM mmm_production.shipment s
LEFT JOIN mmm_production.shipment_line sl ON sl.shipment_id = s.shipment_id
WHERE s.order_id = 4
ORDER BY s.shipment_number;
