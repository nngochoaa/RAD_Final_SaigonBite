# 4.2 Persistent Class-to-Table Mapping & Order State Machine

- **Issue:** `#2 [DB] Map persistent class sang bảng, viết schema.sql + seed.sql`
- **Author:** Đinh Ngọc Hoa (`524K0031`)
- **Database Engine:** SQLite 3 (`src/infrastructure/database/schema.sql`, `seed.sql`)

---

## 1. Bảng Mapping Persistent Class → Relational Table

| # | Persistent Domain Class | Table Name | Primary Key | Foreign Keys & References | Mapping Notes |
|---|---|---|---|---|---|
| 1 | `Customer` *(abstract)* | `customers` | `customer_id` | — | Supertype table trong chiến lược **Class Table Inheritance**; chứa `customer_type` (`LOCAL` / `FOREIGN_TOURIST`) |
| 2 | `LocalCustomer` | `local_customers` | `customer_id` | `customer_id → customers(customer_id)` | Subtype 1:1 với `customers` (`ON DELETE CASCADE`); thuộc tính riêng: `phone_number`, `district`, `loyalty_points` |
| 3 | `ForeignTourist` | `foreign_tourists` | `customer_id` | `customer_id → customers(customer_id)` | Subtype 1:1 với `customers` (`ON DELETE CASCADE`); thuộc tính riêng: `nationality`, `passport_number`, `email` (UNIQUE, dùng để đăng nhập), `hotel_name`, `preferred_currency` |
| 4 | `DeliveryAddress` | `delivery_addresses` | `address_id` | `customer_id → customers(customer_id)` | Lưu các địa chỉ giao hàng đã lưu của khách hàng (UC1) |
| 5 | `Admin` | `admins` | `admin_id` | — | Tác nhân quản trị catalogue (UC5) |
| 6 | `Hub` | `hubs` | `hub_id` | — | Bếp trung tâm / điểm điều phối; `activeWorkload` và `acceptingOrders` là thuộc tính suy diễn (derived) không lưu cứng |
| 7 | `KitchenStaff` | `kitchen_staff` | `staff_id` | `hub_id → hubs(hub_id)` | Nhân viên bếp được phân công cố định vào một `Hub` (UC2, UC3) |
| 8 | `Shipper` | `shippers` | `shipper_id` | — | Tài xế giao hàng và thu COD (UC4) |
| 9 | `Brand` | `brands` | `brand_id` | `managed_by_admin_id → admins(admin_id)` | Thương hiệu ẩm thực; hỗ trợ soft-archive qua `is_archived` (UC5) |
| 10 | `MenuItem` | `menu_items` | `menu_item_id` | `brand_id → brands(brand_id)`, `managed_by_admin_id → admins(admin_id)` | Món ăn chuẩn thuộc một `Brand`; `is_archived` dùng cho UC5 |
| 11 | `HubMenuItem` *(assoc. class)* | `hub_menu_items` | `hub_menu_item_id` | `hub_id → hubs(hub_id)`, `menu_item_id → menu_items(menu_item_id)` | Bảng liên kết giữa `Hub` và `MenuItem` với `UNIQUE(hub_id, menu_item_id)` và thuộc tính `availability`, `updated_at` |
| 12 | `Voucher` | `vouchers` | `voucher_id` | — | Mã khuyến mãi (`code` có ràng buộc `UNIQUE`, UC1) |
| 13 | `VoucherUsage` *(assoc. class)* | `voucher_usages` | `usage_id` | `voucher_id → vouchers(voucher_id)`, `customer_id → customers(customer_id)`, `order_id → orders(order_id)` | Lưu vết mỗi lần khách dùng voucher cho một đơn (`UNIQUE(order_id)`) để kiểm tra `total_usage_limit` và `per_customer_limit` (UC1) |
| 14 | `Order` | `orders` | `order_id` | `customer_id → customers`, `hub_id → hubs`, `voucher_id → vouchers`, `delivery_address_id → delivery_addresses` | Entity trung tâm; lưu snapshot địa chỉ giao, các thành phần giá, timestamps vòng đời, và `status` theo State Machine |
| 15 | `OrderItem` | `order_items` | `order_item_id` | `order_id → orders(order_id)`, `menu_item_id → menu_items(menu_item_id)`, `hub_menu_item_id → hub_menu_items(hub_menu_item_id)` | Composition `1..*` của `Order`; lưu snapshot tên món, đơn giá lúc đặt và `allocated_discount` |
| 16 | `Payment` | `payments` | `payment_id` | `order_id → orders(order_id)` *(UNIQUE)*, `collected_by_shipper_id → shippers(shipper_id)` | Quan hệ 1:1 với `Order`; theo dõi cả thanh toán Online, thu hộ COD, chênh lệch COD và hoàn tiền khi huỷ/từ chối |
| 17 | `Delivery` | `deliveries` | `delivery_id` | `order_id → orders(order_id)` *(UNIQUE)*, `shipper_id → shippers(shipper_id)` | Quan hệ `0..1` với `Order`; lưu thời điểm nhận đơn, giao thành công/thất bại, số lần liên hệ (UC4, UC6) |
| 18 | `StockIssue` | `stock_issues` | `issue_id` | `order_item_id → order_items(order_item_id)`, `reported_by_staff_id → kitchen_staff(staff_id)` | Sự cố thiếu nguyên liệu do `KitchenStaff` báo trên `OrderItem`; khi `review_status = 'Open'`, đơn bị tạm dừng chuẩn bị (UC3) |
| 19 | `ItemRefund` | `item_refunds` | `refund_id` | `order_item_id → order_items(order_item_id)` | Ghi nhận hoàn tiền từng món sau khi giao để tính doanh thu thuần (`netSalesRevenue`) trong UC6 |
| 20 | `Manager` | `managers` | `manager_id` | — | Tác nhân chỉ đọc báo cáo quản trị (UC6); tài khoản đăng nhập theo bảng quyền CRUD Check |
| 21 | `OfficeStaff` | `office_staff` | `office_staff_id` | — | Nhân viên văn phòng xử lý khiếu nại, hoàn tiền, lệch tiền COD (supporting UC); tài khoản đăng nhập theo CRUD Check |

