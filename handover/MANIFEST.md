# Danh mục gói bàn giao

Chụp ngày 24/12/2026 lúc 15:08. Cây mã mà gói mô tả: `main` tại `e66727c`. Mọi số liệu dưới đây do công cụ đếm trên chính các tệp của gói, trên tệp nhật ký của lần dựng và trên tệp nhật ký của lần kiểm tra; không có số nào gõ tay.

## 1. Số liệu tổng

| Vùng | Tệp | MB |
|---|---:|---:|
| thư mục gốc — README và `.gitattributes` | 2 | 0.0 |
| `backup/` — công cụ sao lưu | 7 | 0.0 |
| `evidence/` — bằng chứng theo hạng mục | 4671 | 138.1 |
| `lab/` — tệp môi trường của lab | 1 | 0.0 |
| `logs/` — log của các lượt | 4735 | 81.9 |
| `memory/` — ghi nhớ về AMC | 48 | 0.7 |
| `tmp/` — công cụ và kết quả của các lượt | 9339 | 248.6 |
| **Cộng** (chưa kể `MANIFEST-sha256.txt`) | **18803** | **469.4** |

## 2. Chi tiết theo vùng

- `evidence/`: 33 thư mục con (`AD-01`, `AD-02`, `AD-03`, `AD-04`, `AD-05`, `AD-06`, `AD-07`, `AD-08`, `AD-09`, `AD-19`, `AD-25`, `AD-33`, `AD-34`, `AD-35`, `AD-36`, `AD-46`, `AD-47`, `AD-48`, `AD-54`, `AD-55`, `AD-56`, `AD-57`, `AD-58`, `AD-59`, `AD-60`, `AD-61`, `M1`, `M3`, `browser`, `browser-run1-incomplete`, `browser-run2-incomplete`, `browser-run3`, `lab-check`), trong đó 26 thư mục mang tên hạng mục `AD-…`; 2537 tệp ảnh `.png` trong cả gói.
- `logs/`: 3478 tệp ở gốc; 84 thư mục `memory-before-rNN/` (từ `memory-before-r38` tới `memory-before-r121`), mỗi thư mục chỉ giữ các ghi nhớ về AMC.
- `tmp/`: 6553 tệp ở gốc (công cụ `rNNN…`, kết quả, nhật ký diễn tập) và 89 thư mục con giữ 2786 tệp (ảnh chụp trình duyệt, bản nháp, bản giải nén).
- `memory/`: 18 ghi nhớ `amc-*.md` ở gốc, 25 bài học trong `feedback/`, 5 bài học chung (check-existing-tools-before-writing.md, derive-counters-and-silent-checks.md, mutation-specs-compile-and-keep-logs.md, verify-controls-positive-side.md, verify-pre-compaction-anchors-before-closing.md).
- `backup/`: 7 tệp — `HEAD.txt` và các công cụ trong `tools/`.

## 3. Những gì bị loại khỏi gói, theo lý do

| Lý do | Số mục bị loại |
|---|---:|
| bundle git `amc-main.bundle` (lịch sử đã có trên GitHub) | 1 (1 tệp) |
| ảnh chụp trang web của bên thứ ba (`.html`) | 7 (7 tệp) |
| log nêu tên một dự án khác hoặc một máy chủ | 24 (24 tệp) |
| trong `logs/memory-before-rNN/`: ghi nhớ không phải về AMC | 258 (258 tệp) |
| log của chính phiên bàn giao (thêm vào sau khi đo xong) | 1 (1 tệp) |
| một bài học chung có nguồn gốc ở một dự án khác | 1 (1 tệp) |
| ghi nhớ về dự án khác, về máy chủ, và tệp mục lục ghi nhớ | 7 (7 tệp) |
| tệp trong các thư mục con của `tmp/` nêu tên dự án khác hoặc máy chủ | 66 (66 tệp) |
| thư mục nhớ đệm | 1 (thư mục) |
| bản clone của repo dưới `tmp/` | 315 (thư mục) |
| tệp ở gốc `tmp/` nêu tên một dự án khác hoặc một máy chủ | 39 (39 tệp) |
| workspace diễn tập dưới `tmp/` | 56 (thư mục) |
| tệp làm việc và kịch bản của phiên dựng gói | 10 (10 tệp) |

Ghi chú của lần dựng: `files left out because they name another project or a server: 130; by area: logs: 24, memory: 1, tmp: 105` (một tệp có thể bị loại vì hai lý do).

## 4. Lớp giá trị nhạy cảm có trong gói

Đo bằng biểu thức chính quy trên mọi tệp văn bản của gói; giá trị không bao giờ được in ra. «Số giá trị» là số giá trị khác nhau, «số chỗ» là số lần xuất hiện.

| Lớp | Hình dạng (chỉ siêu dữ liệu) | Số giá trị | Số chỗ | Theo vùng | Ví dụ |
|---|---|---:|---:|---|---|
| JWT thử nghiệm (`Bearer …`) | `len=212` | 22 | 22 | logs: 21, tmp: 1 | `logs/AD-05aa-postgres-v1-vacuous-control.log` |
| token khóa (`token=…`) | `len=22` | 130 | 130 | logs: 127, tmp: 3 | `logs/AD-04-run-begin.out` |
| giá trị gán cho một biến tên `secret`/`key` | `len=64` | 1 | 1 | logs: 1 | `logs/AD-56d-webhooks2-lab.log` |
| DSN có mật khẩu | `postgresql+psycopg://127.0.0.1:51500 pw_len=3` | 1 | 47 | evidence: 4, logs: 4, tmp: 39 | `evidence/AD-61/mutation-131.log` |
| DSN có mật khẩu | `postgresql+psycopg://127.0.0.1:51500 pw_len=64` | 1 | 1 | lab: 1 | `lab/auto.env` |
| DSN có mật khẩu | `postgresql+psycopg://127.0.0.1:59454 pw_len=3` | 1 | 10 | logs: 10 | `logs/AD-09a-lab-1.log` |
| DSN có mật khẩu | `postgresql://127.0.0.1:$port pw_len=18` | 1 | 3 | tmp: 3 | `tmp/r133m-push-secretscan.out` |
| DSN có mật khẩu | `postgresql://127.0.0.1:51500 pw_len=64` | 1 | 1 | lab: 1 | `lab/auto.env` |
| DSN có mật khẩu | `postgresql://127.0.0.1:5432 pw_len=10` | 1 | 1 | tmp: 1 | `tmp/r133m-push-secretscan.out` |
| DSN có mật khẩu | `postgresql://db:5432 pw_len=20` | 1 | 1 | tmp: 1 | `tmp/r133m-push-secretscan.out` |
| giá trị tổng hợp hoặc biến của phép thử | `postgresql://127.0.0.1:5433 pw_len=17` | 1 | 3 | tmp: 3 | `tmp/r131m_post_rehearse.sh` |
| giá trị tổng hợp hoặc biến của phép thử | `postgresql://db.invalid pw_len=26` | 1 | 2 | tmp: 2 | `tmp/r133m-push-secretscan.out` |
| giá trị tổng hợp hoặc biến của phép thử | `postgresql://db.invalid pw_len=51` | 1 | 109 | logs: 13, tmp: 96 | `logs/AD-05-mutation-red.log` |

Không có: khoá riêng, token GitHub, khoá của dịch vụ đám mây hay API (ba biểu thức riêng: không chỗ nào khớp).

## 5. Mã băm

`MANIFEST-sha256.txt` liệt kê mọi tệp của gói, trừ chính nó, theo định dạng của `sha256sum`:

```
cd handover
sha256sum --quiet -c MANIFEST-sha256.txt
```

