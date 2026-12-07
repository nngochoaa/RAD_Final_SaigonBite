# SaigonBite — Food Delivery Hub System

Hệ thống quản lý đặt món và giao nhận tập trung tại các Hub (**SaigonBite**) — đồ án môn Requirements Analysis & Design (RAD).

## Tech Stack
- **Backend & Web UI:** Python 3 + FastAPI (chạy bằng uvicorn); giao diện là template **Jinja2** do server render, CSS trong `src/shared/static/`
- **Thư viện:** `requirements.txt` (`fastapi`, `uvicorn`, `python-multipart` để đọc form)
- **Database:** MySQL 8 chạy trong container riêng (Docker); chạy local không Docker thì dùng SQLite. Cùng một `schema.sql` + `seed.sql` (SQL viết theo cú pháp chạy được trên cả hai)
- **Docker:** `Dockerfile` (app) + `docker-compose.yml` (app + MySQL)
- **Architecture:** Modular monolith — mỗi module nghiệp vụ (`ordering`, `kitchen`, `delivery`, `catalogue`, `reporting`) có đủ 3 tầng UI → Business Logic → Data Access, tất cả dùng chung một database SQLite

## Cấu trúc thư mục

```text
RAD_Final_SaigonBite/
├── docs/
│   ├── PlaceOrder/           # UC1 (Đinh Ngọc Hoa - 524K0031)
│   ├── ConfirmRejectOrder/   # UC2 (Phi - 524K0008)
│   ├── PrepareOrder/         # UC3 (Phi - 524K0008)
│   ├── DeliverOrder/         # UC4 (Đinh Ngọc Hoa - 524K0031)
│   ├── ManageCatalogue/      # UC5 (Trần Hoàng Khải - 523V0003)
│   ├── Reports/              # UC6 (Trần Hoàng Khải - 523V0003)
│   ├── section_4_1_architecture_design.md  # Mô tả Package & Subsystem (mục 4.1)
│   └── class_to_table_mapping.md           # Bảng mapping Class -> Table (mục 4.2)
├── models/
│   ├── package_diagram.puml                # Nguồn PlantUML Package Diagram
│   ├── package_diagram.drawio              # Nguồn draw.io Package Diagram
│   ├── package_diagram.png                 # Ảnh export + Author ID
│   ├── subsystem_design_classes.puml       # Nguồn PlantUML Subsystem Design Classes
│   └── subsystem_design_classes.png        # Ảnh export + Author ID
├── Dockerfile                # Image của app (Python + FastAPI)
├── docker-compose.yml        # 2 container: app + MySQL
├── .env.example              # Mẫu cấu hình MySQL (copy thành .env)
├── requirements.txt
└── src/
    ├── main.py               # App entrypoint: FastAPI app + lifespan (tạo DB khi khởi động)
    ├── tests/test_iterations_2_3.py  # Kịch bản test Iteration 2 & 3 + phân quyền
    ├── api.py                # Gắn router của mọi module vào 1 bảng URL, báo lỗi nếu URL trùng
    ├── modules/              # Mỗi module = một nhóm use case, đủ các tầng bên dưới
    │   ├── ordering/         #   Place Order, Confirm/Reject Order
    │   ├── kitchen/          #   Prepare Order
    │   ├── delivery/         #   Deliver Order
    │   ├── catalogue/        #   Manage Brands & Menu Items
    │   ├── reporting/        #   Management Reports
    │   ├── dashboard/        #   Trang giới thiệu, /health
    │   └── auth/             #   Đăng nhập (mật khẩu, phiên ký), menu theo vai trò, bảng quyền CRUD Check (NFR-02)
    ├── infrastructure/       # Kỹ thuật dùng chung, không chứa quy tắc nghiệp vụ
    │   ├── config/settings.py      # HOST, PORT, kết nối MySQL (MYSQL_*), đường dẫn SQLite
    │   ├── database/               # RDBMS dùng chung cho mọi module
    │   │   ├── connection.py       #   Kết nối MySQL/SQLite, query helpers, UnitOfWork
    │   │   ├── schema.sql          #   DDL tạo toàn bộ bảng & ràng buộc
    │   │   ├── seed.sql            #   Dữ liệu mẫu cho cả 6 UC
    │   │   └── saigonbite.db       #   (SQLite, tự sinh khi chạy local, không commit)
    │   └── web/
    │       ├── response.py         #   Redirect kèm thông báo (Post/Redirect/Get), đọc form
    │       ├── middleware.py       #   Middleware chạy quanh mọi request (giới hạn kích thước form)
    │       └── templates.py        #   Cấu hình Jinja2: render("ordering/place_order.html", ...)
    └── shared/               # Dùng chung giữa các module
        ├── common.py         #   DomainError, vn_now (giờ Việt Nam), new_id
        ├── enums.py          #   Enum trạng thái dùng chung
        ├── templates/        #   base.html (khung trang + menu), macros.html (notice, table, post_button)
        └── static/css/style.css  # CSS chung, phục vụ ở /static/css/style.css
```

