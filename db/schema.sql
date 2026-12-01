-- ============================================================
-- АгроМост — маркетплейс «фермер ↔ покупатель» (вариант 7)
-- СУБД: SQLite 3.35+ (совместимо по логике с PostgreSQL)
-- Запуск:  sqlite3 agromost.db < schema.sql
--          либо: python db/build_db.py
-- Формат дат везде: 'YYYY-MM-DD HH:MM:SS'
-- ============================================================
PRAGMA foreign_keys = ON;

-- ---------- 1. СТРУКТУРА ----------

CREATE TABLE regions (
    id        INTEGER PRIMARY KEY,
    name_ru   TEXT NOT NULL UNIQUE,
    name_kk   TEXT NOT NULL
);

-- Время в пути между регионами (пара хранится один раз: region_a < region_b)
CREATE TABLE region_transit (
    region_a       INTEGER NOT NULL REFERENCES regions(id),
    region_b       INTEGER NOT NULL REFERENCES regions(id),
    transit_hours  REAL    NOT NULL CHECK (transit_hours > 0),
    PRIMARY KEY (region_a, region_b),
    CHECK (region_a < region_b)
);

CREATE TABLE users (
    id             INTEGER PRIMARY KEY,
    role           TEXT NOT NULL CHECK (role IN ('FARMER','BUYER','MODERATOR')),
    full_name      TEXT NOT NULL,
    email          TEXT NOT NULL UNIQUE,
    phone          TEXT NOT NULL,
    password_hash  TEXT NOT NULL,
    region_id      INTEGER NOT NULL REFERENCES regions(id),
    address        TEXT,
    status         TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','BLOCKED')),
    created_at     TEXT NOT NULL
);

CREATE TABLE farms (
    id           INTEGER PRIMARY KEY,
    owner_id     INTEGER NOT NULL REFERENCES users(id),
    name         TEXT NOT NULL,
    region_id    INTEGER NOT NULL REFERENCES regions(id),
    address      TEXT,
    bin_iin      TEXT NOT NULL,
    is_verified  INTEGER NOT NULL DEFAULT 0 CHECK (is_verified IN (0,1))
);

-- Категория задаёт правила свежести (ядро «сложного места»)
CREATE TABLE categories (
    id                              INTEGER PRIMARY KEY,
    name_ru                         TEXT NOT NULL UNIQUE,
    is_perishable                   INTEGER NOT NULL CHECK (is_perishable IN (0,1)),
    max_delivery_hours              REAL,             -- макс. время в пути
    min_shelf_after_delivery_hours  REAL NOT NULL DEFAULT 0,  -- мин. остаток срока после доставки
    CHECK (is_perishable = 0 OR max_delivery_hours IS NOT NULL)
);

CREATE TABLE products (
    id                INTEGER PRIMARY KEY,
    farm_id           INTEGER NOT NULL REFERENCES farms(id),
    category_id       INTEGER NOT NULL REFERENCES categories(id),
    name              TEXT NOT NULL,
    description       TEXT,
    unit              TEXT NOT NULL CHECK (unit IN ('kg','l','pcs','box')),
    price_per_unit    REAL NOT NULL CHECK (price_per_unit > 0),
    min_order_qty     REAL NOT NULL CHECK (min_order_qty > 0),   -- оптовая партия
    moderation_status TEXT NOT NULL DEFAULT 'PENDING'
                      CHECK (moderation_status IN ('PENDING','APPROVED','REJECTED')),
    is_active         INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1))
);

-- Партия: дата сбора и срок годности относятся к партии, а не к товару
CREATE TABLE product_batches (
    id             INTEGER PRIMARY KEY,
    product_id     INTEGER NOT NULL REFERENCES products(id),
    harvested_at   TEXT NOT NULL,
    expires_at     TEXT NOT NULL,
    qty_available  REAL NOT NULL CHECK (qty_available >= 0),
    CHECK (expires_at > harvested_at)
);

