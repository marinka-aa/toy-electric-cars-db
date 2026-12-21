-- =====================================================================
-- 04. СПРАВОЧНИКИ И ПРОВЕРКА ЦЕЛОСТНОСТИ
--
-- В схеме есть несколько справочников (предприятия, каталог моделей,
-- материалы, сборочные линии, виды неисправностей) и несколько
-- правил предметной области, которые НЕ выражаются внешними ключами.
-- Этот файл показывает справочники и проверяет эти правила.
--
-- Все проверки — SELECT, ничего не меняется.
--
-- Схема: mmm_production (PostgreSQL 16)
-- Запуск: psql -d <db> -f sql/04_справочники_и_целостность.sql
-- =====================================================================


-- ---------------------------------------------------------------------
-- 1. СПРАВОЧНИКИ: что и сколько в них лежит
--
-- Справочники отделены от операционных таблиц: их строки не меняются
-- по ходу работы, а на них ссылаются транзакционные данные.
-- ---------------------------------------------------------------------
SELECT 'retailer' AS dictionary, count(*) AS rows FROM mmm_production.retailer
UNION ALL SELECT 'model', count(*) FROM mmm_production.model
UNION ALL SELECT 'material', count(*) FROM mmm_production.material
UNION ALL SELECT 'assembly_line', count(*) FROM mmm_production.assembly_line
UNION ALL SELECT 'issue_type', count(*) FROM mmm_production.issue_type
UNION ALL SELECT 'model_material (норма расхода)', count(*) FROM mmm_production.model_material
ORDER BY dictionary;


-- ---------------------------------------------------------------------
-- 2. ВИДЫ НЕИСПРАВНОСТЕЙ
--
-- Справочник существует, чтобы обращения можно было обобщать:
-- без него в product_issue лежит свободный текст, и статистику по видам
-- неисправностей посчитать нельзя.
-- ---------------------------------------------------------------------
SELECT issue_type_id, code, name
FROM mmm_production.issue_type
ORDER BY issue_type_id;


-- ---------------------------------------------------------------------
-- 3. НОРМА РАСХОДА МАТЕРИАЛОВ
--
-- Связь «модель ↔ материал» многие ко многим, поэтому хранится
-- отдельной таблицей с составным первичным ключом. Норма расхода
-- — сколько материала уходит на одно изделие модели.
-- ---------------------------------------------------------------------
SELECT m.model_code, m.model_name, mt.material_code, mt.material_name,
       mt.unit, mm.usage_norm
FROM mmm_production.model_material mm
JOIN mmm_production.model m ON m.model_id = mm.model_id
JOIN mmm_production.material mt ON mt.material_id = mm.material_id
ORDER BY m.model_code, mt.material_code;


-- ---------------------------------------------------------------------
-- 4. ЦЕЛОСТНОСТЬ: строка отгрузки относится к позиции своего заказа
--
-- Правило: shipment_line.order_line_id должен указывать на позицию
-- того же заказа, к которому относится shipment.order_id.
-- Внешними ключами это НЕ выражается (FK ссылается на позицию, а не
-- на пару «заказ + позиция»), поэтому проверяется отдельно.
-- Ожидаемый результат: пусто.
-- ---------------------------------------------------------------------
SELECT s.shipment_id, s.order_id AS shipment_order,
       ol.order_line_id, ol.order_id AS line_order
FROM mmm_production.shipment_line sl
JOIN mmm_production.shipment s ON s.shipment_id = sl.shipment_id
JOIN mmm_production.order_line ol ON ol.order_line_id = sl.order_line_id
WHERE s.order_id <> ol.order_id;


-- ---------------------------------------------------------------------
-- 5. ЦЕЛОСТНОСТЬ: по позиции нельзя отгрузить больше, чем заказали
--
-- Правило: сумма отгрузок по позиции не превышает заказанного
-- количества. Тоже не ловится внешними ключами — это ограничение
-- на сумму, а не на отдельную строку.
-- Ожидаемый результат: пусто.
-- ---------------------------------------------------------------------
SELECT ol.order_line_id, ol.quantity AS ordered,
       COALESCE(SUM(sl.quantity), 0) AS shipped,
       ol.quantity - COALESCE(SUM(sl.quantity), 0) AS remaining