Mỗi module có cùng bố cục (file nào không có nội dung thì không tạo, vd. `reporting/` chưa có `crud.py`):

| File | Vai trò | Ví dụ |
|---|---|---|
| `router.py` | HTTP edge: URL, redirect, status code | `router = APIRouter()`, `@router.get("/kitchen")` |
| `schemas.py` | Hợp đồng request/response: đọc & kiểm tra dữ liệu form, DTO | `parse_quantity`, `UseCaseCardDTO` |
| `views.py` | Chọn template và truyền dữ liệu cho nó | `PlaceOrderView` |
| `templates/*.html` | Giao diện (Jinja2), kế thừa `shared/base.html` | `templates/place_order.html` |
| `service.py` | Business logic điều phối use case, không biết HTTP | `PlaceOrderController` |
| `models.py` | Entity & quy tắc nghiệp vụ, khớp với bảng trong DB | `Order`, `Voucher`, `Hub` |
| `crud.py` | Đọc/ghi database, không chứa quy tắc nghiệp vụ | `OrderRepository` |

Giao diện (Jinja2):
- Mỗi module để file `.html` trong `modules/<module>/templates/` và gọi chúng bằng tên `"<module>/<file>.html"`. Khung trang chung là `shared/base.html`.
- Sửa giao diện chỉ cần sửa file `.html`/`.css`, không đụng Python. Mọi `{{ giá trị }}` được tự escape HTML.
- Template dùng biến không tồn tại sẽ báo lỗi ngay (StrictUndefined) thay vì in ra chuỗi rỗng.

Quy tắc phụ thuộc:
- `main.py` → `api.py` → `modules/*/router.py` → `schemas` / `service` / `views` → `crud` → `infrastructure/database`.
- `models.py` không phụ thuộc HTTP hay database; `service.py` không biết HTTP; `crud.py` không chứa quy tắc nghiệp vụ.
- Thêm trang hoặc action mới: viết trong module rồi khai báo URL trong `router.py` của module đó. `api.py` tự gắn vào, không cần sửa.
- Module được dùng code của module khác bằng cách import thẳng file, ví dụ `from modules.ordering.models import Order`.
- Mọi module dùng chung một database. Có biến môi trường `MYSQL_HOST` thì dùng MySQL, không có thì dùng file SQLite.