-- total_amount НЕ хранится (вычисляется, см. представление v_order_totals) — 3НФ
CREATE TABLE orders (
    id                  INTEGER PRIMARY KEY,
    buyer_id            INTEGER NOT NULL REFERENCES users(id),
    farm_id             INTEGER NOT NULL REFERENCES farms(id),
    status              TEXT NOT NULL DEFAULT 'NEW'
                        CHECK (status IN ('NEW','CONFIRMED','SHIPPED','DELIVERED','CANCELLED')),
    planned_dispatch_at TEXT NOT NULL,
    delivery_address    TEXT NOT NULL,
    created_at          TEXT NOT NULL
);

CREATE TABLE order_items (
    id          INTEGER PRIMARY KEY,
    order_id    INTEGER NOT NULL REFERENCES orders(id),
    batch_id    INTEGER NOT NULL REFERENCES product_batches(id),
    quantity    REAL NOT NULL CHECK (quantity > 0),
    unit_price  REAL NOT NULL CHECK (unit_price > 0),  -- цена на момент заказа (история)
    UNIQUE (order_id, batch_id)
);

CREATE TABLE deliveries (
    id             INTEGER PRIMARY KEY,
    order_id       INTEGER NOT NULL UNIQUE REFERENCES orders(id),
    provider       TEXT NOT NULL,
    tracking_code  TEXT,
    status         TEXT NOT NULL DEFAULT 'PLANNED'
                   CHECK (status IN ('PLANNED','IN_TRANSIT','DELIVERED','FAILED')),
    dispatched_at  TEXT,
    eta_at         TEXT NOT NULL,
    delivered_at   TEXT
);

CREATE TABLE payments (
    id        INTEGER PRIMARY KEY,
    order_id  INTEGER NOT NULL REFERENCES orders(id),
    method    TEXT NOT NULL CHECK (method IN ('KASPI_PAY','CARD','INVOICE')),
    amount    REAL NOT NULL CHECK (amount > 0),
    status    TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING','PAID','REFUNDED')),
    paid_at   TEXT
);

CREATE TABLE reviews (
    id                INTEGER PRIMARY KEY,
    order_id          INTEGER NOT NULL UNIQUE REFERENCES orders(id),  -- 1 заказ = 1 отзыв
    rating            INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment           TEXT,
    moderation_status TEXT NOT NULL DEFAULT 'PENDING'
                      CHECK (moderation_status IN ('PENDING','APPROVED','HIDDEN')),
    created_at        TEXT NOT NULL
);

CREATE TABLE moderation_cases (
    id            INTEGER PRIMARY KEY,
    product_id    INTEGER NOT NULL REFERENCES products(id),
    moderator_id  INTEGER NOT NULL REFERENCES users(id),
    decision      TEXT NOT NULL CHECK (decision IN ('APPROVED','REJECTED','NEEDS_CHANGES')),
    reason        TEXT,
    decided_at    TEXT NOT NULL
);

CREATE TABLE notifications (
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id),
    type        TEXT NOT NULL CHECK (type IN ('ORDER_STATUS','EXPIRY_WARNING','MODERATION','PAYMENT')),
    channel     TEXT NOT NULL CHECK (channel IN ('SMS','EMAIL','PUSH')),
    message     TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    read_at     TEXT
);

CREATE INDEX idx_products_farm     ON products(farm_id);
CREATE INDEX idx_batches_product   ON product_batches(product_id, expires_at);
CREATE INDEX idx_orders_buyer      ON orders(buyer_id);
CREATE INDEX idx_orders_farm       ON orders(farm_id, status);
CREATE INDEX idx_items_order       ON order_items(order_id);

-- ---------- 2. ПРЕДСТАВЛЕНИЯ ----------

-- Время в пути между любыми двумя регионами (в обе стороны).
-- Тот же регион = 2 ч; нет прямого маршрута = 48 ч (нужен промежуточный хаб).
CREATE VIEW v_region_hours AS
SELECT a.id AS from_region,
       b.id AS to_region,
       CASE WHEN a.id = b.id THEN 2.0
            ELSE COALESCE(
                 (SELECT t.transit_hours FROM region_transit t
                   WHERE t.region_a = MIN(a.id, b.id)
                     AND t.region_b = MAX(a.id, b.id)), 48.0)
       END AS hours
