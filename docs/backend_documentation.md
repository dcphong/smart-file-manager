# Backend Architecture & Module Specs (`backend/`)

**Stack:** Python 3.12+ | `uv` | FastAPI | Pydantic v2 | SQLite (WAL) | `aiofiles` | `pytest` | `ruff`

---

## 1. Cấu trúc thư mục Backend

```text
backend/
├── app/
│   ├── config.py          ✅ Cấu hình tập trung (pydantic-settings)
│   ├── main.py            ✅ Khởi chạy FastAPI, CORS, Health check, SPA Static
│   ├── core/              # LÕI PYTHON THUẦN (Cấm import FastAPI)
│   │   ├── security.py    ✅ Chặn Path Traversal & Zip Slip
│   │   ├── models.py      ✅ Dataclasses (@dataclass, slots=True, StrEnum)
│   │   ├── scanner.py     🚧 Quét đệ quy os.scandir + yield, chống Symlink Loop
│   │   ├── hasher.py      🚧 Tìm file trùng 3 tầng (Size -> Partial -> SHA-256)
│   │   ├── database.py    🚧 SQLite WAL mode (bảng file_index & action_logs)
│   │   ├── operations.py  📋 Move (xử lý EXDEV), Copy, Regex Rename, Zip/Unzip
│   │   └── history.py     📋 Dry-run preview & Undo / Rollback
│   └── api/               # TẦNG WEB API (Gọi xuống core/)
│       ├── schemas.py     📋 Pydantic Request/Response models
│       ├── jobs.py        📋 In-process Background Job Manager + Cancel + SSE
│       └── routes.py      📋 REST Endpoints, Streaming Upload/Download/Zip
├── tests/
│   ├── test_security.py   ✅ 7 tests (Path Traversal, Null Byte, Zip Slip)
│   └── test_models.py     ✅ 3 tests (Immutability, replace, wasted_bytes)
├── pyproject.toml         ✅ Dependencies, Ruff & Pytest config
└── uv.lock                ✅ Lockfile chuẩn môi trường
```

---

## 2. Chi tiết các file ĐÃ HOÀN THÀNH (✅)

### `app/config.py` ✅
* **Nghiệp vụ:** Đọc cấu hình từ biến môi trường (tiền tố `SFM_`) hoặc file `.env`, tự động ép kiểu sang `pathlib.Path` và chuẩn hóa đường dẫn tuyệt đối bằng `.resolve()`.
* **Biến quản lý:** `app_name`, `root_dir`, `db_path`, `frontend_dist`. Export singleton `settings`.

### `app/main.py` ✅
* **Nghiệp vụ:**
  * Khởi tạo ứng dụng FastAPI và cấu hình CORS cho Frontend Dev (`localhost:5173`).
  * Cung cấp endpoint `GET /api/health` kiểm tra trạng thái server và `root_dir`.
  * Ở chế độ Docker/Production: mount `/assets` và route fallback `/{full_path:path}` để serve Vue SPA, đã bọc `safe_resolve_path` để chặn đọc trộm file ngoài `frontend_dist` (trả `403`).

### `app/core/security.py` ✅
* **Nghiệp vụ:** Tầng khiên bảo mật đường dẫn cho toàn bộ ứng dụng.
* **Thành phần:**
  * `PathSecurityError(ValueError)`: Custom exception khi đường dẫn vi phạm phạm vi cho phép.
  * `safe_resolve_path(root_dir, target_path)`: Chặn null byte (`\x00`), giải mã `..` và symlink qua `.resolve()`, xác thực bằng `.is_relative_to()`.
  * `validate_zip_member(extract_dir, member_name)`: Chặn lỗ hổng **Zip Slip** (đường dẫn tuyệt đối hoặc `../../` bên trong file nén).

### `app/core/models.py` ✅
* **Nghiệp vụ:** Định nghĩa mô hình dữ liệu bất biến, tối ưu bộ nhớ bằng `slots=True` (giảm 40–50% RAM khi quét hàng trăm nghìn file).
* **Thành phần:**
  * `EntryType(StrEnum)`: `file`, `dir`, `symlink`.
  * `ActionType(StrEnum)`: `move`, `rename`, `copy`, `delete`, `unzip`.
  * `FileInfo`: Thông tin tệp (`path`, `relative_path`, `name`, `size`, `mtime_ns`, `entry_type`, `inode`, `sha256`) + properties `extension`, `is_dir`.
  * `DuplicateGroup`: Nhóm file trùng mã băm + properties `count`, `wasted_bytes`.
  * `ActionRecord`: Bản ghi thao tác ghi kèm mốc thời gian UTC mặc định.

---

## 3. Đặc tả các module SẮP XÂY DỰNG (🚧 & 📋)

### Giai đoạn 1 — Đọc, Quét, Băm & Index (🚧 Next Up)

#### `app/core/scanner.py` 🚧
* **Nghiệp vụ:** Duyệt cây thư mục tốc độ cao, không tràn RAM và không bị treo vô hạn.
* **Kỹ thuật cốt lõi:**
  * Dùng `os.scandir()` thay vì `os.walk()` (giảm số lần gọi system call `stat`).
  * Dùng **Generator (`yield FileInfo`)** trả từng file ra ngay khi đọc thay vì gom toàn bộ vào 1 `list` khổng lồ.
  * Chống **Symlink Loop** bằng cách lưu `visited_inodes: set[tuple[int, int]]` (`st_dev`, `st_ino`).
  * Bỏ qua an toàn các thư mục/file bị khóa quyền (`PermissionError`, `OSError`) và ghi nhận vào danh sách cảnh báo thay vì làm sập tiến trình quét.
  * Hỗ trợ tính toán thống kê dung lượng theo thư mục và theo đuôi file (`.mp4`, `.pdf`, `.zip`...).

