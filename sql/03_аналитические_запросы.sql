-- =====================================================================
-- 03. АНАЛИТИЧЕСКИЕ ЗАПРОСЫ
--
-- Шесть запросов из видеоролика: пять отчётных форм компании и один
-- аналитический запрос по бизнес-процессу. Каждый запрос снабжён
-- комментарием из двух частей:
--
--   Вопрос           — что запрос отвечает на;
--   Что означает     — как читать результат.
--
-- Схема: mmm_production (PostgreSQL 16)
-- Запуск: psql -d <db> -f sql/03_аналитические_запросы.sql
--
-- Реальный вывод каждого запроса лежит рядом в examples/:
--   examples/query1_остатки_материалов.txt
--   examples/query2_остатки_готовой_продукции.txt
--   examples/query3_заказы_по_моделям.txt
--   examples/query4_план_выпуска.txt
--   examples/query5_динамика_частичной_отгрузки.txt
--   examples/query6_аналитический_по_процессу.txt
--   examples/query4_full_план_выпуска_за_полный_период.txt
-- =====================================================================


-- ---------------------------------------------------------------------
-- ЗАПРОС 1. Остатки материалов
--
-- Вопрос: сколько сырья и материалов лежит на складе, в каких
--          единицах измерения и хватает ли его до точки заказа?
--
-- Отчёт компании: «Отчёт об остатках сырья и материалов» (рис. 7).
--
-- Что означает результат: остаток по каждому материалу в его собственной
-- единице измерения (кг, шт, л). Сравнение с reorder_point даёт
-- материалы, которые пора заказывать; вывод — 8 позиций.
-- ---------------------------------------------------------------------
SELECT
    material_code,
    material_name,
    quantity_on_hand,
    unit
FROM mmm_production.material
ORDER BY material_code;


-- ---------------------------------------------------------------------
-- ЗАПРОС 2. Остатки готовой продукции
--
-- Вопрос: сколько готовых изделий каждой модели сейчас на складе?
--
-- Отчёт компании: «Отчёт об остатках готовой продукции» (рис. 5).
--
-- Что означает результат: LEFT JOIN + COUNT(u.unit_id) дают остаток 0
-- для модели, по которой складских записей нет (модель 006 «Porsche»),
-- а не пропадают из отчёта. Считаются только изделия в статусе
-- in_stock — отгруженные из выбывают из остатка.
-- ---------------------------------------------------------------------
SELECT
    m.model_code,
    m.model_name,
    COUNT(u.unit_id) AS quantity_on_hand
FROM mmm_production.model m
LEFT JOIN mmm_production.finished_unit u
       ON u.model_id = m.model_id
      AND u.status = 'in_stock'
GROUP BY m.model_id, m.model_code, m.model_name
ORDER BY m.model_code;


-- ---------------------------------------------------------------------
-- ЗАПРОС 3. Заказы по моделям за выбранный день
--
-- Вопрос: сколько единиц каждой модели заказали за конкретный день?
--
-- Отчёт компании: «Отчёт о заказах по моделям» (рис. 4).
--
-- Что означает результат: агрегат заказов за дату без привязки к
-- конкретному покупателю. За 11.03.2024 заказали 13 «Вездеходов»
-- и 4 «Полноприводных внедорожника».
-- ---------------------------------------------------------------------
SELECT
    m.model_code,
    m.model_name,
    SUM(ol.quantity) AS ordered_quantity
FROM mmm_production.sales_order o
JOIN mmm_production.order_line ol ON ol.order_id = o.order_id
JOIN mmm_production.model m ON m.model_id = ol.model_id
WHERE o.order_date = DATE '2024-03-11'
GROUP BY m.model_id, m.model_code, m.model_name
ORDER BY m.model_code;


-- ---------------------------------------------------------------------
-- ЗАПРОС 4. План выпуска за период
--
-- Вопрос: сколько изделий запланировано выпустить за период, каков
--          максимальный дневной план и в какие даты он достигается?
--
-- Отчёт компании: «Производственный график» (рис. 6).
--
-- Что означает результат: дневной план модели = выпуск этой модели на
-- ВСЕХ сборочных линиях, поэтому сначала суммируется количество по
-- линиям внутри дня, а затем вычисляется максимум по полученным итогам.
-- max_dates собирает ВСЕ даты, где достигнут максимум, — это и есть
-- проверка требования «максимум достигается в две даты».
--
-- В ролике показан период 10.03–13.03.2024. Полный период
-- планирования 04.03–08.03.2024 — в дополнении в конце файла.
-- ---------------------------------------------------------------------
WITH daily_plan AS (
    SELECT
        model_id,
        plan_date,
        SUM(quantity) AS daily_quantity
    FROM mmm_production.production_plan
    WHERE plan_date BETWEEN DATE '2024-03-10' AND DATE '2024-03-13'
    GROUP BY model_id, plan_date
),
plan_with_max AS (
    SELECT
        model_id,
        plan_date,
        daily_quantity,
        MAX(daily_quantity) OVER (PARTITION BY model_id) AS max_daily_quantity
    FROM daily_plan
)
SELECT
    m.model_code,
    m.model_name,
    SUM(p.daily_quantity)                                     AS total_quantity,
    MAX(p.max_daily_quantity)                                 AS max_daily_quantity,
    ARRAY_AGG(p.plan_date ORDER BY p.plan_date)
        FILTER (WHERE p.daily_quantity = p.max_daily_quantity) AS max_dates