FROM regions a CROSS JOIN regions b;

CREATE VIEW v_order_totals AS
SELECT o.id AS order_id,
       SUM(i.quantity * i.unit_price) AS total_amount
FROM orders o JOIN order_items i ON i.order_id = o.id
GROUP BY o.id;

-- ---------- 3. ТРИГГЕРЫ (бизнес-правила на уровне БД) ----------

-- «СЛОЖНОЕ МЕСТО»: правило свежести.
-- Для скоропортящихся товаров запрещаем позицию, если
--   (1) время в пути > лимита категории, ИЛИ
--   (2) отправка + время в пути + мин. остаток срока > expires_at партии.
CREATE TRIGGER trg_freshness_check
BEFORE INSERT ON order_items
FOR EACH ROW
WHEN EXISTS (
    SELECT 1
    FROM orders o
    JOIN users bu            ON bu.id = o.buyer_id
    JOIN product_batches b   ON b.id  = NEW.batch_id
    JOIN products p          ON p.id  = b.product_id
    JOIN farms f             ON f.id  = p.farm_id
    JOIN categories c        ON c.id  = p.category_id
    JOIN v_region_hours h    ON h.from_region = f.region_id
                            AND h.to_region   = bu.region_id
    WHERE o.id = NEW.order_id
      AND c.is_perishable = 1
      AND ( h.hours > c.max_delivery_hours
            OR datetime(o.planned_dispatch_at,
                        '+' || (h.hours + c.min_shelf_after_delivery_hours) || ' hours')
               > b.expires_at )
)
BEGIN
    SELECT RAISE(ABORT, 'FRESHNESS_RULE_VIOLATION: товар не успеет дойти свежим');
END;

-- Позиция должна принадлежать хозяйству заказа и одобренному товару
CREATE TRIGGER trg_item_consistency
BEFORE INSERT ON order_items
FOR EACH ROW
WHEN EXISTS (
    SELECT 1
    FROM orders o
    JOIN product_batches b ON b.id = NEW.batch_id
    JOIN products p        ON p.id = b.product_id
    WHERE o.id = NEW.order_id
      AND (p.farm_id <> o.farm_id OR p.moderation_status <> 'APPROVED' OR p.is_active = 0)
)
BEGIN
    SELECT RAISE(ABORT, 'ORDER_ITEM_INVALID: чужое хозяйство или товар не одобрен');
END;

-- Резервирование остатка (CHECK qty_available >= 0 не даст продать больше, чем есть)
CREATE TRIGGER trg_item_reserve
AFTER INSERT ON order_items
FOR EACH ROW
BEGIN
    UPDATE product_batches
       SET qty_available = qty_available - NEW.quantity
     WHERE id = NEW.batch_id;
END;

-- ---------- 4. ТЕСТОВЫЕ ДАННЫЕ ----------

INSERT INTO regions (id, name_ru, name_kk) VALUES
 (1,'Алматы','Алматы'),
 (2,'Алматинская область','Алматы облысы'),
 (3,'Астана','Астана'),
 (4,'Шымкент','Шымкент'),
 (5,'Караганда','Қарағанды'),
 (6,'Туркестанская область','Түркістан облысы'),
 (7,'Актобе','Ақтөбе'),
 (8,'Павлодар','Павлодар');

INSERT INTO region_transit (region_a, region_b, transit_hours) VALUES
 (1,2, 3.0), (1,3,16.0), (1,4, 9.0), (1,5,14.0), (2,4, 8.0),
 (3,4,13.0), (3,5, 3.5), (3,8, 7.5), (4,6, 2.0), (5,8, 8.0);

