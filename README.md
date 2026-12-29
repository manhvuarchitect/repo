# ManhVuArchitect Repo (iOS 8.4.1 Static Cydia APT Repository)

Kho lưu trữ Cydia tĩnh (`iphoneos-arm`) dành cho **iPad mini 1 (iOS 8.4.1)**, host trên **GitHub Pages**:
- **Repo URL:** `https://manhvuarchitect.github.io/repo/`
- **GitHub:** `https://github.com/manhvuarchitect/repo`

## Cấu trúc dự án

- `debs/` — Chứa các file `.deb` (hỗ trợ thư mục con).
- `Release` — Metadata APT và checksum (`MD5Sum`, `SHA1`, `SHA256`) cho các file chỉ mục.
- `CydiaIcon.png` — Icon nguồn Cydia chuẩn `120x120` PNG.
- `.nojekyll` — Tắt Jekyll trên GitHub Pages để phục vụ file tĩnh nguyên vẹn.
- `scan_packages.py` & `update.sh` — Quét đệ quy `debs/`, tạo `Packages` (`Filename: ./debs/...`), nén `Packages.bz2`, `Packages.gz` và cập nhật checksum trong `Release`.
- `.github/workflows/build-repo.yml` — GitHub Actions tự động rebuild chỉ mục mỗi khi push `.deb` mới lên nhánh `main`.
- `index.html` — Trang web hiển thị danh sách gói và nút **Thêm vào Cydia** (tương thích Mobile Safari iOS 8.4.1).

## Cách thêm file `.deb` mới (không lệch hash/index)

### Cách 1: Upload trực tiếp trên GitHub Web
1. Mở `debs/` trên GitHub → **Add file** → **Upload files**.
2. Kéo thả file `.deb` vào và commit thẳng lên nhánh `main`.
3. Chờ **GitHub Actions** (`Build Cydia APT Repository`) chạy xong (~30 giây) để tự động cập nhật `Packages`, `Packages.bz2`, `Packages.gz` và `Release`, sau đó GitHub Pages sẽ tự publish.

### Cách 2: Cập nhật từ WSL (Ubuntu) tại `/tmp/repo_publish`
> **Lưu ý an toàn:** Tuyệt đối không chạy lệnh `git` trong `C:\Users\manh`. Luôn thao tác trong `/tmp/repo_publish`.

```bash
cd /tmp/repo_publish
git pull --ff-only
cp /path/to/new-tweak.deb ./debs/
./update.sh
git add debs/ Packages Packages.bz2 Packages.gz Release
git commit -m "feat(debs): add new tweak"
git push origin main
```

## Kiểm tra phía CDN (từ WSL/Linux)

```bash
REPO="https://manhvuarchitect.github.io/repo"
curl -fsSI "$REPO/Release"
curl -fsSI "$REPO/Packages.bz2"
curl -fsSI "$REPO/CydiaIcon.png"
curl -fsSL "$REPO/Packages.bz2" | bzcat | grep -E "^(Package|Version|Architecture|Filename):"
```

## Chẩn đoán & fix lỗi Cydia hiển thị 0 gói trên iOS 8.4.1

Chạy qua SSH hoặc MobileTerminal trên iPad mini 1:

```bash
# 1. Xem cache APT hiện tại của repo
ls -la /var/lib/apt/lists/*manhvuarchitect*
head -n 30 /var/lib/apt/lists/*manhvuarchitect*Packages 2>/dev/null

# 2. Xóa cache cũ/lỗi và ép apt-get update xem lỗi chi tiết (TLS/SSL/404)
rm -f /var/lib/apt/lists/*manhvuarchitect*
rm -f /var/lib/apt/lists/partial/*manhvuarchitect*
apt-get update
```

- **Nếu `apt-get update` báo lỗi SSL/TLS (`certificate problem` hoặc `gnutls_handshake`):**
  iOS 8.4.1 thiếu chứng chỉ gốc mới (ISRG Root X1) hoặc TLS cipher hiện đại của GitHub Pages. Cần cài/cập nhật `ca-certificates` (hoặc cài chứng chỉ gốc ISRG Root X1 vào iOS Profile) rồi chạy lại `apt-get update`.
- **Nếu `Packages` trên CDN vừa cập nhật nhưng iPad vẫn thấy 0 gói:**
  GitHub Pages CDN cache tối đa 10 phút (`Cache-Control: max-age=600`). Chờ vài phút rồi kéo Refresh lại trong Cydia.

### Cài đặt dự phòng trực tiếp trên iPad (không qua Cydia UI)

```bash
curl -kL "https://manhvuarchitect.github.io/repo/debs/youtube-troubadour-1.3.deb" -o /tmp/tweak.deb
dpkg -i /tmp/tweak.deb
apt-get -f install -y
uicache
killall -9 SpringBoard
```