> **Ghi chú về lớp không persistent (Transient / Boundary / Control / External Ports):**
> - Các lớp View (`PlaceOrderView`, `IncomingOrderView`, ...), Controller (`PlaceOrderController`, ...), DTO (`CartSummaryDTO`, `SalesReport`, ...), Repository / `UnitOfWork`, và External Service Ports (`OnlinePaymentGateway`, `DistanceCalculationGateway`, `OrderNotificationGateway`, ...) không map thành bảng DB.

---

## 2. Giải thích chi tiết các trường hợp map đặc biệt

### 2.1 Generalization: `Customer` → `LocalCustomer` / `ForeignTourist`
- **Phương pháp chọn:** **Class Table Inheritance (Table-per-Type / TPT)**.
- **Cấu trúc:**
  - Bảng cha `customers` lưu các thuộc tính chung (`customer_id`, `full_name`, `preferred_language`, `customer_type`).
  - Hai bảng con `local_customers` và `foreign_tourists` sử dụng chính `customer_id` làm **Primary Key đồng thời là Foreign Key** tham chiếu `customers(customer_id)` với `ON DELETE CASCADE`.
  - Cột `customer_type` (`CHECK (customer_type IN ('LOCAL', 'FOREIGN_TOURIST'))`) đóng vai trò discriminator để repository tái tạo đúng subclass trong domain (`LocalCustomer.getAllowedPaymentMethods()` vs `ForeignTourist.getAllowedPaymentMethods()`).
- **Lý do chọn:** Tránh nhiều cột `NULL` dư thừa như Single Table Inheritance, giữ đúng cấu trúc 3 lớp persistent như diagram thiết kế, và đảm bảo tính toàn vẹn khóa ngoại từ `orders` / `delivery_addresses` trỏ về `customers`.

