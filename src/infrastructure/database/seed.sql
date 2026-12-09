-- SaigonBite Food Delivery Hub System - Seed Data
-- Author: Dinh Ngoc Hoa (524K0031) & Team
-- Demo dataset covering UC1 - UC6 (>= 2 hubs, >= 3 brands, all Order states, refunds)

-- ---------------------------------------------------------------------------
-- 1. Customers (Generalization: LocalCustomer & ForeignTourist)
-- ---------------------------------------------------------------------------
INSERT INTO customers (customer_id, full_name, preferred_language, customer_type, created_at) VALUES
('cust-local-01', 'Nguyen Minh Anh', 'vi', 'LOCAL', '2026-10-01 08:00:00'),
('cust-local-02', 'Tran Quoc Bao', 'vi', 'LOCAL', '2026-10-02 09:15:00'),
('cust-tour-01',  'Emily Carter', 'en', 'FOREIGN_TOURIST', '2026-10-10 10:30:00'),
('cust-tour-02',  'Kenji Takahashi', 'en', 'FOREIGN_TOURIST', '2026-10-15 11:00:00');

INSERT INTO local_customers (customer_id, phone_number, district, loyalty_points) VALUES
('cust-local-01', '0901234567', 'District 1', 240),
('cust-local-02', '0909876543', 'District 3', 120);

INSERT INTO foreign_tourists (customer_id, nationality, passport_number, email, hotel_name, preferred_currency) VALUES
('cust-tour-01', 'United States', 'US88421901', 'emily.carter@example.com', 'Rex Hotel Saigon', 'VND'),
('cust-tour-02', 'Japan', 'JP55102934', 'kenji.takahashi@example.com', 'Hotel Nikko Saigon', 'VND');

INSERT INTO delivery_addresses (address_id, customer_id, full_address, latitude, longitude, is_default) VALUES
('addr-01', 'cust-local-01', '68 Nguyen Hue, Ben Nghe Ward, District 1, HCMC', 10.7743, 106.7035, 1),
('addr-02', 'cust-local-02', '210 Vo Van Tan, Ward 5, District 3, HCMC', 10.7728, 106.6879, 1),
('addr-03', 'cust-tour-01',  '141 Nguyen Hue, District 1, HCMC (Rex Hotel)', 10.7756, 106.7019, 1),
('addr-04', 'cust-tour-02',  '235 Nguyen Van Cu, District 1, HCMC (Hotel Nikko)', 10.7647, 106.6826, 1);

-- ---------------------------------------------------------------------------
-- 2. Admins, Hubs, KitchenStaff, Shippers
-- ---------------------------------------------------------------------------
INSERT INTO admins (admin_id, full_name, email) VALUES
('admin-01', 'Tran Hoang Khai', 'khai.tran@saigonbite.vn'),
('admin-02', 'Dinh Ngoc Hoa', 'hoa.dinh@saigonbite.vn');

INSERT INTO hubs (hub_id, name, address, latitude, longitude, capacity_limit, max_delivery_distance_km, is_quiet_hub) VALUES
('hub-q1', 'SaigonBite District 1 Central Hub', '45 Le Loi, District 1, HCMC', 10.7731, 106.7009, 10, 6.0, 0),
('hub-q3', 'SaigonBite District 3 Hub', '180 Cach Mang Thang 8, District 3, HCMC', 10.7785, 106.6852, 8, 5.5, 0),
('hub-bt', 'SaigonBite Binh Thanh Quiet Hub', '92 Dien Bien Phu, Binh Thanh, HCMC', 10.7995, 106.7112, 6, 5.0, 1);

INSERT INTO kitchen_staff (staff_id, hub_id, full_name) VALUES
('staff-q1-01', 'hub-q1', 'Le Van Hung'),
('staff-q3-01', 'hub-q3', 'Pham Thi Mai'),
('staff-bt-01', 'hub-bt', 'Vo Thanh Tung');

INSERT INTO shippers (shipper_id, full_name, phone_number) VALUES
('shipper-01', 'Nguyen Huu Phuoc', '0912345001'),
('shipper-02', 'Dang Hoang Nam', '0912345002'),
('shipper-03', 'Bui Van Khoa', '0912345003');

