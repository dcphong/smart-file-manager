# Frontend Architecture & UI Specs (`frontend/`)

**Stack:** Vue 3 (Composition API `<script setup>`) | TypeScript | Vite | Bun | Tailwind CSS v4 | Pinia | TanStack Vue Query v5 | Lucide Icons | `openapi-typescript`

---

## 1. Cấu trúc thư mục Frontend

```text
frontend/
├── src/
│   ├── main.ts                 ✅ Khởi tạo App, Pinia, QueryClient (v5) + Devtools
│   ├── style.css               ✅ Kích hoạt Tailwind CSS v4 (@import "tailwindcss")
│   ├── App.vue                 ✅ Shell tạm kiểm tra kết nối /api/health
│   ├── api/
│   │   ├── schema.d.ts         ✅ Tự động sinh từ FastAPI (bun run gen:types)
│   │   └── client.ts           📋 Wrapper gọi API có Type Safety + xử lý lỗi chung
│   ├── stores/                 # PINIA — CHỈ GIỮ CLIENT/UI STATE (Giữ siêu mỏng)
│   │   └── ui.ts               📋 Selection, Clipboard (Cut/Copy), View mode, Sidebar
│   ├── composables/            # TANSTACK QUERY & SSE HOOKS
│   │   ├── useFiles.ts         📋 Query danh sách file, Mutation move/rename/delete
│   │   └── useJobProgress.ts   📋 Kết nối EventSource (SSE) nhận tiến độ % & Cancel
│   ├── components/
│   │   ├── FileTree.vue        📋 Recursive Component hiển thị cây thư mục
│   │   ├── FileTable.vue       📋 Bảng danh sách file, sort, chọn nhiều (multi-select)
│   │   ├── UploadDropzone.vue  📋 Kéo thả upload file lớn kèm thanh tiến độ
│   │   ├── RenameModal.vue     📋 Hộp thoại Regex Rename có bảng Dry-Run live preview
│   │   └── StorageChart.vue    📋 Biểu đồ phân bổ dung lượng theo thư mục / đuôi file
│   └── views/
│       ├── ExplorerView.vue    📋 Màn hình duyệt & thao tác file chính
│       ├── DuplicatesView.vue  📋 Màn hình quét & dọn dẹp file trùng
│       └── HistoryView.vue     📋 Màn hình lịch sử thao tác & nút Undo
├── vite.config.ts              ✅ Plugin Vue + Tailwind v4 + Proxy /api -> :8000
├── package.json                ✅ Dependencies & script gen:types
└── bun.lock                    ✅ Lockfile chuẩn Bun
```

---

## 2. Nguyên tắc quản lý State (Rất quan trọng)

* **TanStack Vue Query v5 (`@tanstack/vue-query`) = Server State:**
  * Toàn bộ dữ liệu từ FastAPI (cây thư mục, kết quả quét file trùng, thống kê dung lượng, lịch sử thao tác) đi qua `useQuery` / `useMutation`.
  * Cấu hình mặc định đã chốt ở `main.ts`: `staleTime: 30s`, `gcTime: 5m`, `refetchOnWindowFocus: false`, `enableDevtoolsV6Plugin: true`.
  * Sau mọi thao tác ghi (Move, Rename, Delete, Undo), gọi `queryClient.invalidateQueries(...)` để giao diện tự làm mới dữ liệu chuẩn xác.
* **Pinia = Client / UI State thuần:**
  * Tuyệt đối **không** copy dữ liệu API vào Pinia.
  * Pinia chỉ lưu: danh sách đường dẫn đang được tick chọn (`selectedPaths`), bộ nhớ tạm Cut/Copy (`clipboard`), chế độ xem (`list` / `grid`), trạng thái đóng mở Sidebar/Modal.

---

## 3. Đặc tả các màn hình & tính năng SẮP XÂY DỰNG (📋 Giai đoạn 4)

### 3.1. `ExplorerView.vue` (Quản lý tệp tin)
* **Layout:** Sidebar trái (`FileTree.vue` đệ quy) + Khung chính bên phải (Thanh Breadcrumb + Toolbar thao tác + `FileTable.vue`).
* **Nghiệp vụ:**
  * Duyệt thư mục mượt mà nhờ cache của TanStack Query.
  * Chọn nhiều file/folder cùng lúc để: Tải xuống dạng `.zip`, Di chuyển (Cut/Paste), Đổi tên hàng loạt (mở `RenameModal.vue`), hoặc Xóa.
  * Kéo thả file từ máy tính vào trình duyệt để upload (`UploadDropzone.vue`).

### 3.2. `DuplicatesView.vue` (Phân tích & Dọn file trùng)
* **Nghiệp vụ:**
  * Nút **"Bắt đầu quét"** gọi `POST /api/jobs/scan-duplicates` $\rightarrow$ mở kết nối SSE (`useJobProgress.ts`) hiển thị thanh tiến độ `%`, số file đã quét và nút **"Hủy (Cancel)"**.
  * Khi quét xong, hiển thị tổng dung lượng lãng phí (`wasted_bytes`) và danh sách từng `DuplicateGroup`.
  * Nút chọn nhanh thông minh: *"Giữ bản cũ nhất / Chọn các bản thừa"* để người dùng dọn dẹp an toàn.

### 3.3. `RenameModal.vue` (Đổi tên hàng loạt Regex + Dry-Run)
* **Nghiệp vụ:**
  * Ô nhập Pattern (Regex) và chuỗi thay thế (Replace).
  * Tự động gọi API với `dry_run=true` (có debounce ~300ms) để hiển thị **bảng xem trước trực tiếp** (Tên cũ $\rightarrow$ Tên mới), bôi đỏ ngay các dòng bị xung đột trùng tên trước khi cho bấm nút "Áp dụng".

### 3.4. `HistoryView.vue` (Lịch sử & Hoàn tác)
* **Nghiệp vụ:**
  * Liệt kê các đợt thao tác (`batch_id`) theo thời gian gần nhất.
  * Nút **Undo** 1 chạm gọi `POST /api/history/{batch_id}/undo` và tự động làm mới lại cây thư mục.

---

## 4. Quy trình đồng bộ API Type mỗi khi sửa Backend

Mỗi khi thêm hoặc sửa endpoint trong `backend/app/api/routes.py` / `schemas.py`:
1. Đảm bảo Backend đang chạy ở cổng `8000`.
2. Chạy `bun run gen:types` trong thư mục `frontend/`.
3. File `frontend/src/api/schema.d.ts` sẽ tự động cập nhật — TypeScript sẽ báo đỏ ngay lập tức nếu Frontend gọi sai tên trường hoặc sai kiểu dữ liệu.