# SaigonBite — Food Delivery Hub System

Đồ án môn Requirements Analysis & Design (RAD). Có hai cách chạy: Docker (app + MySQL) hoặc chạy local bằng SQLite.

## Cách 1: Docker (app + MySQL)
Cần cài Docker Desktop.

1. Tạo file `.env` từ mẫu, rồi đổi mật khẩu và điền `SECRET_KEY`:
   ```powershell
   Copy-Item .env.example .env
   ```
   Có thể tạo `SECRET_KEY` bằng lệnh:
   ```powershell
   python -c "import secrets; print(secrets.token_hex(32))"
   ```
2. Chạy:
   ```powershell
   docker compose up --build
   ```
3. Mở **http://localhost:8000**. MySQL chạy ở `localhost:3306`.

Lưu ý:
- Lần chạy đầu, app tự tạo bảng và nạp dữ liệu mẫu. Dữ liệu được giữ trong volume `mysql-data`.
- Mật khẩu MySQL trong `.env` chỉ được áp dụng khi volume được tạo lần đầu. Nếu đổi mật khẩu sau đó, hoặc muốn quay về dữ liệu mẫu ban đầu, hãy xoá volume rồi chạy lại (mất hết dữ liệu):
  ```powershell
  docker compose down -v
  ```

## Cách 2: Chạy local (SQLite, không cần Docker)
Cần Python 3.13 (cùng bản với Docker image).

1. Cài thư viện (một lần):
   ```powershell
   pip install -r requirements.txt
   ```
2. Chạy:
   ```powershell
   python src/main.py
   ```
   Hoặc chạy có tự reload khi sửa code:
   ```powershell
   uvicorn main:app --app-dir src --reload
   ```
3. Mở **http://127.0.0.1:8000**.

Lưu ý:
- Lần chạy đầu, app tự tạo file `src/infrastructure/database/saigonbite.db` kèm dữ liệu mẫu. Muốn quay về dữ liệu mẫu thì dừng server, xoá file này và chạy lại:
  ```powershell
  Remove-Item src\infrastructure\database\saigonbite.db
  ```
- Đổi cổng, ví dụ sang 8080:
  ```powershell
  $env:PORT=8080; python src/main.py
  ```

## Tài khoản demo
Mọi tài khoản dùng chung mật khẩu `SaigonBite@2026`. Khách mới có thể tự đăng ký ở `/signup`.

| Vai trò | Username |
|---|---|
| Customer | `anh.nguyen`, `bao.tran`, `emily.carter`, `kenji.takahashi` (hai khách du lịch cũng đăng nhập được bằng `emily.carter@example.com`, `kenji.takahashi@example.com`) |
| Kitchen Staff | `hung.le` (hub Q1), `mai.pham` (hub Q3), `tung.vo` (hub Bình Thạnh) |
| Shipper | `phuoc.nguyen`, `nam.dang`, `khoa.bui` |
| Administrator | `khai.tran`, `hoa.dinh` |
| Manager | `linh.hoang` |
| Office Staff | `truc.ngo` |

## Chạy test
```powershell
python -m unittest discover -s src/tests -v
```
Test dùng database tạm nên không ảnh hưởng dữ liệu đang chạy.

Chạy test trên MySQL: chạy `docker compose up db` trước, rồi chạy lệnh dưới (mất vài phút):
```powershell
$env:MYSQL_HOST="127.0.0.1"; $env:MYSQL_USER="root"; $env:MYSQL_PASSWORD="<MYSQL_ROOT_PASSWORD trong .env>"; python -m unittest discover -s src/tests
```