INSERT INTO managers (manager_id, full_name) VALUES
('manager-01', 'Hoang Gia Linh');

INSERT INTO office_staff (office_staff_id, full_name) VALUES
('office-01', 'Ngo Thanh Truc');

-- Sign-in accounts, one per person above. Demo password for every account: SaigonBite@2026
INSERT INTO user_accounts (username, password_hash, role, person_id, is_active) VALUES
('anh.nguyen', 'pbkdf2_sha256$200000$382b5acaa24651f26db9becabd7d69cf$62e228c65b873775a61c85d8bc148be592d726d2feb7634d94667366392f609f', 'customer', 'cust-local-01', 1),
('bao.tran', 'pbkdf2_sha256$200000$ebac90f2d9fa42a322a2bb74d5eeaf47$b9ad3957ebc4f1530aee6f40f85a024b0efa8b27b4594e2e9ae1976743768238', 'customer', 'cust-local-02', 1),
('emily.carter', 'pbkdf2_sha256$200000$7395063ea439a0475053c4e583a9f083$9db258594edc656012896b976eddb025d8ac22ae664facb889a27c60aa56cd5e', 'customer', 'cust-tour-01', 1),
('kenji.takahashi', 'pbkdf2_sha256$200000$82ee83c6e4f5874fee2f1889cc45a05c$22eb8cd46032335069b8356f85e0815cf2c0222967b8a1e423ac8b01b6876c24', 'customer', 'cust-tour-02', 1),
('hung.le', 'pbkdf2_sha256$200000$281c6aabbb345b7b737992593701a471$6e06c636365b2f35ff800201f3a5c436d71d881562924c2330c39f8c4fe9fd8c', 'kitchen_staff', 'staff-q1-01', 1),
('mai.pham', 'pbkdf2_sha256$200000$a93f8ba48ea4dcacb15b69d320fdf7ab$071082ad4ef4a1e87f70a2fe243248706e9c6d5ae586e1e8a975d3a111a5c2cf', 'kitchen_staff', 'staff-q3-01', 1),
('tung.vo', 'pbkdf2_sha256$200000$bbb1bc11210c6178093b5d17d8d8c3cd$25db0392ee801c9f4679b86dc2be3cbdf8830bcbaca0cde98bc5a1854ee6fbaf', 'kitchen_staff', 'staff-bt-01', 1),
('phuoc.nguyen', 'pbkdf2_sha256$200000$f944052d6966000ccfc55939ab25f1f1$13c44b164b37a49afb5eab2b59dca6b622828cb93fdd76d29f19fa8123c07c9f', 'shipper', 'shipper-01', 1),
('nam.dang', 'pbkdf2_sha256$200000$4309fcd8b814b2db63df177770c36044$117b34b4dbd2db6430c72d651be568d912044bb622ce012ad4d03b57fc26a765', 'shipper', 'shipper-02', 1),
('khoa.bui', 'pbkdf2_sha256$200000$8ba7ea4d27e2ae49c191ce9951ccdcd4$5c6ae2ae65c6873dcd0f83bcdceeb0873c7fe0c0a7c40b5ef6418a970dda62eb', 'shipper', 'shipper-03', 1),
('khai.tran', 'pbkdf2_sha256$200000$a3e6cff04aee8c7695e50c0c2b10a3a9$4c18d86adca5caecc8f798117441e0c4792811501a4952e00521fa415be5542c', 'admin', 'admin-01', 1),
('hoa.dinh', 'pbkdf2_sha256$200000$4f5dd659bb69ca3ea444e624555241ff$d1efff3d46357af7c3d3e449270033e03f2a067dc6747e7afbb068c1170f7bdb', 'admin', 'admin-02', 1),
('linh.hoang', 'pbkdf2_sha256$200000$b78bab01ffa74700f25a613ecdd2169a$a367cc696a1cc7390133d12f3a16d29c1fcc8ef983a28376ec96b2bdaa49411f', 'manager', 'manager-01', 1),
('truc.ngo', 'pbkdf2_sha256$200000$b9c3e2447f11fc11fc7ce6bea4242ad8$a455efd3481eebdf3f8558c11bae7920c024d4c1255b24587a891c27b9c1570c', 'office_staff', 'office-01', 1);

