# Midar Legacy Repo (iOS 8.4.1 Static Cydia APT Repository)

Kho lưu trữ Cydia tĩnh (`iphoneos-arm`) tương thích với iOS 8.4.1, host trực tiếp trên **GitHub Pages** và tự động cập nhật chỉ mục qua **GitHub Actions**.

## Cấu trúc dự án

- `debs/` — Thư mục chứa các file `.deb` (đã kèm `.gitkeep` và `README.md`).
- `Release` — Thông tin metadata của repo cho Cydia / APT.
- `scan_packages.py` — Script Python thuần thay thế `dpkg-scanpackages`, tự trích xuất `control` từ `.deb` và tính `Filename`, `Size`, `MD5sum`, `SHA1`, `SHA256`, sau đó xuất ra `Packages`, `Packages.bz2`, `Packages.gz`.
- `update.sh` — Script chạy trên Linux/macOS/WSL gọi `scan_packages.py`.
- `.github/workflows/build-repo.yml` — Workflow GitHub Actions tự chạy `./update.sh` và commit lại chỉ mục mỗi khi có thay đổi trên nhánh `main`.
- `index.html` — Trang web hiển thị danh sách gói từ `Packages` và nút **Thêm vào Cydia** (tương thích Mobile Safari trên iOS 8.4.1).

## Cách sử dụng

### 1. Thêm tweak `.deb`
1. Đặt các file `.deb` vào thư mục `debs/`.
2. Commit và push lên nhánh `main` — GitHub Actions sẽ tự động tạo/cập nhật `Packages`, `Packages.bz2` và `Packages.gz`.
   - Nếu muốn chạy thủ công trên máy:
     - **Linux / macOS / WSL:** `./update.sh`
     - **Windows (có Python 3):** `python scan_packages.py`

### 2. Bật GitHub Pages
1. Vào repository trên GitHub, mở **Settings** → **Pages**.
2. Ở mục **Build and deployment** → **Source**, chọn **Deploy from a branch**.
3. Chọn nhánh `main` và thư mục `/ (root)`, sau đó nhấn **Save**.
4. Chờ 1–2 phút để GitHub xuất bản trang tại `https://<username>.github.io/<ten-repo>/`.

### 3. Thêm nguồn vào Cydia trên iPad (iOS 8.4.1)
- **Cách 1 (Nhanh):** Mở URL GitHub Pages của bạn bằng Safari trên iPad và nhấn nút **Thêm vào Cydia**.
- **Cách 2 (Thủ công):** Mở **Cydia** → tab **Sources** → **Edit** → **Add**, nhập URL `https://<username>.github.io/<ten-repo>/` và nhấn **Add Source**.
