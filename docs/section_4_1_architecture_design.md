# 4.1 Package Diagram & Subsystem Design Classes

- **Issue:** `#3 [Design] Package diagram + subsystem design classes (mục 4.1)`
- **Author:** Phi (`524K0008`)
- **Diagrams:**
  - Package Diagram: [`models/package_diagram.png`](../models/package_diagram.png) (source: [`package_diagram.puml`](../models/package_diagram.puml), [`package_diagram.drawio`](../models/package_diagram.drawio))
  - Subsystem Design Classes: [`models/subsystem_design_classes.png`](../models/subsystem_design_classes.png) (source: [`subsystem_design_classes.puml`](../models/subsystem_design_classes.puml))

---

## 1. Phân tầng kiến trúc (4 Layers)

Hệ thống **SaigonBite** được tổ chức theo kiến trúc phân lớp chuẩn 4 tầng (tương ứng 4 package trong `/src`), tách biệt trách nhiệm rõ ràng:

1. **`view` (UI / Presentation Layer):** Thu nhận thao tác từ Actor (Customer, KitchenStaff, Shipper, Admin, Manager), hiển thị kết quả và gọi Controller. Không chứa business logic hay SQL.
2. **`controller` (Application & DTO Layer):** Điều phối luồng Use Case, quản lý boundary giao dịch qua `UnitOfWork`, chuyển đổi Entity ↔ DTO và gọi External Service Ports.
3. **`domain` (Domain Model Layer):** Chứa các persistent entity, enum trạng thái (`OrderStatus`, `PaymentStatus`, `DeliveryStatus`, `ItemAvailability`, `ReviewStatus`), và các quy tắc nghiệp vụ cốt lõi (chuyển trạng thái đơn, tính giá/giảm giá, điều kiện tạm dừng chuẩn bị).
4. **`dataaccess` (Data Access & Persistence Layer):** Chứa `UnitOfWork` và các Repository (`OrderRepository`, `HubRepository`, ...) thao tác với SQLite, cùng các interface cổng dịch vụ ngoài (`OnlinePaymentGateway`, `DistanceCalculationGateway`, `OrderNotificationGateway`, `RefundGateway`, ...).

---

## 2. Phân chia theo 5 Subsystem nghiệp vụ

| Subsystem | Use Cases | View & Controller | Domain Classes chính | Repositories & Ports |
|---|---|---|---|---|
| **Ordering** | UC1, UC2 | `PlaceOrderView`, `PlaceOrderController`, `IncomingOrderView`, `IncomingOrderController` | `Customer` (`LocalCustomer`, `ForeignTourist`), `DeliveryAddress`, `Order`, `OrderItem`, `Voucher`, `Payment` | `OrderRepository`, `VoucherRepository`, `PaymentRepository`, `HubRepository`, `HubMenuItemRepository`, `OnlinePaymentGateway`, `DistanceCalculationGateway`, `OrderNotificationGateway`, `RefundGateway`, `HubOrderingGateway` |
| **Kitchen** | UC3 | `OrderPreparationView`, `OrderPreparationController` | `KitchenStaff`, `StockIssue`, `Order`, `OrderItem`, `Hub`, `HubMenuItem` | `OrderRepository`, `HubRepository`, `HubMenuItemRepository`, `StockIssueRepository`, `ShipperDispatchGateway`, `OfficeReviewGateway` |
| **Delivery** | UC4 | `DeliverOrderView`, `DeliverOrderController` | `Shipper`, `Delivery`, `Order`, `Payment`, `Hub` | `OrderRepository`, `DeliveryRepository`, `PaymentRepository`, `DeliveryNotificationGateway` |
| **Catalogue** | UC5 | `CatalogueManagementView`, `CatalogueManagementController` | `Admin`, `Brand`, `MenuItem`, `Hub`, `HubMenuItem` | `BrandRepository`, `MenuItemRepository`, `HubMenuItemRepository`, `HubRepository`, `OrderItemRepository` |
| **Reporting** | UC6 | `ManagementReportView`, `ManagementReportController` | `ItemRefund` + truy vấn read-only trên `Order`, `OrderItem`, `Hub`, `Payment`, `Delivery`, `MenuItem` | `OrderRepository`, `HubRepository`, `DeliveryRepository` *(read-only, không dùng `UnitOfWork` ghi dữ liệu)* |

---

## 3. Quy tắc phụ thuộc giữa các lớp & subsystem
- **Top-down strictly:** `view` → `controller` → `domain` và `dataaccess`; `dataaccess` phụ thuộc `domain` để hydrate/persist entity. `domain` không phụ thuộc ngược vào `controller`, `view`, hay `dataaccess`.
- **Subsystems dùng chung lõi `Order` & `Hub`:** `Kitchen`, `Delivery`, và `Reporting` đọc/cập nhật entity `Order` và `Hub` nhưng chỉ gọi đúng phương thức chuyển trạng thái hợp lệ hoặc query read-only (UC6).