-- ---------------------------------------------------------------------------
-- 3. Brands, MenuItems & Association Class HubMenuItem
-- ---------------------------------------------------------------------------
INSERT INTO brands (brand_id, name, is_archived, managed_by_admin_id) VALUES
('brand-pho',     'Pho Thin 13 Lo Duc', 0, 'admin-01'),
('brand-comtam',  'Com Tam Ba Ghien', 0, 'admin-01'),
('brand-bunbo',   'Bun Bo Hue Co Ba', 0, 'admin-01'),
('brand-banhmi',  'Banh Mi Huynh Hoa', 0, 'admin-02'),
('brand-legacy',  'Che Co 3 (Archived Brand)', 1, 'admin-01');

INSERT INTO menu_items (menu_item_id, brand_id, name, description, base_price, is_archived, managed_by_admin_id) VALUES
('item-pho-bo',     'brand-pho',    'Pho Tai Lan Dac Biet', 'Stir-fried rare beef pho with rich bone broth', 85000, 0, 'admin-01'),
('item-pho-ga',     'brand-pho',    'Pho Ga Ta', 'Free-range shredded chicken pho', 75000, 0, 'admin-01'),
('item-com-suon',   'brand-comtam', 'Com Tam Suon Bi Cha', 'Broken rice with grilled pork chop, skin and egg meatloaf', 79000, 0, 'admin-01'),
('item-com-ga',     'brand-comtam', 'Com Tam Ga Nuong', 'Broken rice with lemongrass grilled chicken', 69000, 0, 'admin-01'),
('item-bun-bo',     'brand-bunbo',  'Bun Bo Hue Gio Heo', 'Spicy Hue beef noodle soup with pork knuckle', 82000, 0, 'admin-01'),
('item-bun-cha',    'brand-bunbo',  'Nem Lui Hue (4 pcs)', 'Grilled lemongrass pork skewers with rice paper', 55000, 0, 'admin-01'),
('item-banh-mi',    'brand-banhmi', 'Banh Mi Thap Cam', 'Signature Saigon baguette with cold cuts and pate', 65000, 0, 'admin-02'),
('item-tra-da',     'brand-banhmi', 'Tra Tac Mat Ong', 'Iced kumquat honey tea', 25000, 0, 'admin-02'),
('item-che-archived','brand-legacy','Che Thai Sau Rieng', 'Archived seasonal dessert item', 45000, 1, 'admin-01');

INSERT INTO hub_menu_items (hub_menu_item_id, hub_id, menu_item_id, availability, updated_at) VALUES
-- District 1 Hub offerings
('hmi-q1-01', 'hub-q1', 'item-pho-bo',    'Available',   '2026-11-01 07:00:00'),
('hmi-q1-02', 'hub-q1', 'item-pho-ga',    'Available',   '2026-11-01 07:00:00'),
('hmi-q1-03', 'hub-q1', 'item-com-suon',  'Available',   '2026-11-01 07:00:00'),
('hmi-q1-04', 'hub-q1', 'item-bun-bo',    'Available',   '2026-11-01 07:00:00'),
('hmi-q1-05', 'hub-q1', 'item-banh-mi',   'Available',   '2026-11-01 07:00:00'),
('hmi-q1-06', 'hub-q1', 'item-tra-da',    'Available',   '2026-11-01 07:00:00'),
('hmi-q1-07', 'hub-q1', 'item-bun-cha',   'Unavailable', '2026-11-02 10:15:00'),
-- District 3 Hub offerings
('hmi-q3-01', 'hub-q3', 'item-pho-bo',    'Available',   '2026-11-01 07:00:00'),
('hmi-q3-02', 'hub-q3', 'item-com-suon',  'Available',   '2026-11-01 07:00:00'),
('hmi-q3-03', 'hub-q3', 'item-com-ga',    'Available',   '2026-11-01 07:00:00'),
('hmi-q3-04', 'hub-q3', 'item-bun-bo',    'Available',   '2026-11-01 07:00:00'),
('hmi-q3-05', 'hub-q3', 'item-banh-mi',   'Available',   '2026-11-01 07:00:00'),
-- Binh Thanh Quiet Hub offerings
('hmi-bt-01', 'hub-bt', 'item-pho-ga',    'Available',   '2026-11-01 07:00:00'),
('hmi-bt-02', 'hub-bt', 'item-com-ga',    'Available',   '2026-11-01 07:00:00'),
('hmi-bt-03', 'hub-bt', 'item-tra-da',    'Available',   '2026-11-01 07:00:00');

