# SaigonBite — Food Delivery Hub System

Hệ thống quản lý đặt món và giao nhận tập trung tại các Hub (**SaigonBite**) — đồ án môn Requirements Analysis & Design (RAD).

## Tech Stack
- **Backend & Web UI:** Python 3 (built-in `http.server` + `sqlite3`, không cần cài thêm thư viện ngoài)
- **Database:** SQLite 3 (`database/schema.sql` + `database/seed.sql`)
- **Architecture:** 4-Layer Architecture (`view` → `controller` → `domain` → `dataaccess`) chia theo 5 subsystem (`Ordering`, `Kitchen`, `Delivery`, `Catalogue`, `Reporting`)

## Cấu trúc thư mục

```text
RAD_Final_SaigonBite/
├── UC1_PlaceOrder/           # Module & docs UC1 (Đinh Ngọc Hoa - 524K0031)
├── UC2_ConfirmRejectOrder/   # Module & docs UC2 (Phi - 524K0008)
├── UC3_PrepareOrder/         # Module & docs UC3 (Phi - 524K0008)
├── UC4_DeliverOrder/         # Module & docs UC4 (Đinh Ngọc Hoa - 524K0031)
├── UC5_ManageCatalogue/      # Module & docs UC5 (Trần Hoàng Khải - 523V0003)
├── UC6_Reports/              # Module & docs UC6 (Trần Hoàng Khải - 523V0003)
├── database/
│   ├── schema.sql            # DDL tạo toàn bộ bảng & ràng buộc
│   └── seed.sql              # Dữ liệu mẫu đầy đủ cho cả 6 UC
├── docs/
│   ├── section_4_1_architecture_design.md  # Mô tả Package & Subsystem (mục 4.1)
│   └── class_to_table_mapping.md           # Bảng mapping Class -> Table (mục 4.2)
├── models/
│   ├── package_diagram.puml                # Nguồn PlantUML Package Diagram
│   ├── package_diagram.drawio              # Nguồn draw.io Package Diagram
│   ├── package_diagram.png                 # Ảnh export + Author ID
│   ├── subsystem_design_classes.puml       # Nguồn PlantUML Subsystem Design Classes
│   └── subsystem_design_classes.png        # Ảnh export + Author ID
└── src/
    ├── app.py                # Entrypoint chạy local web server
    ├── view/                 # UI / Presentation layer (HTML views + UC pages)
    ├── controller/           # Application controllers & DTOs
    ├── domain/               # Domain entities, enums, business rules
    └── dataaccess/           # SQLite connection, UnitOfWork & Repositories
```

## Cách chạy local

### 1. Khởi tạo SQLite database sạch từ schema & seed
```bash
rm -f database/saigonbite.db
sqlite3 database/saigonbite.db < database/schema.sql
sqlite3 database/saigonbite.db < database/seed.sql
```
> Lưu ý: `src/app.py` cũng tự động khởi tạo `database/saigonbite.db` từ `schema.sql` và `seed.sql` nếu file `.db` chưa tồn tại.

### 2. Chạy ứng dụng skeleton
```bash
python3 src/app.py
```
Mở trình duyệt tại: **http://127.0.0.1:8000**

Các route skeleton có sẵn:
- `/` — Trang chủ SaigonBite Dashboard (kiểm tra kết nối DB & link tới 6 UC)
- `/uc1` — UC1: Place an Order
- `/uc2` — UC2: Confirm or Reject an Incoming Order
- `/uc3` — UC3: Prepare an Order and Mark It Ready
- `/uc4` — UC4: Deliver an Order
- `/uc5` — UC5: Manage Brands and Menu Items
- `/uc6` — UC6: Produce Management Reports
- `/health` — JSON health check

### 3. Tuỳ chọn cổng (port)
```bash
PORT=8080 python3 src/app.py
```