### 2.2 Association Class: `HubMenuItem` (và `VoucherUsage`)
- **`HubMenuItem` (giữa `Hub` và `MenuItem`):**
  - Trong UML (UC2, UC3, UC5), `HubMenuItem` là association class gắn trên quan hệ nhiều-nhiều `Hub` ↔ `MenuItem` với thuộc tính riêng `availability` (`Available` | `Unavailable`) và `updated_at`.
  - Trong UC1, `HubMenuItem` còn được tham chiếu bằng khóa định danh `hubItemId`.
  - **Cách map:** Tạo bảng `hub_menu_items` với surrogate PK `hub_menu_item_id`, cặp FK `(hub_id, menu_item_id)` có ràng buộc **`UNIQUE(hub_id, menu_item_id)`** để bảo toàn ngữ nghĩa association class (mỗi cặp Hub–MenuItem chỉ có tối đa 1 dòng cấu hình trạng thái).
- **`VoucherUsage` (giữa `Voucher`, `Customer`, `Order`):**
  - Map thành bảng `voucher_usages` lưu lịch sử áp dụng mã giảm giá theo từng đơn hàng (`UNIQUE(order_id)`), phục vụ trực tiếp `countTotalUsage`, `countCustomerUsage`, và `recordUsage` của `VoucherRepository` trong UC1.

---

## 3. Đối chiếu Order State Machine (UC1 – UC6)

Trạng thái `orders.status` được ràng buộc bằng `CHECK` constraint khớp hoàn toàn với vòng đời đơn hàng trong các Design Class Diagrams (UC1–UC4, UC6):

```mermaid
stateDiagram-v2
    [*] --> Pending: Place Order (UC1)
    Pending --> Accepted: Kitchen accept() (UC2)
    Pending --> Rejected: Kitchen reject(reason) (UC2)
    Pending --> Cancelled: Customer/System cancel

    Accepted --> Preparing: Kitchen startPreparation() (UC3)
    Accepted --> Cancelled: Cancel before prep

    Preparing --> Ready: Kitchen markReady() [no open StockIssue] (UC3)
    Preparing --> Cancelled: Cancel on unresolved issue

    Ready --> InDelivery: Shipper recordPickup() (UC4)
    InDelivery --> Delivered: Shipper markDelivered() (UC4)
    InDelivery --> Failed: Shipper markFailed() (UC4)

    Delivered --> [*]
    Rejected --> [*]
    Failed --> [*]
    Cancelled --> [*]
```

| Trạng thái (`OrderStatus`) | Ý nghĩa & UC liên quan | Timestamp / Cột đi kèm | Seed Order mẫu |
|---|---|---|---|
| `Pending` | Đơn mới tạo, chờ bếp xác nhận (UC1, UC2) | `placed_at` | `ord-001` (COD), `ord-002` (Online) |
| `Accepted` | Bếp đã nhận đơn, chờ chế biến (UC2, UC3) | `accepted_at` | `ord-003` |
| `Preparing` | Bếp đang nấu; bị tạm dừng nếu có `StockIssue` trạng thái `Open` (UC3) | `preparation_started_at` | `ord-004` (bình thường), `ord-005` (tạm dừng do `iss-001`) |
| `Ready` | Món đã xong, chờ shipper lấy hàng (UC3, UC4) | `ready_at` | `ord-006` |
| `InDelivery` | Shipper đã nhận đơn và đang giao (UC4) | `deliveries.picked_up_at` | `ord-007` |
| `Delivered` | Giao thành công; dùng cho báo cáo UC6 | `delivered_at` | `ord-008` (có `ItemRefund`), `ord-009` (COD lệch tiền), `ord-010` |
| `Rejected` | Bếp từ chối kèm `rejection_reason`; hoàn tiền nếu Online (UC2) | `rejection_reason` | `ord-011` |
| `Failed` | Giao thất bại sau nhiều lần liên hệ (UC4, UC6) | `deliveries.failed_at` | `ord-012` |
| `Cancelled` | Đơn bị huỷ trước khi hoàn tất (UC6) | `rejection_reason` | `ord-013` |