#### `app/core/hasher.py` 🚧
* **Nghiệp vụ:** Phát hiện file trùng nội dung trên ổ cứng lớn với tốc độ cao.
* **Thuật toán 3 tầng (kiểu Czkawka):**
  1. **Tầng 1 (Size Grouping):** Gom nhóm các file có cùng `size` (bỏ qua file 0 byte và các file có `size` duy nhất $\rightarrow$ loại ngay ~80% ứng viên).
  2. **Tầng 2 (Partial Hash):** Với các nhóm còn lại, chỉ đọc **4KB đầu + 4KB cuối** của file rồi băm nhanh để loại tiếp các file trùng dung lượng nhưng khác nội dung.
  3. **Tầng 3 (Full SHA-256):** Chỉ băm toàn bộ file theo từng chunk **64KB** (`open(..., "rb")` + `iter(partial(f.read, 65536), b"")`) cho các cặp vẫn khớp Tầng 2.
* **Tích hợp Cache:** Kiểm tra bảng `file_index` trong SQLite trước; nếu `(path, size, mtime_ns)` không đổi thì lấy luôn `sha256` đã lưu.

#### `app/core/database.py` 🚧
* **Nghiệp vụ:** Quản lý kết nối SQLite nhúng, bật sẵn `PRAGMA journal_mode=WAL;` và `PRAGMA synchronous=NORMAL;` để hỗ trợ đọc/ghi đồng thời mượt mà.
* **Schema dự kiến:**
  * Bảng `file_index`: `(path TEXT PRIMARY KEY, size INTEGER, mtime_ns INTEGER, inode INTEGER, sha256 TEXT, updated_at TEXT)`.
  * Bảng `action_logs`: `(id INTEGER PRIMARY KEY AUTOINCREMENT, batch_id TEXT, action_type TEXT, source_path TEXT, target_path TEXT, created_at TEXT, undone INTEGER DEFAULT 0)`.

---

### Giai đoạn 2 — Thao tác ghi an toàn & Undo (📋 Planned)

#### `app/core/operations.py` 📋
* **Nghiệp vụ:** Thực hiện các thao tác thay đổi dữ liệu thật trên ổ cứng một cách an toàn.
* **Các bài toán bắt buộc xử lý:**
  * **Move an toàn (`EXDEV`):** Bắt lỗi `errno.EXDEV` (khi di chuyển giữa 2 volume khác nhau trong Docker) $\rightarrow$ tự động chuyển sang copy nguyên tử + đối chiếu dung lượng rồi mới xóa file gốc.
  * **Regex Batch Rename:** Đổi tên hàng loạt theo biểu thức chính quy, tự kiểm tra xung đột trùng tên đích trước khi thực thi.
  * **Safe Unzip:** Giải nén file `.zip` bằng cách kiểm tra mọi entry qua `validate_zip_member()` trước khi ghi ra đĩa.

#### `app/core/history.py` 📋
* **Nghiệp vụ:** Hỗ trợ xem trước (Dry-Run) và hoàn tác (Undo) theo từng đợt thao tác (`batch_id`).
* **Cơ chế:**
  * Chế độ `dry_run=True` trả về danh sách thay đổi dự kiến `(old_path -> new_path, status/conflict)` mà không chạm vào ổ cứng.
  * Hàm `undo_batch(batch_id)` đọc ngược các bản ghi trong `action_logs` và đảo chiều thao tác (ví dụ `RENAME` / `MOVE`: chuyển `target_path` về lại `source_path`), đánh dấu `undone = 1`.

---

### Giai đoạn 3 — Tầng Web API, Streaming & Jobs (📋 Planned)

#### `app/api/schemas.py` 📋
* **Nghiệp vụ:** Khai báo Pydantic v2 models cho Request/Response, đảm bảo OpenAPI schema sạch đẹp để sinh TypeScript types tự động sang Frontend.

#### `app/api/jobs.py` 📋
* **Nghiệp vụ:** Quản lý các tác vụ nền nặng (quét ổ đĩa, tìm file trùng) ngay trong tiến trình Python.
* **Cơ chế:** Trả ngay `job_id`, chạy hàm đồng bộ trong `core/` bằng `asyncio.to_thread`, cập nhật tiến độ (`scanned_files`, `percent`, `status`), hỗ trợ `threading.Event` làm `CancellationToken` để hủy giữa chừng, và phát sự kiện tiến độ qua **SSE**.

#### `app/api/routes.py` 📋
* **Nghiệp vụ:** Nhóm các endpoint REST chính:
  * `GET /api/files`: Liệt kê nội dung thư mục + breadcrumb.
  * `POST /api/files/upload`: Streaming upload theo chunk (không tràn RAM với file nhiều GB).
  * `GET /api/files/download` & `POST /api/files/download-zip`: Streaming download & nén `.zip` trực tiếp trên luồng (**on-the-fly zip streaming**).
  * `POST /api/operations/rename` & `POST /api/operations/move`: Hỗ trợ `dry_run` và ghi `action_logs`.
  * `POST /api/jobs/scan-duplicates` & `GET /api/jobs/{job_id}/events`: Khởi chạy quét trùng, xem tiến độ SSE, và `POST /api/jobs/{job_id}/cancel`.
  * `GET /api/history` & `POST /api/history/{batch_id}/undo`: Xem lịch sử và hoàn tác.