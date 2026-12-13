# System Architecture — Smart Local File Manager & Analyzer

> **Trạng thái hiện tại:** Đã hoàn thiện hạ tầng (Git, Backend `uv`/FastAPI, Frontend Vue 3/Bun/Tailwind v4, Docker Multi-stage) và 2 module lõi đầu tiên (`security.py`, `models.py`). Sẵn sàng bước tiếp vào `scanner.py`, `hasher.py`, `database.py`.

---

## 1. Tổng quan kiến trúc (Single-Container Monolith)

Dự án được thiết kế theo mô hình **Polyglot Repo** (`backend/` + `frontend/` chung 1 Git repository, không dùng Monorepo framework) và đóng gói thành **1 Docker container duy nhất** để người dùng cuối chạy ngay bằng một lệnh `docker compose up`.

```text
[ Browser (Vue 3 SPA) ]
         │
         ├── HTTP / REST (/api/*) ──────────────► [ FastAPI (Uvicorn) ]
         ├── SSE Progress (/api/jobs/*/events) ──►       │
         └── Static Assets (/, /assets/*) ───────►       ├──► [ core/ (Pure Python) ]
                                                         │        ├──► Local Filesystem (/data)
                                                         │        └──► SQLite WAL (/app/db/sfm.db)
                                                         └──► [ frontend_dist/ (Static build) ]
```

### Nguyên tắc thiết kế cốt lõi (Chống Over-engineering)
* **Không dùng Redis / PostgreSQL:** Dùng **SQLite (WAL mode)** nhúng sẵn trong Python để lưu bảng chỉ mục file (`file_index`) và lịch sử Undo (`action_logs`). Không cần kéo thêm container DB phụ, tiết kiệm RAM.
* **Không dùng Celery / RabbitMQ:** Tác vụ quét ổ đĩa nặng chạy bằng `asyncio.to_thread` kết hợp in-process Job Manager hỗ trợ báo tiến độ qua **SSE** và hủy giữa chừng (`CancellationToken`).
* **Không dùng Nuxt (SSR):** Ứng dụng tự host không cần SEO; build Vue 3 ra file tĩnh rồi để FastAPI phục vụ trực tiếp, không phải nuôi thêm tiến trình Node.js trong Docker.
* **Tách biệt tuyệt đối `core/` và `api/`:** Toàn bộ mã trong `backend/app/core/` là Python thuần (cấm import `fastapi`), giúp dễ viết Unit Test bằng `pytest` và tái sử dụng cho CLI nếu cần.

---

## 2. Cấu hình môi trường & Delivery

| Thành phần | Chế độ Dev Local (Windows) | Chế độ Production (Docker Linux) |
| :--- | :--- | :--- |
| **Backend** | `uv run uvicorn app.main:app --reload` (Port `8000`) | Chạy trong stage `python:3.12-slim` (Port `8000`) |
| **Frontend** | `bun run dev` (Port `5173`, proxy `/api` $\rightarrow$ `8000`) | Build sẵn ở stage `oven/bun:1-alpine`, copy `dist/` sang FastAPI |
| **Thư mục quản lý** | `../sample_data` (qua `SFM_ROOT_DIR`) | `/data` (mount từ host qua `docker-compose.yml`) |
| **SQLite DB** | `./data/sfm.db` (qua `SFM_DB_PATH`) | `/app/db/sfm.db` (lưu trong Docker volume `sfm_db`) |
| **Đồng bộ Type** | `bun run gen:types` sinh `src/api/schema.d.ts` từ `/openapi.json` | Đã biên dịch tĩnh lúc build |

---

## 3. Quy ước trạng thái trong tài liệu

* ✅ **Done:** Đã code xong và có Unit Test / đã kiểm tra thông mạch.
* 🚧 **Next Up:** Module chuẩn bị code ngay ở giai đoạn hiện tại.
* 📋 **Planned:** Đã chốt thiết kế, sẽ làm ở các giai đoạn tiếp theo.
* 🧊 **Backlog (Để dành sau v1.0):** Tính năng hay nhưng cố tình hoãn để tránh phình phạm vi — ghi chú lại kẻo quên.

---

## 4. Danh sách tính năng Backlog (Để dành sau v1.0)

> *Không code các mục này trước khi hoàn thành trọn vẹn Giai đoạn 1–4.*

* 🧊 **Real-time File Watcher (`watchdog`):** Tự động cập nhật SQLite index khi người dùng tự thêm/sửa/xóa file ngoài Windows Explorer. *(Lý do hoãn: sự kiện `inotify` khi mount ổ đĩa Windows vào Docker thường kém ổn định; v1.0 dùng quét theo yêu cầu + kiểm tra `(size, mtime_ns)`).*
* 🧊 **Xác thực cơ bản (Basic Auth / PIN Lock):** Bảo vệ giao diện web bằng mật khẩu nếu người dùng mở port ra mạng LAN/Internet.
* 🧊 **Xem trước file đa phương tiện (Preview):** Xem nhanh ảnh (thumbnail), PDF, Markdown và highlight code trực tiếp trên trình duyệt.
* 🧊 **Thùng rác mềm (Soft Trash):** Thay vì xóa vĩnh viễn khi dọn file trùng, chuyển vào thư mục `.sfm_trash/` có nút khôi phục và tự dọn sau X ngày.
* 🧊 **CLI Mode:** Đóng gói thêm lệnh terminal (ví dụ `sfm scan /path`) tận dụng lại 100% tầng `core/`.
* 🧊 **Benchmark & CI/CD:** Thiết lập GitHub Actions tự chạy `ruff`, `pytest`, `bun run build` và build thử Docker image mỗi khi push code.