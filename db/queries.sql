-- ============================================================
-- АгроМост — основные SQL-запросы системы
-- «Текущий момент» для демонстрации зафиксирован: 2026-11-21 18:00:00
-- ============================================================

-- Q1. Каталог для покупателя (FR-06): только одобренные, непросроченные партии с остатком.
--     Фильтр по категории (id = 2 «Свежие овощи»); сначала то, что скорее истекает.
SELECT p.name, f.name AS farm, r.name_ru AS region,
       b.qty_available, p.unit, p.price_per_unit, b.expires_at
FROM product_batches b
JOIN products   p ON p.id = b.product_id
JOIN farms      f ON f.id = p.farm_id
JOIN regions    r ON r.id = f.region_id
WHERE p.moderation_status = 'APPROVED'
  AND p.is_active = 1
  AND b.qty_available > 0
  AND b.expires_at > '2026-11-21 18:00:00'
  AND p.category_id = 2
ORDER BY b.expires_at;

-- Q2. «СЛОЖНОЕ МЕСТО» (FR-08): проверка свежести для покупателя №5 (Алматы),
--     отправка 2026-11-22 09:00. Для каждой партии — вердикт и причина.
SELECT p.name, f.name AS farm,
       h.hours AS transit_h,
       c.max_delivery_hours AS max_h,
       datetime('2026-11-22 09:00:00', '+' || h.hours || ' hours') AS eta,
       b.expires_at,
       CASE
         WHEN c.is_perishable = 0 THEN 'ALLOWED'
         WHEN h.hours > c.max_delivery_hours THEN 'REJECTED: время в пути'
         WHEN datetime('2026-11-22 09:00:00',
                       '+' || (h.hours + c.min_shelf_after_delivery_hours) || ' hours')
              > b.expires_at THEN 'REJECTED: срок годности'
         ELSE 'ALLOWED'
       END AS verdict
FROM product_batches b
JOIN products   p ON p.id = b.product_id
JOIN farms      f ON f.id = p.farm_id
JOIN categories c ON c.id = p.category_id
JOIN users     bu ON bu.id = 5
JOIN v_region_hours h ON h.from_region = f.region_id AND h.to_region = bu.region_id
WHERE p.moderation_status = 'APPROVED' AND b.qty_available > 0
ORDER BY verdict, p.name;
-- Для сравнения замените 5 на 8 (Караганда): большинство позиций получат «время в пути».

-- Q3. Кабинет фермера (FR-10): заказы хозяйства с суммой, статусом и оплатой. Фермер №1 (хозяйства 1 и 2).
SELECT o.id AS order_id, f.name AS farm, u.full_name AS buyer, o.status,
       t.total_amount, pay.status AS payment_status, o.planned_dispatch_at
FROM orders o
JOIN farms f           ON f.id = o.farm_id
JOIN users u           ON u.id = o.buyer_id
JOIN v_order_totals t  ON t.order_id = o.id
LEFT JOIN payments pay ON pay.order_id = o.id
WHERE f.owner_id = 1
ORDER BY o.planned_dispatch_at DESC;

-- Q4. Рейтинг хозяйств по одобренным отзывам (FR-13).
SELECT f.name AS farm, COUNT(rv.id) AS reviews, ROUND(AVG(rv.rating), 2) AS avg_rating
FROM reviews rv
JOIN orders o ON o.id = rv.order_id
JOIN farms  f ON f.id = o.farm_id
WHERE rv.moderation_status = 'APPROVED'
GROUP BY f.id
ORDER BY avg_rating DESC, reviews DESC;

-- Q5. Очередь модератора (FR-05): товары на модерации + верификация хозяйства.
SELECT p.id, p.name, f.name AS farm,
       CASE f.is_verified WHEN 1 THEN 'верифицировано' ELSE 'НЕ верифицировано' END AS farm_status,
       (SELECT COUNT(*) FROM moderation_cases mc WHERE mc.product_id = p.id) AS prev_decisions
FROM products p JOIN farms f ON f.id = p.farm_id
WHERE p.moderation_status = 'PENDING';

-- Q6. Партии, истекающие в ближайшие 72 часа (FR-14): для уведомления фермеру и скидки.
SELECT p.name, f.name AS farm, u.full_name AS farmer, b.qty_available, p.unit,
       b.expires_at,
       ROUND((julianday(b.expires_at) - julianday('2026-11-21 18:00:00')) * 24, 1) AS hours_left
FROM product_batches b
JOIN products p ON p.id = b.product_id
JOIN farms    f ON f.id = p.farm_id
JOIN users    u ON u.id = f.owner_id
WHERE b.qty_available > 0
  AND b.expires_at BETWEEN '2026-11-21 18:00:00' AND datetime('2026-11-21 18:00:00', '+72 hours')
ORDER BY b.expires_at;

-- Q7. Выручка по категориям (без отменённых заказов) — для аналитики.
SELECT c.name_ru AS category, COUNT(DISTINCT o.id) AS orders,
       SUM(i.quantity * i.unit_price) AS revenue
FROM order_items i
JOIN orders o          ON o.id = i.order_id
JOIN product_batches b ON b.id = i.batch_id
JOIN products p        ON p.id = b.product_id
JOIN categories c      ON c.id = p.category_id
WHERE o.status <> 'CANCELLED'
GROUP BY c.id
ORDER BY revenue DESC;
