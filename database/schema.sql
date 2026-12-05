-- SaigonBite Food Delivery Hub System - SQLite Database Schema
-- Author: Dinh Ngoc Hoa (524K0031) & Team
-- Aligned with Final Design Class Diagrams (UC1 - UC6) and Order State Machine

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------------------
-- 1. Customer Generalization (Class Table Inheritance: Supertype + Subtypes)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS customers (
    customer_id         TEXT PRIMARY KEY,
    full_name           TEXT NOT NULL,
    preferred_language  TEXT NOT NULL DEFAULT 'vi',
    customer_type       TEXT NOT NULL CHECK (customer_type IN ('LOCAL', 'FOREIGN_TOURIST')),
    created_at          TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS local_customers (
    customer_id         TEXT PRIMARY KEY REFERENCES customers(customer_id) ON DELETE CASCADE,
    phone_number        TEXT NOT NULL UNIQUE,
    district            TEXT NOT NULL,
    loyalty_points      INTEGER NOT NULL DEFAULT 0 CHECK (loyalty_points >= 0)
);

CREATE TABLE IF NOT EXISTS foreign_tourists (
    customer_id         TEXT PRIMARY KEY REFERENCES customers(customer_id) ON DELETE CASCADE,
    nationality         TEXT NOT NULL,
    passport_number     TEXT NOT NULL,
    hotel_name          TEXT,
    preferred_currency  TEXT NOT NULL DEFAULT 'VND'
);

CREATE TABLE IF NOT EXISTS delivery_addresses (
    address_id          TEXT PRIMARY KEY,
    customer_id         TEXT NOT NULL REFERENCES customers(customer_id) ON DELETE CASCADE,
    full_address        TEXT NOT NULL,
    latitude            REAL NOT NULL,
    longitude           REAL NOT NULL,
    is_default          INTEGER NOT NULL DEFAULT 0 CHECK (is_default IN (0, 1))
);

-- ---------------------------------------------------------------------------
-- 2. Actors / Staff & Hubs
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS admins (
    admin_id            TEXT PRIMARY KEY,
    full_name           TEXT NOT NULL,
    email               TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS hubs (
    hub_id                      TEXT PRIMARY KEY,
    name                        TEXT NOT NULL UNIQUE,
    address                     TEXT NOT NULL,
    latitude                    REAL NOT NULL,
    longitude                   REAL NOT NULL,
    capacity_limit              INTEGER NOT NULL CHECK (capacity_limit > 0),
    max_delivery_distance_km    REAL NOT NULL CHECK (max_delivery_distance_km > 0),
    is_quiet_hub                INTEGER NOT NULL DEFAULT 0 CHECK (is_quiet_hub IN (0, 1))
);

CREATE TABLE IF NOT EXISTS kitchen_staff (
    staff_id            TEXT PRIMARY KEY,
    hub_id              TEXT NOT NULL REFERENCES hubs(hub_id) ON DELETE RESTRICT,
    full_name           TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS shippers (
    shipper_id          TEXT PRIMARY KEY,
    full_name           TEXT NOT NULL,
    phone_number        TEXT NOT NULL UNIQUE
);

-- ---------------------------------------------------------------------------
-- 3. Catalogue (Brand, MenuItem, Association Class HubMenuItem)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS brands (
    brand_id            TEXT PRIMARY KEY,
    name                TEXT NOT NULL UNIQUE,
    is_archived         INTEGER NOT NULL DEFAULT 0 CHECK (is_archived IN (0, 1)),
    managed_by_admin_id TEXT REFERENCES admins(admin_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS menu_items (
    menu_item_id        TEXT PRIMARY KEY,
    brand_id            TEXT NOT NULL REFERENCES brands(brand_id) ON DELETE RESTRICT,
    name                TEXT NOT NULL,
    description         TEXT NOT NULL DEFAULT '',
    base_price          REAL NOT NULL CHECK (base_price >= 0),
    is_archived         INTEGER NOT NULL DEFAULT 0 CHECK (is_archived IN (0, 1)),
    managed_by_admin_id TEXT REFERENCES admins(admin_id) ON DELETE SET NULL
);

-- Association class between Hub and MenuItem (UC1, UC2, UC3, UC5)
CREATE TABLE IF NOT EXISTS hub_menu_items (
    hub_menu_item_id    TEXT PRIMARY KEY,
    hub_id              TEXT NOT NULL REFERENCES hubs(hub_id) ON DELETE CASCADE,
    menu_item_id        TEXT NOT NULL REFERENCES menu_items(menu_item_id) ON DELETE CASCADE,
    availability        TEXT NOT NULL DEFAULT 'Available' CHECK (availability IN ('Available', 'Unavailable')),
    updated_at          TEXT NOT NULL,
    UNIQUE (hub_id, menu_item_id)
);

-- ---------------------------------------------------------------------------
-- 4. Promotions / Vouchers
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS vouchers (
    voucher_id          TEXT PRIMARY KEY,
    code                TEXT NOT NULL UNIQUE,
    discount_type       TEXT NOT NULL CHECK (discount_type IN ('Percentage', 'FixedAmount')),
    discount_value      REAL NOT NULL CHECK (discount_value > 0),
    valid_from          TEXT NOT NULL,
    valid_until         TEXT NOT NULL,
    min_item_subtotal   REAL NOT NULL DEFAULT 0 CHECK (min_item_subtotal >= 0),
    total_usage_limit   INTEGER NOT NULL CHECK (total_usage_limit > 0),
    per_customer_limit  INTEGER NOT NULL CHECK (per_customer_limit > 0),
    is_active           INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

-- ---------------------------------------------------------------------------
-- 5. Orders, OrderItems & VoucherUsages
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS orders (
    order_id                TEXT PRIMARY KEY,
    customer_id             TEXT NOT NULL REFERENCES customers(customer_id) ON DELETE RESTRICT,
    hub_id                  TEXT NOT NULL REFERENCES hubs(hub_id) ON DELETE RESTRICT,
    voucher_id              TEXT REFERENCES vouchers(voucher_id) ON DELETE SET NULL,
    delivery_address_id     TEXT REFERENCES delivery_addresses(address_id) ON DELETE SET NULL,
    status                  TEXT NOT NULL CHECK (
        status IN (
            'Pending',
            'Accepted',
            'Preparing',
            'Ready',
            'InDelivery',
            'Delivered',
            'Rejected',
            'Failed',
            'Cancelled'
        )
    ),
    placed_at               TEXT NOT NULL,
    delivery_address        TEXT NOT NULL,
    delivery_contact        TEXT NOT NULL,
    distance_km             REAL NOT NULL CHECK (distance_km >= 0),
    item_subtotal           REAL NOT NULL CHECK (item_subtotal >= 0),
    delivery_fee            REAL NOT NULL DEFAULT 0 CHECK (delivery_fee >= 0),
    surcharge               REAL NOT NULL DEFAULT 0 CHECK (surcharge >= 0),
    voucher_discount        REAL NOT NULL DEFAULT 0 CHECK (voucher_discount >= 0),
    total_amount            REAL NOT NULL CHECK (total_amount >= 0),
    accepted_at             TEXT,
    preparation_started_at  TEXT,
    ready_at                TEXT,
    delivered_at            TEXT,
    rejection_reason        TEXT
);

CREATE TABLE IF NOT EXISTS voucher_usages (
    usage_id            TEXT PRIMARY KEY,
    voucher_id          TEXT NOT NULL REFERENCES vouchers(voucher_id) ON DELETE RESTRICT,
    customer_id         TEXT NOT NULL REFERENCES customers(customer_id) ON DELETE RESTRICT,
    order_id            TEXT NOT NULL UNIQUE REFERENCES orders(order_id) ON DELETE CASCADE,
    used_at             TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS order_items (
    order_item_id       TEXT PRIMARY KEY,
    order_id            TEXT NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
    menu_item_id        TEXT NOT NULL REFERENCES menu_items(menu_item_id) ON DELETE RESTRICT,
    hub_menu_item_id    TEXT REFERENCES hub_menu_items(hub_menu_item_id) ON DELETE SET NULL,
    item_name_at_order  TEXT NOT NULL,
    quantity            INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_at_order REAL NOT NULL CHECK (unit_price_at_order >= 0),
    allocated_discount  REAL NOT NULL DEFAULT 0 CHECK (allocated_discount >= 0)
);

-- ---------------------------------------------------------------------------
-- 6. Payment, Delivery, Kitchen StockIssue & ItemRefund
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS payments (
    payment_id              TEXT PRIMARY KEY,
    order_id                TEXT NOT NULL UNIQUE REFERENCES orders(order_id) ON DELETE CASCADE,
    collected_by_shipper_id TEXT REFERENCES shippers(shipper_id) ON DELETE SET NULL,
    method                  TEXT NOT NULL CHECK (method IN ('COD', 'Online')),
    status                  TEXT NOT NULL CHECK (status IN ('Unpaid', 'Paid', 'Refunded')),
    amount_due              REAL NOT NULL CHECK (amount_due >= 0),
    amount_collected        REAL CHECK (amount_collected >= 0),
    transaction_ref         TEXT,
    paid_at                 TEXT,
    collected_at            TEXT,
    discrepancy_reason      TEXT,
    office_review_required  INTEGER NOT NULL DEFAULT 0 CHECK (office_review_required IN (0, 1)),
    refunded_amount         REAL NOT NULL DEFAULT 0 CHECK (refunded_amount >= 0),
    refunded_at             TEXT
);

CREATE TABLE IF NOT EXISTS deliveries (
    delivery_id             TEXT PRIMARY KEY,
    order_id                TEXT NOT NULL UNIQUE REFERENCES orders(order_id) ON DELETE CASCADE,
    shipper_id              TEXT NOT NULL REFERENCES shippers(shipper_id) ON DELETE RESTRICT,
    status                  TEXT NOT NULL CHECK (status IN ('Assigned', 'InDelivery', 'Delivered', 'Failed')),
    picked_up_at            TEXT,
    delivered_at            TEXT,
    failed_at               TEXT,
    failure_reason          TEXT,
    contact_attempts        INTEGER NOT NULL DEFAULT 0 CHECK (contact_attempts >= 0),
    office_review_required  INTEGER NOT NULL DEFAULT 0 CHECK (office_review_required IN (0, 1))
);

CREATE TABLE IF NOT EXISTS stock_issues (
    issue_id                TEXT PRIMARY KEY,
    order_item_id           TEXT NOT NULL REFERENCES order_items(order_item_id) ON DELETE CASCADE,
    reported_by_staff_id    TEXT NOT NULL REFERENCES kitchen_staff(staff_id) ON DELETE RESTRICT,
    reason                  TEXT NOT NULL,
    reported_at             TEXT NOT NULL,
    review_status           TEXT NOT NULL DEFAULT 'Open' CHECK (review_status IN ('Open', 'Resolved'))
);

CREATE TABLE IF NOT EXISTS item_refunds (
    refund_id           TEXT PRIMARY KEY,
    order_item_id       TEXT NOT NULL REFERENCES order_items(order_item_id) ON DELETE CASCADE,
    amount              REAL NOT NULL CHECK (amount > 0),
    recorded_at         TEXT NOT NULL,
    reason              TEXT NOT NULL
);

-- ---------------------------------------------------------------------------
-- 7. Indexes for common UC queries
-- ---------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_orders_hub_status ON orders(hub_id, status);
CREATE INDEX IF NOT EXISTS idx_orders_placed_at ON orders(placed_at);
CREATE INDEX IF NOT EXISTS idx_orders_delivered_at ON orders(delivered_at);
CREATE INDEX IF NOT EXISTS idx_order_items_order ON order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_hub_menu_items_hub ON hub_menu_items(hub_id, availability);
CREATE INDEX IF NOT EXISTS idx_deliveries_shipper_status ON deliveries(shipper_id, status);
CREATE INDEX IF NOT EXISTS idx_stock_issues_item_status ON stock_issues(order_item_id, review_status);
CREATE INDEX IF NOT EXISTS idx_item_refunds_order_item ON item_refunds(order_item_id);
