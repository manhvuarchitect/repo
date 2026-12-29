# Thư mục `debs/`

Đặt tất cả các file `.deb` (tweak, theme, package dành cho kiến trúc `iphoneos-arm` / iOS 8.4.1) vào thư mục này.

## Cách sử dụng

1. Sao chép file `.deb` vào `debs/` (có thể đặt trực tiếp hoặc chia vào thư mục con, ví dụ `debs/tweaks/example.deb`).
2. Cập nhật chỉ mục APT:
   - **Trên GitHub:** Chỉ cần commit và push lên nhánh `main`, GitHub Actions sẽ tự động quét `debs/` và cập nhật `Packages`, `Packages.bz2`, `Packages.gz`.
   - **Trên máy cá nhân (Linux/macOS/WSL):** Chạy `./update.sh`.
   - **Trên Windows (có cài Python 3):** Chạy `python scan_packages.py`.