INSERT INTO users (id, role, full_name, email, phone, password_hash, region_id, address, status, created_at) VALUES
 (1,'FARMER','Нурлан Сейтов','nurlan.seitov@example.kz','+77010000001','$2b$12$demo_hash_1',2,'Алматинская обл., Карасайский р-н','ACTIVE','2026-09-01 10:00:00'),
 (2,'FARMER','Гульнара Ахметова','gulnara.akhmetova@example.kz','+77010000002','$2b$12$demo_hash_2',4,'г. Шымкент, Каратауский р-н','ACTIVE','2026-09-03 11:00:00'),
 (3,'FARMER','Ерлан Базарбаев','erlan.bazarbaev@example.kz','+77010000003','$2b$12$demo_hash_3',3,'Акмолинская обл., пригород Астаны','ACTIVE','2026-09-05 09:30:00'),
 (4,'FARMER','Айжан Каримова','aizhan.karimova@example.kz','+77010000004','$2b$12$demo_hash_4',6,'Туркестанская обл., г. Туркестан','ACTIVE','2026-10-10 12:00:00'),
 (5,'BUYER','Асем Тлеубаева','asem.tleubaeva@example.kz','+77020000005','$2b$12$demo_hash_5',1,'г. Алматы, ул. Жандосова 58','ACTIVE','2026-09-10 15:00:00'),
 (6,'BUYER','Данияр Омаров','daniyar.omarov@example.kz','+77020000006','$2b$12$demo_hash_6',3,'г. Астана, пр. Кабанбай батыра 10','ACTIVE','2026-09-12 16:00:00'),
 (7,'BUYER','Мадина Жуманова','madina.zhumanova@example.kz','+77020000007','$2b$12$demo_hash_7',4,'г. Шымкент, ул. Тауке хана 25','ACTIVE','2026-09-15 10:30:00'),
 (8,'BUYER','Руслан Ким','ruslan.kim@example.kz','+77020000008','$2b$12$demo_hash_8',5,'г. Караганда, пр. Бухар-жырау 40','ACTIVE','2026-10-01 14:00:00'),
 (9,'MODERATOR','Бауыржан Оспанов','bauyrzhan.ospanov@example.kz','+77030000009','$2b$12$demo_hash_9',1,NULL,'ACTIVE','2026-08-20 09:00:00'),
 (10,'MODERATOR','Салтанат Ермекова','saltanat.ermekova@example.kz','+77030000010','$2b$12$demo_hash_10',3,NULL,'ACTIVE','2026-08-20 09:05:00');

INSERT INTO farms (id, owner_id, name, region_id, address, bin_iin, is_verified) VALUES
 (1,1,'КХ «Қарасай Агро»',2,'Карасайский р-н','120340012345',1),
 (2,1,'Теплицы Талгар',2,'Талгарский р-н','120340012345',1),
 (3,2,'Ферма «Оңтүстік»',4,'г. Шымкент','150540054321',1),
 (4,3,'Акмола Милк',3,'пригород Астаны','180740098765',1),
 (5,4,'Пасека «Түркістан»',6,'г. Туркестан','200140011111',0);

INSERT INTO categories (id, name_ru, is_perishable, max_delivery_hours, min_shelf_after_delivery_hours) VALUES
 (1,'Молочная продукция',1,24,48),
 (2,'Свежие овощи',1,36,48),
 (3,'Ягоды и зелень',1,12,12),
 (4,'Мясо охлаждённое',1,24,72),
 (5,'Фрукты',1,48,96),
 (6,'Мёд и крупы',0,NULL,0);

INSERT INTO products (id, farm_id, category_id, name, description, unit, price_per_unit, min_order_qty, moderation_status, is_active) VALUES
 (1,4,1,'Молоко 3,2%','Фермерское пастеризованное молоко','l',280,50,'APPROVED',1),
 (2,4,1,'Творог 9%','Домашний творог','kg',1400,10,'APPROVED',1),
 (3,2,2,'Помидоры тепличные','Сорт «Розовый», калибр 60+','kg',650,20,'APPROVED',1),
 (4,2,2,'Огурцы тепличные','Гладкие, 12–15 см','kg',500,20,'APPROVED',1),
 (5,3,3,'Клубника','Свежая клубника, 1-й сорт','kg',2500,5,'APPROVED',1),
 (6,1,4,'Говядина охлаждённая','Лопаточная часть','kg',3200,10,'APPROVED',1),
 (7,1,5,'Яблоки Апорт','Алматинский апорт','kg',600,50,'APPROVED',1),
 (8,5,6,'Мёд цветочный','Горный мёд, 2026 г.','kg',4500,5,'PENDING',0);