FROM plan_with_max p
JOIN mmm_production.model m ON m.model_id = p.model_id
GROUP BY m.model_code, m.model_name
ORDER BY m.model_code;


-- ---------------------------------------------------------------------
-- ЗАПРОС 5. Динамика частичной отгрузки
--
-- Вопрос: как менялся остаток к отгрузке по каждой позиции заказа
--          по мере того, как фиксировались партии?
--
-- Отчёт компании: комплектовочные и упаковочные листы отгрузки.
--
-- Что ознает результат: выбран заказ №1 — одна позиция отгружена двумя
-- партиями по 4 единицы, вторая не отгружена вовсе. total_shipped —
-- нарастающий итог по партиям ( оконная функция с ROWS BETWEEN
-- UNBOUNDED PRECEDING AND CURRENT ROW ), remaining_quantity — что
-- осталось к отгрузке. По позиции 001 остаток менялся 6 -> 2.
-- ---------------------------------------------------------------------
WITH shipment_history AS (
    SELECT
        ol.order_line_id,
        ol.model_id,
        ol.quantity                   AS ordered_quantity,
        s.shipment_date,
        s.shipment_number,
        COALESCE(sl.quantity, 0)     AS shipped_quantity,
        SUM(COALESCE(sl.quantity, 0)) OVER (
            PARTITION BY ol.order_line_id
            ORDER BY s.shipment_date, s.shipment_number
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS total_shipped
    FROM mmm_production.order_line ol
    LEFT JOIN mmm_production.shipment_line sl
           ON sl.order_line_id = ol.order_line_id
    LEFT JOIN mmm_production.shipment s
           ON s.shipment_id = sl.shipment_id
    WHERE ol.order_id = 1
)
SELECT
    m.model_code,
    m.model_name,
    h.ordered_quantity,
    h.shipment_date,
    h.shipment_number,
    h.shipped_quantity,
    h.total_shipped,
    h.ordered_quantity - h.total_shipped AS remaining_quantity
FROM shipment_history h
JOIN mmm_production.model m ON m.model_id = h.model_id
ORDER BY h.order_line_id, h.shipment_date, h.shipment_number;


-- ---------------------------------------------------------------------
-- ЗАПРОС 6. Аналитический запрос по бизнес-процессу
--
-- Вопрос сотрудника: «По скольким позициям заказа ещё ожидается
--          отгрузка и сколько всего единиц осталось отгрузить?»
--
-- Что означает результат: считаются только позиции с положительным
-- остатком (remaining > 0), поэтому уже закрытые позиции в счёт не
-- попадают. Запрос использует данные показанной операции (регистрация
-- второй партии), поэтому остатки считаются по актуальному состоянию БД.
--
-- В ролике выполнен по демонстрационному заказу торгового предприятия
-- «Демо магазин МММ»: результат — 2 позиции и 2 изделия.
-- ---------------------------------------------------------------------
WITH balances AS (
    SELECT
        ol.order_line_id,
        ol.quantity - COALESCE(SUM(sl.quantity), 0) AS remaining
    FROM mmm_production.sales_order o
    JOIN mmm_production.retailer r
        ON r.retailer_id = o.retailer_id
    JOIN mmm_production.order_line ol
        ON ol.order_id = o.order_id
    LEFT JOIN mmm_production.shipment_line sl
        ON sl.order_line_id = ol.order_line_id
    WHERE r.name = 'Демо магазин МММ'
    GROUP BY ol.order_line_id, ol.quantity
)
SELECT
    COUNT(*)                    AS pending_positions,
    COALESCE(SUM(remaining), 0) AS pending_units
FROM balances
WHERE remaining > 0;


-- =====================================================================
-- ДОПОЛНЕНИЕ. Запрос 4 в полном периоде планирования
--
-- Тот же расчёт, но за полный период планирования 04.03–08.03.2024.
-- Период удовлетворяет всем требованиям п.4 к плану выпуска: две даты
-- с одинаковым максимальным планом (04.03 и 08.03 по 12 шт.), дни
-- с меньшим планом, выпуск по двум линиям 04.03, вторая модель в
-- периоде (002), запись за пределами периода (006 от 11.03.2024).
--
-- В ролике этот вариант не показывался — он в пояснительной записке
-- (раздел 4.6). Вывод: examples/query4_full_план_выпуска_за_полный_период.txt
-- =====================================================================
WITH daily_plan AS (
    SELECT
        model_id,
        plan_date,
        SUM(quantity) AS daily_quantity
    FROM mmm_production.production_plan
    WHERE plan_date BETWEEN DATE '2024-03-04' AND DATE '2024-03-08'
    GROUP BY model_id, plan_date
),
plan_with_max AS (
    SELECT
        model_id,
        plan_date,
        daily_quantity,
        MAX(daily_quantity) OVER (PARTITION BY model_id) AS max_daily_quantity
    FROM daily_plan
)
SELECT
    m.model_code,
    m.model_name,
    SUM(p.daily_quantity)                                     AS total_quantity,
    MAX(p.max_daily_quantity)                                 AS max_daily_quantity,
    ARRAY_AGG(p.plan_date ORDER BY p.plan_date)
        FILTER (WHERE p.daily_quantity = p.max_daily_quantity) AS max_dates
FROM plan_with_max p
JOIN mmm_production.model m ON m.model_id = p.model_id
GROUP BY m.model_code, m.model_name
ORDER BY m.model_code;