-- ---------------------------------------------------------------------------
-- 4. Vouchers
-- ---------------------------------------------------------------------------
INSERT INTO vouchers (voucher_id, code, discount_type, discount_value, valid_from, valid_until, min_item_subtotal, total_usage_limit, per_customer_limit, is_active) VALUES
('vouch-01', 'SAIGON10', 'Percentage',  10.0,    '2026-10-01 00:00:00', '2026-12-31 23:59:59', 100000, 500, 3, 1),
('vouch-02', 'WELCOME20K', 'FixedAmount', 20000.0, '2026-10-01 00:00:00', '2026-12-31 23:59:59', 120000, 200, 1, 1),
('vouch-03', 'EXPIRED50', 'FixedAmount', 50000.0, '2026-01-01 00:00:00', '2026-06-30 23:59:59', 150000, 100, 1, 0);

-- Scoped vouchers (A-01): one brand-only, one hub-only
INSERT INTO vouchers (voucher_id, code, discount_type, discount_value, valid_from, valid_until, min_item_subtotal, total_usage_limit, per_customer_limit, is_active, hub_id, brand_id) VALUES
('vouch-04', 'PHO15', 'Percentage', 15.0, '2026-10-01 00:00:00', '2027-03-31 23:59:59', 80000, 300, 2, 1, NULL, 'brand-pho'),
('vouch-05', 'QUIETBT', 'FixedAmount', 15000.0, '2026-10-01 00:00:00', '2027-03-31 23:59:59', 60000, 300, 5, 1, 'hub-bt', NULL);

-- ---------------------------------------------------------------------------
-- 5. Orders across EVERY state in the State Machine:
--    Pending, Accepted, Preparing (normal + paused w/ StockIssue), Ready,
--    InDelivery, Delivered (with ItemRefund + COD discrepancy), Rejected,
--    Failed, Cancelled
-- ---------------------------------------------------------------------------
INSERT INTO orders (
    order_id, customer_id, hub_id, voucher_id, delivery_address_id,
    status, placed_at, delivery_address, delivery_contact, distance_km,
    item_subtotal, delivery_fee, surcharge, voucher_discount, total_amount,
    accepted_at, preparation_started_at, ready_at, delivered_at, rejection_reason
) VALUES
-- 1) Pending (COD, LocalCustomer) -> demo UC2 Accept/Reject
('ord-001', 'cust-local-01', 'hub-q1', 'vouch-01', 'addr-01',
 'Pending', '2026-12-05 11:20:00', '68 Nguyen Hue, Ben Nghe Ward, District 1, HCMC', '0901234567', 1.4,
 150000, 15000, 0, 15000, 150000,
 NULL, NULL, NULL, NULL, NULL),

-- 2) Pending (Online Paid, ForeignTourist) -> demo UC2 Reject + Online Refund
('ord-002', 'cust-tour-01', 'hub-q1', NULL, 'addr-03',
 'Pending', '2026-12-05 11:25:00', '141 Nguyen Hue, District 1, HCMC (Rex Hotel)', '+1-415-555-0192', 0.9,
 167000, 12000, 0, 0, 179000,
 NULL, NULL, NULL, NULL, NULL),

-- 3) Accepted -> demo UC3 Start Preparation
('ord-003', 'cust-local-02', 'hub-q3', NULL, 'addr-02',
 'Accepted', '2026-12-05 11:05:00', '210 Vo Van Tan, Ward 5, District 3, HCMC', '0909876543', 1.8,
 144000, 15000, 0, 0, 159000,
 '2026-12-05 11:07:00', NULL, NULL, NULL, NULL),