## Chạy bằng Docker (app + MySQL)
Tạo file `.env` từ mẫu rồi sửa mật khẩu (file `.env` không được commit):
```powershell
Copy-Item .env.example .env
```
```powershell
docker compose up --build
```
- App: **http://localhost:8000** · MySQL: `localhost:3306` (đổi bằng `MYSQL_PORT`), database/user/mật khẩu lấy từ `.env`.
- Không có `.env` thì compose dùng giá trị dev mặc định: user/mật khẩu `saigonbite`/`saigonbite`, root `root`.
- `MYSQL_ROOT_PASSWORD`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE` chỉ có tác dụng lần đầu MySQL khởi tạo. Đổi sau đó thì phải `docker compose down -v` (mất dữ liệu) để tạo lại.
- Lần đầu chạy, app tự tạo bảng từ `schema.sql` và nạp `seed.sql` vào MySQL. Dữ liệu được giữ trong volume `mysql-data` giữa các lần chạy.
- Muốn quay về dữ liệu mẫu ban đầu: xoá luôn volume rồi chạy lại.
```powershell
docker compose down -v
```

## Cách chạy local (không Docker, dùng SQLite)

### 1. Khởi tạo SQLite database sạch từ schema & seed
`src/main.py` tự tạo `src/infrastructure/database/saigonbite.db` từ `schema.sql` + `seed.sql` nếu file `.db` chưa có.
Muốn quay về dữ liệu mẫu ban đầu (hoặc sau khi sửa `schema.sql`/`seed.sql`): dừng server, xoá file `.db`, chạy lại.
```powershell
Remove-Item src\infrastructure\database\saigonbite.db
```

### 2. Cài thư viện (một lần)
```powershell
pip install -r requirements.txt
```

### 3. Chạy ứng dụng
```powershell
python src/main.py
```
Hoặc chạy có tự reload khi sửa code:
```powershell
uvicorn main:app --app-dir src --reload
```
Mở trình duyệt tại: **http://127.0.0.1:8000** · Tài liệu API tự sinh của FastAPI: **http://127.0.0.1:8000/docs**

Các trang (cột phải là vai trò được vào, theo sheet **CRUD Check**):

| Trang | Nội dung | Ai vào được |
|---|---|---|
| `/` | Trang giới thiệu (brand, hub). Đã đăng nhập thì chuyển thẳng tới trang đầu tiên của mình | Khách vãng lai |
| `/login` | Đăng nhập bằng username + mật khẩu | Ai cũng vào được |
| `/account` | Thông tin tài khoản và bảng quyền của mình | Mọi người đã đăng nhập |
| `/place-order` | Place an Order | Customer |
| `/incoming-orders` | Confirm or Reject an Incoming Order | Kitchen Staff |
| `/kitchen` | Prepare an Order and Mark It Ready | Kitchen Staff |
| `/deliveries` | Deliver an Order | Shipper |
| `/catalogue` | Manage Brands and Menu Items | Administrator |
| `/reports` | Produce Management Reports | Manager |
| `/health` | JSON health check | Ai cũng vào được |

### Đăng nhập và phân quyền (NFR-02)
Tài khoản mẫu (mật khẩu chung cho mọi tài khoản demo: `SaigonBite@2026`):

| Vai trò | Username |
|---|---|
| Customer | `anh.nguyen`, `bao.tran`, `emily.carter`, `kenji.takahashi` |
| Kitchen Staff | `hung.le` (hub Q1), `mai.pham` (hub Q3), `tung.vo` (hub Bình Thạnh) |
| Shipper | `phuoc.nguyen`, `nam.dang`, `khoa.bui` |
| Administrator | `khai.tran`, `hoa.dinh` |
| Manager | `linh.hoang` |
| Office Staff | `truc.ngo` (chưa có trang nào, chỉ có `/account`) |

- Tài khoản nằm trong bảng `user_accounts` (username, mật khẩu băm PBKDF2-SHA256, vai trò, `person_id` trỏ tới người trong bảng của vai trò đó, `is_active`). Khoá tài khoản (`is_active = 0`) thì người đó bị đăng xuất ngay ở request tiếp theo.
- Phiên đăng nhập là cookie `httponly` được ký bằng `SECRET_KEY` (đặt trong `.env`) và hết hạn sau 12 giờ, nên không sửa hay giả được trên trình duyệt.
- Menu chỉ hiện các trang vai trò đó được vào (`src/modules/auth/navigation.py`). Chưa đăng nhập mà mở trang cần quyền thì được chuyển tới `/login`, đăng nhập xong quay lại đúng trang đó. Đăng nhập rồi nhưng không đủ quyền thì báo 403.
- Bảng quyền nằm ở `src/modules/auth/models.py` (`CRUD_CHECK`), chép từng dòng từ sheet CRUD Check: mỗi vai trò chỉ được Create/Read/Update/Delete một entity **trong đúng use case** ghi ở ô đó. Mỗi route khai báo quyền cần có, ví dụ `Depends(require(UseCase.CONFIRM_REJECT, "Order", "U"))`.
- Quyền theo bản ghi: khách chỉ đặt đơn cho chính mình, nhân viên bếp chỉ thao tác đơn của hub mình. Danh tính lấy từ tài khoản đăng nhập, không lấy từ form.
- App tự tạo các bảng mới (`user_accounts`, `managers`, `office_staff`) kèm dữ liệu mẫu khi khởi động trên database cũ.

### 4. Tuỳ chọn cổng (port)
```powershell
$env:PORT=8080; python src/main.py
```

### 5. Chạy test
```powershell
python -m unittest discover -s src/tests -v
```
Mỗi test dùng một database tạm tạo từ `schema.sql` + `seed.sql`, nên không đụng tới `src/infrastructure/database/saigonbite.db`.

Chạy cùng bộ test trên MySQL (cần `docker compose up db` trước; mỗi test dựng lại database `saigonbite_test` nên mất vài phút):
```powershell
$env:MYSQL_HOST="127.0.0.1"; $env:MYSQL_USER="root"; $env:MYSQL_PASSWORD="root"; python -m unittest discover -s src/tests
```

## Phạm vi đã làm (theo Iteration Plan)

**Iteration 2 — luồng đặt món → bếp**
- Đặt đơn (Place Order): lưu đơn `Pending`, chụp lại tên và giá món tại thời điểm đặt (A-08). Thanh toán COD → `Unpaid`; Online → `Paid` (cổng thanh toán đang giả lập).
- Xác nhận/từ chối (Confirm/Reject): chỉ nhân viên bếp của đúng hub mới được thao tác; chỉ đơn `Pending` mới được nhận hoặc từ chối; từ chối bắt buộc có lý do (FR-12); đơn đã trả online thì tự ghi hoàn tiền (FR-30).
- Chuẩn bị món (Kitchen Prep): `Accepted → Preparing → Ready` có ghi thời điểm; đơn có stock issue đang mở thì bị tạm dừng (A-04).

**Iteration 3 — quản lý danh mục + đặt món đầy đủ**
- Catalogue: thêm/sửa brand và món (tên không rỗng, không trùng; giá > 0); gán hoặc bỏ món khỏi từng hub. Xoá chỉ khi chưa có đơn hoặc voucher nào tham chiếu, ngược lại thì archive và tắt món đó ở mọi hub (A-08).
- Place Order: chỉ hiện món còn bán (chưa archive, đang Available ở hub); xem bảng giá đầy đủ trước khi xác nhận (FR-03); chặn địa chỉ ngoài bán kính giao (FR-07); phí giao theo bậc khoảng cách (FR-08); kiểm tra voucher: còn hiệu lực, đúng ngày, đúng hub/brand, đủ giá trị tối thiểu, chưa vượt giới hạn tổng và theo khách (A-01); tối đa 1 voucher (FR-04). Giảm giá được chia theo từng món để báo cáo doanh thu (A-09).

**Quy tắc đang dùng giá trị tạm** (khách hàng chưa xác nhận, sửa trong `models.py` của module):
- Phí giao: ≤1 km 12.000 · ≤2 km 15.000 · ≤3 km 18.000 · trên 3 km 20.000 VND. Khoảng cách đường đi = khoảng cách đường chim bay × 1,4 (`modules/catalogue/models.py`).
- Surcharge = 0 (`modules/ordering/models.py`).

**Để lại cho Iteration 4:** kiểm tra món còn hàng và sức chứa của hub khi bếp nhận đơn, báo stock issue, giao hàng (UC4).
