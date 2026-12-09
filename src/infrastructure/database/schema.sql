-- SaigonBite Food Delivery Hub System - Database Schema
-- Portable SQL: runs on MySQL 8 (Docker) and SQLite (local run & tests).
-- Foreign keys are table-level because MySQL ignores inline column REFERENCES.
-- Author: Dinh Ngoc Hoa (524K0031) & Team
-- Aligned with Final Design Class Diagrams (UC1 - UC6) and Order State Machine


-- ---------------------------------------------------------------------------
-- 1. Customer Generalization (Class Table Inheritance: Supertype + Subtypes)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS customers (
    customer_id         VARCHAR(255) PRIMARY KEY,
    full_name           VARCHAR(255) NOT NULL,
    preferred_language  VARCHAR(255) NOT NULL DEFAULT 'vi',
    customer_type       VARCHAR(255) NOT NULL CHECK (customer_type IN ('LOCAL', 'FOREIGN_TOURIST')),
    created_at          VARCHAR(255) NOT NULL
);

CREATE TABLE IF NOT EXISTS local_customers (
    customer_id         VARCHAR(255) PRIMARY KEY,
    phone_number        VARCHAR(255) NOT NULL UNIQUE,
    district            VARCHAR(255) NOT NULL,
    loyalty_points      INTEGER NOT NULL DEFAULT 0 CHECK (loyalty_points >= 0),
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS foreign_tourists (
    customer_id         VARCHAR(255) PRIMARY KEY,
    nationality         VARCHAR(255) NOT NULL,
    passport_number     VARCHAR(255) NOT NULL,
    email               VARCHAR(255) NOT NULL UNIQUE,  -- tourists register and sign in with it (no Vietnamese phone)
    hotel_name          VARCHAR(255),
    preferred_currency  VARCHAR(255) NOT NULL DEFAULT 'VND',
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS delivery_addresses (
    address_id          VARCHAR(255) PRIMARY KEY,
    customer_id         VARCHAR(255) NOT NULL,
    full_address        VARCHAR(1000) NOT NULL,
    latitude            REAL NOT NULL,
    longitude           REAL NOT NULL,
    is_default          INTEGER NOT NULL DEFAULT 0 CHECK (is_default IN (0, 1)),
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------------
-- 2. Actors / Staff & Hubs
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS admins (
    admin_id            VARCHAR(255) PRIMARY KEY,
    full_name           VARCHAR(255) NOT NULL,
    email               VARCHAR(255) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS hubs (
    hub_id                      VARCHAR(255) PRIMARY KEY,
    name                        VARCHAR(255) NOT NULL UNIQUE,
    address                     VARCHAR(1000) NOT NULL,
    latitude                    REAL NOT NULL,
    longitude                   REAL NOT NULL,
    capacity_limit              INTEGER NOT NULL CHECK (capacity_limit > 0),
    max_delivery_distance_km    REAL NOT NULL CHECK (max_delivery_distance_km > 0),
    is_quiet_hub                INTEGER NOT NULL DEFAULT 0 CHECK (is_quiet_hub IN (0, 1))
);

CREATE TABLE IF NOT EXISTS kitchen_staff (
    staff_id            VARCHAR(255) PRIMARY KEY,
    hub_id              VARCHAR(255) NOT NULL,
    full_name           VARCHAR(255) NOT NULL,
    FOREIGN KEY (hub_id) REFERENCES hubs(hub_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS shippers (
    shipper_id          VARCHAR(255) PRIMARY KEY,
    full_name           VARCHAR(255) NOT NULL,
    phone_number        VARCHAR(255) NOT NULL UNIQUE
);

-- Back-office actors from the CRUD Check (sign-in accounts for permissions, NFR-02)
CREATE TABLE IF NOT EXISTS managers (
    manager_id          VARCHAR(255) PRIMARY KEY,
    full_name           VARCHAR(255) NOT NULL
);

CREATE TABLE IF NOT EXISTS office_staff (
    office_staff_id     VARCHAR(255) PRIMARY KEY,
    full_name           VARCHAR(255) NOT NULL
);

-- Sign-in accounts ("Manage user accounts"). person_id is the id in the role's own table
-- (customers, kitchen_staff, shippers, admins, managers, office_staff); the app checks it exists.
CREATE TABLE IF NOT EXISTS user_accounts (
    username            VARCHAR(255) PRIMARY KEY,
    password_hash       VARCHAR(255) NOT NULL,
    role                VARCHAR(255) NOT NULL CHECK (role IN ('customer', 'kitchen_staff', 'shipper', 'admin', 'manager', 'office_staff')),
    person_id           VARCHAR(255) NOT NULL,
    is_active           INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    UNIQUE (role, person_id)
);

-- ---------------------------------------------------------------------------
-- 3. Catalogue (Brand, MenuItem, Association Class HubMenuItem)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS brands (
    brand_id            VARCHAR(255) PRIMARY KEY,
    name                VARCHAR(255) NOT NULL UNIQUE,
    is_archived         INTEGER NOT NULL DEFAULT 0 CHECK (is_archived IN (0, 1)),
    managed_by_admin_id VARCHAR(255),
    FOREIGN KEY (managed_by_admin_id) REFERENCES admins(admin_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS menu_items (
    menu_item_id        VARCHAR(255) PRIMARY KEY,
    brand_id            VARCHAR(255) NOT NULL,
    name                VARCHAR(255) NOT NULL,
    description         VARCHAR(1000) NOT NULL DEFAULT '',
    base_price          REAL NOT NULL CHECK (base_price >= 0),
    is_archived         INTEGER NOT NULL DEFAULT 0 CHECK (is_archived IN (0, 1)),
    managed_by_admin_id VARCHAR(255),
    FOREIGN KEY (brand_id) REFERENCES brands(brand_id) ON DELETE RESTRICT,
    FOREIGN KEY (managed_by_admin_id) REFERENCES admins(admin_id) ON DELETE SET NULL
);

-- Association class between Hub and MenuItem (UC1, UC2, UC3, UC5)
CREATE TABLE IF NOT EXISTS hub_menu_items (
    hub_menu_item_id    VARCHAR(255) PRIMARY KEY,
    hub_id              VARCHAR(255) NOT NULL,
    menu_item_id        VARCHAR(255) NOT NULL,
    availability        VARCHAR(255) NOT NULL DEFAULT 'Available' CHECK (availability IN ('Available', 'Unavailable')),
    updated_at          VARCHAR(255) NOT NULL,
    UNIQUE (hub_id, menu_item_id),
    FOREIGN KEY (hub_id) REFERENCES hubs(hub_id) ON DELETE CASCADE,
    FOREIGN KEY (menu_item_id) REFERENCES menu_items(menu_item_id) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------------
-- 4. Promotions / Vouchers
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS vouchers (
    voucher_id          VARCHAR(255) PRIMARY KEY,
    code                VARCHAR(255) NOT NULL UNIQUE,
    discount_type       VARCHAR(255) NOT NULL CHECK (discount_type IN ('Percentage', 'FixedAmount')),
    discount_value      REAL NOT NULL CHECK (discount_value > 0),
    valid_from          VARCHAR(255) NOT NULL,
    valid_until         VARCHAR(255) NOT NULL,
    min_item_subtotal   REAL NOT NULL DEFAULT 0 CHECK (min_item_subtotal >= 0),
    total_usage_limit   INTEGER NOT NULL CHECK (total_usage_limit > 0),
    per_customer_limit  INTEGER NOT NULL CHECK (per_customer_limit > 0),
    is_active           INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    -- Optional scope (A-01): NULL means valid at every hub / for every brand.
    -- RESTRICT: a scoped voucher is a dependent record, so its brand is archived rather than deleted (A-08).
    hub_id              VARCHAR(255),
    brand_id            VARCHAR(255),
    FOREIGN KEY (hub_id) REFERENCES hubs(hub_id) ON DELETE RESTRICT,
    FOREIGN KEY (brand_id) REFERENCES brands(brand_id) ON DELETE RESTRICT
);

-- ---------------------------------------------------------------------------
-- 5. Orders, OrderItems & VoucherUsages
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS orders (
    order_id                VARCHAR(255) PRIMARY KEY,
    customer_id             VARCHAR(255) NOT NULL,
    hub_id                  VARCHAR(255) NOT NULL,
    voucher_id              VARCHAR(255),
    delivery_address_id     VARCHAR(255),
    status                  VARCHAR(255) NOT NULL CHECK (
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
    placed_at               VARCHAR(255) NOT NULL,
    delivery_address        VARCHAR(1000) NOT NULL,
    delivery_contact        VARCHAR(255) NOT NULL,
    distance_km             REAL NOT NULL CHECK (distance_km >= 0),
    item_subtotal           REAL NOT NULL CHECK (item_subtotal >= 0),
    delivery_fee            REAL NOT NULL DEFAULT 0 CHECK (delivery_fee >= 0),
    surcharge               REAL NOT NULL DEFAULT 0 CHECK (surcharge >= 0),
    voucher_discount        REAL NOT NULL DEFAULT 0 CHECK (voucher_discount >= 0),
    total_amount            REAL NOT NULL CHECK (total_amount >= 0),
    accepted_at             VARCHAR(255),
    preparation_started_at  VARCHAR(255),
    ready_at                VARCHAR(255),
    delivered_at            VARCHAR(255),
    rejection_reason        VARCHAR(1000),
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id) ON DELETE RESTRICT,
    FOREIGN KEY (hub_id) REFERENCES hubs(hub_id) ON DELETE RESTRICT,
    FOREIGN KEY (voucher_id) REFERENCES vouchers(voucher_id) ON DELETE SET NULL,
    FOREIGN KEY (delivery_address_id) REFERENCES delivery_addresses(address_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS voucher_usages (
    usage_id            VARCHAR(255) PRIMARY KEY,
    voucher_id          VARCHAR(255) NOT NULL,
    customer_id         VARCHAR(255) NOT NULL,
    order_id            VARCHAR(255) NOT NULL UNIQUE,
    used_at             VARCHAR(255) NOT NULL,
    FOREIGN KEY (voucher_id) REFERENCES vouchers(voucher_id) ON DELETE RESTRICT,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id) ON DELETE RESTRICT,
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS order_items (
    order_item_id       VARCHAR(255) PRIMARY KEY,
    order_id            VARCHAR(255) NOT NULL,
    menu_item_id        VARCHAR(255) NOT NULL,
    hub_menu_item_id    VARCHAR(255),
    item_name_at_order  VARCHAR(255) NOT NULL,
    quantity            INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_at_order REAL NOT NULL CHECK (unit_price_at_order >= 0),
    allocated_discount  REAL NOT NULL DEFAULT 0 CHECK (allocated_discount >= 0),
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
    FOREIGN KEY (menu_item_id) REFERENCES menu_items(menu_item_id) ON DELETE RESTRICT,
    FOREIGN KEY (hub_menu_item_id) REFERENCES hub_menu_items(hub_menu_item_id) ON DELETE SET NULL
);

-- ---------------------------------------------------------------------------
-- 6. Payment, Delivery, Kitchen StockIssue & ItemRefund
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS payments (
    payment_id              VARCHAR(255) PRIMARY KEY,
    order_id                VARCHAR(255) NOT NULL UNIQUE,
    collected_by_shipper_id VARCHAR(255),
    method                  VARCHAR(255) NOT NULL CHECK (method IN ('COD', 'Online')),
    status                  VARCHAR(255) NOT NULL CHECK (status IN ('Unpaid', 'Paid', 'Discrepancy', 'Refunded')),
    amount_due              REAL NOT NULL CHECK (amount_due >= 0),
    amount_collected        REAL CHECK (amount_collected >= 0),
    transaction_ref         VARCHAR(255),
    paid_at                 VARCHAR(255),
    collected_at            VARCHAR(255),
    discrepancy_reason      VARCHAR(1000),
    office_review_required  INTEGER NOT NULL DEFAULT 0 CHECK (office_review_required IN (0, 1)),
    refunded_amount         REAL NOT NULL DEFAULT 0 CHECK (refunded_amount >= 0),
    refunded_at             VARCHAR(255),
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
    FOREIGN KEY (collected_by_shipper_id) REFERENCES shippers(shipper_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS deliveries (
    delivery_id             VARCHAR(255) PRIMARY KEY,
    order_id                VARCHAR(255) NOT NULL UNIQUE,
    shipper_id              VARCHAR(255) NOT NULL,
    status                  VARCHAR(255) NOT NULL CHECK (status IN ('Assigned', 'InDelivery', 'Delivered', 'Failed')),
    picked_up_at            VARCHAR(255),
    delivered_at            VARCHAR(255),
    failed_at               VARCHAR(255),
    failure_reason          VARCHAR(1000),
    contact_attempts        INTEGER NOT NULL DEFAULT 0 CHECK (contact_attempts >= 0),
    office_review_required  INTEGER NOT NULL DEFAULT 0 CHECK (office_review_required IN (0, 1)),
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
    FOREIGN KEY (shipper_id) REFERENCES shippers(shipper_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS stock_issues (
    issue_id                VARCHAR(255) PRIMARY KEY,
    order_item_id           VARCHAR(255) NOT NULL,
    reported_by_staff_id    VARCHAR(255) NOT NULL,
    reason                  VARCHAR(1000) NOT NULL,
    reported_at             VARCHAR(255) NOT NULL,
    review_status           VARCHAR(255) NOT NULL DEFAULT 'Open' CHECK (review_status IN ('Open', 'Resolved')),
    FOREIGN KEY (order_item_id) REFERENCES order_items(order_item_id) ON DELETE CASCADE,
    FOREIGN KEY (reported_by_staff_id) REFERENCES kitchen_staff(staff_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS item_refunds (
    refund_id           VARCHAR(255) PRIMARY KEY,
    order_item_id       VARCHAR(255) NOT NULL,
    amount              REAL NOT NULL CHECK (amount > 0),
    recorded_at         VARCHAR(255) NOT NULL,
    reason              VARCHAR(1000) NOT NULL,
    FOREIGN KEY (order_item_id) REFERENCES order_items(order_item_id) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------------
-- 7. Indexes for common UC queries
-- ---------------------------------------------------------------------------
CREATE INDEX idx_orders_hub_status ON orders(hub_id, status);
CREATE INDEX idx_orders_placed_at ON orders(placed_at);
CREATE INDEX idx_orders_delivered_at ON orders(delivered_at);
CREATE INDEX idx_order_items_order ON order_items(order_id);
CREATE INDEX idx_hub_menu_items_hub ON hub_menu_items(hub_id, availability);
CREATE INDEX idx_deliveries_shipper_status ON deliveries(shipper_id, status);
CREATE INDEX idx_stock_issues_item_status ON stock_issues(order_item_id, review_status);
CREATE INDEX idx_item_refunds_order_item ON item_refunds(order_item_id);