-- 4) Preparing (Normal) -> demo UC3 Mark Ready
('ord-004', 'cust-local-01', 'hub-q1', NULL, 'addr-01',
 'Preparing', '2026-12-05 10:50:00', '68 Nguyen Hue, Ben Nghe Ward, District 1, HCMC', '0901234567', 1.4,
 164000, 15000, 0, 0, 179000,
 '2026-12-05 10:52:00', '2026-12-05 10:55:00', NULL, NULL, NULL),

-- 5) Preparing (Paused due to open StockIssue) -> demo UC3 Pause / Flagged Rule & UC6 Workload Exclusion
('ord-005', 'cust-tour-02', 'hub-q1', NULL, 'addr-04',
 'Preparing', '2026-12-05 10:40:00', '235 Nguyen Van Cu, District 1, HCMC (Hotel Nikko)', '+81-90-1122-3344', 2.6,
 147000, 18000, 0, 0, 165000,
 '2026-12-05 10:42:00', '2026-12-05 10:45:00', NULL, NULL, NULL),

-- 6) Ready (Assigned to Shipper, COD) -> demo UC4 Confirm Pickup
('ord-006', 'cust-local-02', 'hub-q3', NULL, 'addr-02',
 'Ready', '2026-12-05 10:15:00', '210 Vo Van Tan, Ward 5, District 3, HCMC', '0909876543', 1.8,
 147000, 15000, 0, 0, 162000,
 '2026-12-05 10:17:00', '2026-12-05 10:20:00', '2026-12-05 10:35:00', NULL, NULL),

-- 7) InDelivery (Online Paid) -> demo UC4 Confirm Delivery / Report Failed
('ord-007', 'cust-tour-01', 'hub-q1', 'vouch-02', 'addr-03',
 'InDelivery', '2026-12-05 10:00:00', '141 Nguyen Hue, District 1, HCMC (Rex Hotel)', '+1-415-555-0192', 0.9,
 150000, 12000, 0, 20000, 142000,
 '2026-12-05 10:02:00', '2026-12-05 10:05:00', '2026-12-05 10:18:00', NULL, NULL),

-- 8) Delivered (Online Paid + has ItemRefund) -> demo UC6 Sales Report (net of discount & refund)
('ord-008', 'cust-local-01', 'hub-q1', 'vouch-01', 'addr-01',
 'Delivered', '2026-12-01 12:00:00', '68 Nguyen Hue, Ben Nghe Ward, District 1, HCMC', '0901234567', 1.4,
 232000, 15000, 0, 23200, 223800,
 '2026-12-01 12:02:00', '2026-12-01 12:05:00', '2026-12-01 12:20:00', '2026-12-01 12:38:00', NULL),

-- 9) Delivered (COD Paid with minor discrepancy flagged for office review) -> demo UC4 & UC6
('ord-009', 'cust-local-02', 'hub-q3', NULL, 'addr-02',
 'Delivered', '2026-12-02 18:10:00', '210 Vo Van Tan, Ward 5, District 3, HCMC', '0909876543', 1.8,
 144000, 15000, 5000, 0, 164000,
 '2026-12-02 18:12:00', '2026-12-02 18:15:00', '2026-12-02 18:30:00', '2026-12-02 18:52:00', NULL),

-- 10) Delivered (Online Paid, clean delivery) -> demo UC6 Delivery Performance & Sales
('ord-010', 'cust-tour-02', 'hub-q1', NULL, 'addr-04',
 'Delivered', '2026-12-03 19:00:00', '235 Nguyen Van Cu, District 1, HCMC (Hotel Nikko)', '+81-90-1122-3344', 2.6,
 167000, 18000, 0, 0, 185000,
 '2026-12-03 19:02:00', '2026-12-03 19:05:00', '2026-12-03 19:22:00', '2026-12-03 19:45:00', NULL),

