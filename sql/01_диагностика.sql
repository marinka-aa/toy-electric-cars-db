-- =====================================================================
-- 01. ДИАГНОСТИКА СХЕМЫ
--
-- Снимает структуру и данные схемы tec_production: состав таблиц,
-- столбцы, ключи и по одной выборке из основных подсистем.
--
-- Схема: tec_production (PostgreSQL 16)
-- Запуск: psql -d <db> -f sql/01_диагностика.sql
-- =====================================================================


-- ---------------------------------------------------------------------
-- 1. Все таблицы схемы и количество столбцов
-- ---------------------------------------------------------------------
SELECT table_name,
       (SELECT count(*) FROM information_schema.columns c
         WHERE c.table_schema = 'tec_production'
           AND c.table_name = t.table_name) AS columns_count
FROM information_schema.tables t
WHERE table_schema = 'tec_production'
ORDER BY table_name;


-- ---------------------------------------------------------------------
-- 2. Все столбцы одной строкой на таблицу
--    (порядок и тип видны, вывод компактный)
-- ---------------------------------------------------------------------
SELECT table_name,
       string_agg(column_name || ' ' || data_type ||
                  CASE WHEN is_nullable = 'NO' THEN ' NOT NULL' ELSE '' END,
                  ', ' ORDER BY ordinal_position) AS columns
FROM information_schema.columns
WHERE table_schema = 'tec_production'
GROUP BY table_name
ORDER BY table_name;


-- ---------------------------------------------------------------------
-- 3. Первичные и внешние ключи одной строкой на таблицу
-- ---------------------------------------------------------------------
SELECT tc.table_name,
       string_agg(
         tc.constraint_type || ': ' || kcu.column_name ||
         CASE WHEN tc.constraint_type = 'FOREIGN KEY'
              THEN ' -> ' || ccu.table_name || '(' || ccu.column_name || ')'
              ELSE '' END,
         ' | ' ORDER BY tc.constraint_type, kcu.ordinal_position) AS keys
FROM information_schema.table_constraints tc
LEFT JOIN information_schema.key_column_usage kcu
       ON kcu.constraint_name = tc.constraint_name
      AND kcu.table_schema = tc.table_schema
LEFT JOIN information_schema.constraint_column_usage ccu
       ON ccu.constraint_name = tc.constraint_name
      AND ccu.table_schema = tc.table_schema
WHERE tc.table_schema = 'tec_production'
  AND tc.constraint_type IN ('PRIMARY KEY', 'FOREIGN KEY', 'UNIQUE')
GROUP BY tc.table_name
ORDER BY tc.table_name;


-- ---------------------------------------------------------------------
-- 4. Каталог моделей и складские остатки
-- ---------------------------------------------------------------------
SELECT m.model_code, m.model_name,
       (SELECT count(*) FROM tec_production.finished_unit u
         WHERE u.model_id = m.model_id AND u.status = 'in_stock') AS in_stock
FROM tec_production.model m
ORDER BY m.model_code;


-- ---------------------------------------------------------------------
-- 5. Заказы, позиции и отгрузки
-- ---------------------------------------------------------------------
SELECT o.order_id, o.order_date, r.name AS retailer, ol.order_line_id,
       m.model_code, ol.quantity AS ordered,
       (SELECT string_agg(s.shipment_number || ':' || sl.quantity, ', ')
          FROM tec_production.shipment_line sl
          JOIN tec_production.shipment s ON s.shipment_id = sl.shipment_id
         WHERE sl.order_line_id = ol.order_line_id) AS shipments
FROM tec_production.sales_order o
JOIN tec_production.retailer r ON r.retailer_id = o.retailer_id
JOIN tec_production.order_line ol ON ol.order_id = o.order_id
JOIN tec_production.model m ON m.model_id = ol.model_id
ORDER BY o.order_id, ol.order_line_id;


-- ---------------------------------------------------------------------
-- 6. План выпуска одной строкой на запись
-- ---------------------------------------------------------------------
SELECT p.plan_date, m.model_code, l.name AS line_name, p.quantity
FROM tec_production.production_plan p
JOIN tec_production.model m ON m.model_id = p.model_id
JOIN tec_production.assembly_line l ON l.line_id = p.line_id
ORDER BY p.plan_date, m.model_code, l.line_id;