FROM mmm_production.order_line ol
LEFT JOIN mmm_production.shipment_line sl
       ON sl.order_line_id = ol.order_line_id
GROUP BY ol.order_line_id, ol.quantity
HAVING COALESCE(SUM(sl.quantity), 0) > ol.quantity;


-- ---------------------------------------------------------------------
-- 6. ЦЕЛОСТНОСТЬ: статус изделия согласован с фактом отгрузки
--
-- Правило: изделие в статусе shipped обязано ссылаться на строку
-- отгрузки, а изделие на складе (in_stock) — не должно.
-- Ожидаемый результат: пусто.
-- ---------------------------------------------------------------------
SELECT unit_id, model_id, status, shipment_line_id
FROM mmm_production.finished_unit
WHERE (status = 'shipped' AND shipment_line_id IS NULL)
   OR (status = 'in_stock' AND shipment_line_id IS NOT NULL);


-- ---------------------------------------------------------------------
-- 7. ЦЕЛОСТНОСТЬ: партия отгрузки непуста
--
-- Правило: у каждой отгрузки есть хотя бы одна строка.
-- Ожидаемый результат: пусто.
-- ---------------------------------------------------------------------
SELECT s.shipment_id, s.order_id, s.shipment_date, s.shipment_number
FROM mmm_production.shipment s
LEFT JOIN mmm_production.shipment_line sl
       ON sl.shipment_id = s.shipment_id
GROUP BY s.shipment_id, s.order_id, s.shipment_date, s.shipment_number
HAVING count(sl.shipment_line_id) = 0;


-- ---------------------------------------------------------------------
-- 8. ЦЕЛОСТНОСТЬ: сироты невозможны — внешние ключи это гарантируют
--
-- Проверка «в лоб» на случай, если схема была изменена вручную:
-- количество «висячих» ссылок должно быть нулевым.
-- Ожидаемый результат: во всех строках orphan_fk = 0.
-- ---------------------------------------------------------------------
SELECT 'finished_unit -> model' AS relation, count(*) AS orphan_fk
FROM mmm_production.finished_unit u
LEFT JOIN mmm_production.model m ON m.model_id = u.model_id
WHERE m.model_id IS NULL
UNION ALL
SELECT 'finished_unit -> shipment_line', count(*)
FROM mmm_production.finished_unit u
LEFT JOIN mmm_production.shipment_line sl ON sl.shipment_line_id = u.shipment_line_id
WHERE u.shipment_line_id IS NOT NULL AND sl.shipment_line_id IS NULL
UNION ALL
SELECT 'shipment_line -> order_line', count(*)
FROM mmm_production.shipment_line sl
LEFT JOIN mmm_production.order_line ol ON ol.order_line_id = sl.order_line_id
WHERE ol.order_line_id IS NULL
UNION ALL
SELECT 'product_issue -> issue_type', count(*)
FROM mmm_production.product_issue pi
LEFT JOIN mmm_production.issue_type it ON it.issue_type_id = pi.issue_type_id
WHERE it.issue_type_id IS NULL
ORDER BY relation;


-- ---------------------------------------------------------------------
-- 9. МОДЕЛИ БЕЗ СКЛАДСКИХ ЗАПИСЕЙ
--
-- Модель, по которой нет ни одного изделия, должна оставаться в
-- каталоге и показывать остаток 0, а не исчезать из отчёта.
-- Ожидаемый результат: 006 «Porsche».
-- ---------------------------------------------------------------------
SELECT m.model_code, m.model_name, count(u.unit_id) AS quantity_on_hand
FROM mmm_production.model m
LEFT JOIN mmm_production.finished_unit u
       ON u.model_id = m.model_id
      AND u.status = 'in_stock'
GROUP BY m.model_code, m.model_name
HAVING count(u.unit_id) = 0
ORDER BY m.model_code;