-- 11) Rejected (Online Refunded) -> demo Rejected state
('ord-011', 'cust-tour-01', 'hub-q1', NULL, 'addr-03',
 'Rejected', '2026-12-02 13:10:00', '141 Nguyen Hue, District 1, HCMC (Rex Hotel)', '+1-415-555-0192', 0.9,
 110000, 12000, 0, 0, 122000,
 NULL, NULL, NULL, NULL, 'Nem Lui Hue temporarily out of stock at District 1 Hub'),

-- 12) Failed (COD Unpaid, failed delivery) -> demo UC6 Delivery Performance Failed Count
('ord-012', 'cust-local-02', 'hub-q3', NULL, 'addr-02',
 'Failed', '2026-12-03 14:00:00', '210 Vo Van Tan, Ward 5, District 3, HCMC', '0909876543', 1.8,
 79000, 15000, 0, 0, 94000,
 '2026-12-03 14:02:00', '2026-12-03 14:05:00', '2026-12-03 14:18:00', NULL, NULL),

-- 13) Cancelled (Quiet Hub, Online Refunded) -> demo Cancelled state
('ord-013', 'cust-local-01', 'hub-bt', NULL, 'addr-01',
 'Cancelled', '2026-12-04 09:30:00', '68 Nguyen Hue, Ben Nghe Ward, District 1, HCMC', '0901234567', 3.8,
 100000, 20000, 0, 0, 120000,
 NULL, NULL, NULL, NULL, 'Customer cancelled before kitchen confirmation');

-- ---------------------------------------------------------------------------
-- 6. Voucher Usages
-- ---------------------------------------------------------------------------
INSERT INTO voucher_usages (usage_id, voucher_id, customer_id, order_id, used_at) VALUES
('vuse-01', 'vouch-01', 'cust-local-01', 'ord-001', '2026-12-05 11:20:00'),
('vuse-02', 'vouch-02', 'cust-tour-01',  'ord-007', '2026-12-05 10:00:00'),
('vuse-03', 'vouch-01', 'cust-local-01', 'ord-008', '2026-12-01 12:00:00');