INSERT INTO product_batches (id, product_id, harvested_at, expires_at, qty_available) VALUES
 (1,1,'2026-11-20 06:00:00','2026-11-26 06:00:00',800),
 (2,1,'2026-11-21 06:00:00','2026-11-28 06:00:00',600),
 (3,2,'2026-11-20 08:00:00','2026-11-25 08:00:00',120),
 (4,3,'2026-11-21 05:00:00','2026-11-28 05:00:00',400),
 (5,4,'2026-11-19 05:00:00','2026-11-24 05:00:00',300),
 (6,5,'2026-11-21 04:00:00','2026-11-23 04:00:00',60),
 (7,6,'2026-11-20 10:00:00','2026-11-27 10:00:00',150),
 (8,7,'2026-11-10 08:00:00','2026-12-20 08:00:00',2000),
 (9,8,'2026-09-01 08:00:00','2028-09-01 08:00:00',100);

INSERT INTO orders (id, buyer_id, farm_id, status, planned_dispatch_at, delivery_address, created_at) VALUES
 (1,5,2,'DELIVERED','2026-11-21 06:00:00','г. Алматы, ул. Жандосова 58','2026-11-20 18:30:00'),
 (2,5,1,'DELIVERED','2026-11-21 07:00:00','г. Алматы, ул. Жандосова 58','2026-11-20 18:45:00'),
 (3,6,4,'DELIVERED','2026-11-20 12:00:00','г. Астана, пр. Кабанбай батыра 10','2026-11-20 09:00:00'),
 (4,7,2,'DELIVERED','2026-11-21 08:00:00','г. Шымкент, ул. Тауке хана 25','2026-11-20 19:10:00'),
 (5,8,4,'NEW','2026-11-22 06:00:00','г. Караганда, пр. Бухар-жырау 40','2026-11-21 16:00:00'),
 (6,5,1,'CANCELLED','2026-11-22 08:00:00','г. Алматы, ул. Жандосова 58','2026-11-21 10:00:00'),
 (7,7,3,'DELIVERED','2026-11-21 07:30:00','г. Шымкент, ул. Тауке хана 25','2026-11-20 20:00:00');

-- Каждая вставка проходит через trg_freshness_check (данные валидны по правилу свежести)
INSERT INTO order_items (id, order_id, batch_id, quantity, unit_price) VALUES
 (1,1,4, 50,650),
 (2,2,7, 30,3200),
 (3,2,8,100,600),
 (4,3,1,200,280),
 (5,3,3, 30,1400),
 (6,4,4, 80,650),
 (7,5,1,100,280),
 (8,5,2,100,280),
 (9,6,8,200,600),
 (10,7,6, 10,2500);

-- Заказ №6 отменён: возвращаем зарезервированный остаток (в приложении это делает OrderService)
UPDATE product_batches SET qty_available = qty_available + 200 WHERE id = 8;

INSERT INTO deliveries (id, order_id, provider, tracking_code, status, dispatched_at, eta_at, delivered_at) VALUES
 (1,1,'Партнёр-логистика','AM-0001','DELIVERED','2026-11-21 06:00:00','2026-11-21 09:00:00','2026-11-21 09:10:00'),
 (2,2,'Партнёр-логистика','AM-0002','DELIVERED','2026-11-21 07:00:00','2026-11-21 10:00:00','2026-11-21 10:20:00'),
 (3,3,'Партнёр-логистика','AM-0003','DELIVERED','2026-11-20 12:00:00','2026-11-20 14:00:00','2026-11-20 14:05:00'),
 (4,4,'Партнёр-логистика','AM-0004','DELIVERED','2026-11-21 08:00:00','2026-11-21 16:00:00','2026-11-21 16:20:00'),
 (5,5,'Партнёр-логистика','AM-0005','PLANNED',NULL,'2026-11-22 09:30:00',NULL),
 (6,7,'Партнёр-логистика','AM-0007','DELIVERED','2026-11-21 07:30:00','2026-11-21 09:30:00','2026-11-21 09:40:00');