-- ---------------------------------------------------------------------------
-- 7. Order Items (matching item_subtotal & allocated_discount on each Order)
-- ---------------------------------------------------------------------------
INSERT INTO order_items (order_item_id, order_id, menu_item_id, hub_menu_item_id, item_name_at_order, quantity, unit_price_at_order, allocated_discount) VALUES
-- ord-001: 85k + 65k = 150k, voucher 10% = 15k
('oi-001a', 'ord-001', 'item-pho-bo',   'hmi-q1-01', 'Pho Tai Lan Dac Biet', 1, 85000, 8500),
('oi-001b', 'ord-001', 'item-banh-mi',  'hmi-q1-05', 'Banh Mi Thap Cam',     1, 65000, 6500),
-- ord-002: 85k + 82k = 167k
('oi-002a', 'ord-002', 'item-pho-bo',   'hmi-q1-01', 'Pho Tai Lan Dac Biet', 1, 85000, 0),
('oi-002b', 'ord-002', 'item-bun-bo',   'hmi-q1-04', 'Bun Bo Hue Gio Heo',   1, 82000, 0),
-- ord-003: 79k + 65k = 144k
('oi-003a', 'ord-003', 'item-com-suon', 'hmi-q3-02', 'Com Tam Suon Bi Cha',  1, 79000, 0),
('oi-003b', 'ord-003', 'item-banh-mi',  'hmi-q3-05', 'Banh Mi Thap Cam',     1, 65000, 0),
-- ord-004: 85k + 79k = 164k
('oi-004a', 'ord-004', 'item-pho-bo',   'hmi-q1-01', 'Pho Tai Lan Dac Biet', 1, 85000, 0),
('oi-004b', 'ord-004', 'item-com-suon', 'hmi-q1-03', 'Com Tam Suon Bi Cha',  1, 79000, 0),
-- ord-005: 82k + 65k = 147k (item-bun-bo has open StockIssue)
('oi-005a', 'ord-005', 'item-bun-bo',   'hmi-q1-04', 'Bun Bo Hue Gio Heo',   1, 82000, 0),
('oi-005b', 'ord-005', 'item-banh-mi',  'hmi-q1-05', 'Banh Mi Thap Cam',     1, 65000, 0),
-- ord-006: 82k + 65k = 147k
('oi-006a', 'ord-006', 'item-bun-bo',   'hmi-q3-04', 'Bun Bo Hue Gio Heo',   1, 82000, 0),
('oi-006b', 'ord-006', 'item-banh-mi',  'hmi-q3-05', 'Banh Mi Thap Cam',     1, 65000, 0),
-- ord-007: 2 * 75k = 150k, voucher 20k
('oi-007a', 'ord-007', 'item-pho-ga',   'hmi-q1-02', 'Pho Ga Ta',            2, 75000, 20000),
-- ord-008: 85k + 82k + 65k = 232k, voucher 10% = 23.2k
('oi-008a', 'ord-008', 'item-pho-bo',   'hmi-q1-01', 'Pho Tai Lan Dac Biet', 1, 85000, 8500),
('oi-008b', 'ord-008', 'item-bun-bo',   'hmi-q1-04', 'Bun Bo Hue Gio Heo',   1, 82000, 8200),
('oi-008c', 'ord-008', 'item-banh-mi',  'hmi-q1-05', 'Banh Mi Thap Cam',     1, 65000, 6500),
-- ord-009: 79k + 65k = 144k
('oi-009a', 'ord-009', 'item-com-suon', 'hmi-q3-02', 'Com Tam Suon Bi Cha',  1, 79000, 0),
('oi-009b', 'ord-009', 'item-banh-mi',  'hmi-q3-05', 'Banh Mi Thap Cam',     1, 65000, 0),
-- ord-010: 85k + 82k = 167k
('oi-010a', 'ord-010', 'item-pho-bo',   'hmi-q1-01', 'Pho Tai Lan Dac Biet', 1, 85000, 0),
('oi-010b', 'ord-010', 'item-bun-bo',   'hmi-q1-04', 'Bun Bo Hue Gio Heo',   1, 82000, 0),
-- ord-011: 2 * 55k = 110k
('oi-011a', 'ord-011', 'item-bun-cha',  'hmi-q1-07', 'Nem Lui Hue (4 pcs)',  2, 55000, 0),
-- ord-012: 79k
('oi-012a', 'ord-012', 'item-com-suon', 'hmi-q3-02', 'Com Tam Suon Bi Cha',  1, 79000, 0),
-- ord-013: 75k + 25k = 100k
('oi-013a', 'ord-013', 'item-pho-ga',   'hmi-bt-01', 'Pho Ga Ta',            1, 75000, 0),
('oi-013b', 'ord-013', 'item-tra-da',   'hmi-bt-03', 'Tra Tac Mat Ong',      1, 25000, 0);

-- ---------------------------------------------------------------------------
-- 8. Payments
-- ---------------------------------------------------------------------------
INSERT INTO payments (
    payment_id, order_id, collected_by_shipper_id, method, status,
    amount_due, amount_collected, transaction_ref, paid_at, collected_at,
    discrepancy_reason, office_review_required, refunded_amount, refunded_at
) VALUES
('pay-001', 'ord-001', NULL,         'COD',    'Unpaid',   150000, NULL,   NULL,          NULL,                  NULL,                  NULL, 0, 0, NULL),
('pay-002', 'ord-002', NULL,         'Online', 'Paid',     179000, 179000, 'VNPAY-90002', '2026-12-05 11:25:05', NULL,                  NULL, 0, 0, NULL),
('pay-003', 'ord-003', NULL,         'Online', 'Paid',     159000, 159000, 'VNPAY-90003', '2026-12-05 11:05:04', NULL,                  NULL, 0, 0, NULL),
('pay-004', 'ord-004', NULL,         'Online', 'Paid',     179000, 179000, 'MOMO-90004',  '2026-12-05 10:50:03', NULL,                  NULL, 0, 0, NULL),
('pay-005', 'ord-005', NULL,         'COD',    'Unpaid',   165000, NULL,   NULL,          NULL,                  NULL,                  NULL, 0, 0, NULL),
('pay-006', 'ord-006', NULL,         'COD',    'Unpaid',   162000, NULL,   NULL,          NULL,                  NULL,                  NULL, 0, 0, NULL),
('pay-007', 'ord-007', NULL,         'Online', 'Paid',     142000, 142000, 'CARD-90007',  '2026-12-05 10:00:05', NULL,                  NULL, 0, 0, NULL),
('pay-008', 'ord-008', NULL,         'Online', 'Paid',     223800, 223800, 'MOMO-90008',  '2026-12-01 12:00:04', NULL,                  NULL, 0, 58500, '2026-12-01 14:15:00'),
('pay-009', 'ord-009', 'shipper-02', 'COD',    'Paid',     164000, 160000, NULL,          '2026-12-02 18:52:00', '2026-12-02 18:52:00', 'Customer short 4,000 VND cash change', 1, 0, NULL),
('pay-010', 'ord-010', NULL,         'Online', 'Paid',     185000, 185000, 'CARD-90010',  '2026-12-03 19:00:05', NULL,                  NULL, 0, 0, NULL),
('pay-011', 'ord-011', NULL,         'Online', 'Refunded', 122000, 122000, 'CARD-90011',  '2026-12-02 13:10:05', NULL,                  NULL, 0, 122000, '2026-12-02 13:15:00'),
('pay-012', 'ord-012', NULL,         'COD',    'Unpaid',    94000, NULL,   NULL,          NULL,                  NULL,                  NULL, 0, 0, NULL),
('pay-013', 'ord-013', NULL,         'Online', 'Refunded', 120000, 120000, 'VNPAY-90013', '2026-12-04 09:30:05', NULL,                  NULL, 0, 120000, '2026-12-04 09:35:00');

-- ---------------------------------------------------------------------------
-- 9. Deliveries (for Ready, InDelivery, Delivered, Failed orders)
-- ---------------------------------------------------------------------------
INSERT INTO deliveries (
    delivery_id, order_id, shipper_id, status,
    picked_up_at, delivered_at, failed_at, failure_reason,
    contact_attempts, office_review_required
) VALUES
('del-006', 'ord-006', 'shipper-02', 'Assigned',   NULL,                  NULL,                  NULL,                  NULL, 0, 0),
('del-007', 'ord-007', 'shipper-01', 'InDelivery', '2026-12-05 10:22:00', NULL,                  NULL,                  NULL, 0, 0),
('del-008', 'ord-008', 'shipper-01', 'Delivered',  '2026-12-01 12:22:00', '2026-12-01 12:38:00', NULL,                  NULL, 1, 0),
('del-009', 'ord-009', 'shipper-02', 'Delivered',  '2026-12-02 18:32:00', '2026-12-02 18:52:00', NULL,                  NULL, 1, 1),
('del-010', 'ord-010', 'shipper-03', 'Delivered',  '2026-12-03 19:24:00', '2026-12-03 19:45:00', NULL,                  NULL, 1, 0),
('del-012', 'ord-012', 'shipper-02', 'Failed',     '2026-12-03 14:20:00', NULL,                  '2026-12-03 14:55:00', 'Customer unreachable after 3 calls', 3, 1);

-- ---------------------------------------------------------------------------
-- 10. Stock Issues (UC3 - open StockIssue pausing ord-005)
-- ---------------------------------------------------------------------------
INSERT INTO stock_issues (issue_id, order_item_id, reported_by_staff_id, reason, reported_at, review_status) VALUES
('iss-001', 'oi-005a', 'staff-q1-01', 'Fresh beef shank batch depleted during lunch rush', '2026-12-05 10:48:00', 'Open'),
('iss-002', 'oi-004b', 'staff-q1-01', 'Waiting 5 mins for grilled pork batch - resolved', '2026-12-05 10:56:00', 'Resolved');

-- ---------------------------------------------------------------------------
-- 11. Item Refunds (UC6 - refunded delivered items on ord-008)
-- ---------------------------------------------------------------------------
INSERT INTO item_refunds (refund_id, order_item_id, amount, recorded_at, reason) VALUES
('ref-001', 'oi-008c', 58500, '2026-12-01 14:15:00', 'Banh Mi delivered crushed; partial order-item refund issued');