INSERT INTO payments (id, order_id, method, amount, status, paid_at) VALUES
 (1,1,'KASPI_PAY', 32500,'PAID','2026-11-20 19:00:00'),
 (2,2,'KASPI_PAY',156000,'PAID','2026-11-20 19:05:00'),
 (3,3,'INVOICE',   98000,'PAID','2026-11-20 20:00:00'),
 (4,4,'KASPI_PAY', 52000,'PAID','2026-11-20 19:15:00'),
 (5,5,'KASPI_PAY', 56000,'PENDING',NULL),
 (6,6,'CARD',     120000,'REFUNDED','2026-11-21 11:00:00'),
 (7,7,'CARD',      25000,'PAID','2026-11-20 20:05:00');

INSERT INTO reviews (id, order_id, rating, comment, moderation_status, created_at) VALUES
 (1,1,5,'Помидоры свежие, доставили вовремя','APPROVED','2026-11-21 12:00:00'),
 (2,2,4,'Мясо хорошее, упаковка могла быть лучше','APPROVED','2026-11-21 13:00:00'),
 (3,3,5,'Отличное молоко и творог','APPROVED','2026-11-20 18:00:00'),
 (4,4,3,'Помидоры мелковаты для заявленного калибра','PENDING','2026-11-21 17:00:00'),
 (5,7,5,'Клубника как с грядки','APPROVED','2026-11-21 11:00:00');

INSERT INTO moderation_cases (id, product_id, moderator_id, decision, reason, decided_at) VALUES
 (1,1,9,'APPROVED','Документы в порядке','2026-09-02 10:00:00'),
 (2,2,9,'APPROVED','Документы в порядке','2026-09-02 10:20:00'),
 (3,3,10,'APPROVED','Сертификат соответствия приложен','2026-09-06 11:00:00'),
 (4,4,10,'NEEDS_CHANGES','Нет фото упаковки и маркировки','2026-09-06 11:10:00'),
 (5,4,10,'APPROVED','Фото добавлено','2026-09-07 09:00:00'),
 (6,5,9,'APPROVED','Фитосанитарные документы проверены','2026-10-02 10:00:00'),
 (7,6,9,'APPROVED','Ветеринарное свидетельство проверено','2026-09-08 10:00:00'),
 (8,7,10,'APPROVED','Документы в порядке','2026-09-08 10:30:00');

INSERT INTO notifications (id, user_id, type, channel, message, created_at, read_at) VALUES
 (1,2,'ORDER_STATUS','SMS','Новый заказ №1 от покупателя Асем Тлеубаева','2026-11-20 18:30:00','2026-11-20 18:40:00'),
 (2,5,'ORDER_STATUS','PUSH','Заказ №1 передан в доставку','2026-11-21 06:05:00','2026-11-21 06:30:00'),
 (3,5,'PAYMENT','EMAIL','Оплата заказа №2 получена: 156 000 ₸','2026-11-20 19:05:00',NULL),
 (4,1,'EXPIRY_WARNING','PUSH','Партия огурцов истекает через 24 ч (24.11.2026 05:00)','2026-11-23 05:00:00',NULL),
 (5,3,'MODERATION','EMAIL','Товар «Творог 9%» одобрен модератором','2026-09-02 10:20:00','2026-09-02 11:00:00'),
 (6,2,'ORDER_STATUS','SMS','Новый заказ №4 от покупателя Мадина Жуманова','2026-11-20 19:10:00','2026-11-20 19:20:00'),
 (7,8,'ORDER_STATUS','PUSH','Заказ №5 ожидает подтверждения фермером','2026-11-21 16:00:00',NULL),
 (8,5,'ORDER_STATUS','PUSH','Заказ №6 отменён, оплата возвращена','2026-11-21 11:00:00','2026-11-21 11:30:00');
