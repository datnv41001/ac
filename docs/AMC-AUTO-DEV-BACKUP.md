# AMC · Sao lưu, phục hồi và dữ liệu ngoài Git

Áp dụng cho vòng phát triển tự động trên máy phát triển. Lịch sử `main`, bundle sao lưu và bằng chứng đang nằm trên một ổ đĩa của một máy; chưa có bản nào ở nơi khác. Gói quyết định cho sao lưu ngoài ổ đĩa là XD-01 trong [`AMC-DECISION-PACKAGES.md`](AMC-DECISION-PACKAGES.md).

**MS147 · V2.0.** Lịch sử có bản chụp `handover/` chứa thông tin lab cũ. Không phát tán bản sao toàn lịch sử. Dùng gói gia tăng đã kiểm tra trên nền có sẵn khi được phép. Không dùng khóa, môi trường, lời gọi hoặc bộ nhớ trong lịch sử. Theo [máy mới](AMC-START-ON-ANOTHER-MACHINE.md). Bảng số liệu bên dưới mô tả mốc cũ.

## Bundle

`scripts/auto_backup.py --folder <thư mục ngoài repo>` tạo `amc-main.bundle` bằng `git bundle create … HEAD main`, kiểm tra bằng `git bundle verify` rồi mới thay bản cũ, và ghi commit vào `HEAD.txt`. Chỉ ghi khi `main` đã chuyển sang commit khác. Bundle chứa lịch sử của `main`; không chứa tệp bị Git bỏ qua và không có gì được đẩy đi đâu.

Quy trình ở mục 5 của [sổ](AMC-AUTO-DEV-LEDGER.md) gọi sao lưu ở bước 10, sau commit cuối của lượt; commit đó gồm cả sổ và lưu trữ. Chủ dự án duyệt thứ tự này ngày 11/12/2026 (đề xuất G-2).

## Phục hồi

```bash
"$PY" scripts/auto_backup.py --folder "$W/tmp/restore-drill" --restore-from "$W/backup/amc-main.bundle"
```

Kết quả đúng: in `restored main at <commit>`; commit đó bằng dòng trong `$W/backup/HEAD.txt`. Thư mục đích phải trống và nằm ngoài repo; xóa bản phục hồi sau khi kiểm. Chạy phép thử này sau mỗi milestone, ở mỗi lần rà 32 lượt và mỗi khi đổi công cụ sao lưu; ghi một dòng vào lưu trữ phần A.

Lỗi đã gặp ngày 11/12/2026: bundle chỉ ghi `refs/heads/main`. Ở nơi tên nhánh mặc định là `master`, `git clone` thường báo "remote HEAD refers to nonexistent ref, unable to checkout" và để lại cây trống dù đối tượng vẫn còn. Từ commit sửa lỗi, bundle ghi cả `HEAD` và lệnh phục hồi dùng `--branch main`. Với bundle tạo trước đó, thêm `--branch main` khi clone. Test `test_backup_tracks_main_and_never_lands_inside_the_repository` tái hiện lỗi này.

## Dữ liệu ngoài bundle

Số đo ngày 11/12/2026 lúc 10:50 trên máy phát triển.

| Dữ liệu | Kích thước | Trong bundle | Tạo lại được không | Cách giữ |
|---|---|---|---|---|
| Lịch sử `main` | bundle 28 MB | Có | Không, nếu mất cả repo lẫn bundle | Bundle sau mỗi commit |
| `evidence\` | 2,9 MB, 56 tệp | Không | Không: là bằng chứng của từng lượt | Giữ nguyên; bản sao ngoài ổ đĩa thuộc XD-01 |
| `logs\` | 0,9 MB, 24 tệp | Không | Không | Giữ nguyên theo tên lượt |
| `lab\auto.env`, `lab\RUN.lock` | 5 KB | Không | Có, bằng `auto_lab.py up`; nhưng đổi bí mật | Không chép ra ngoài máy; không ghi vào log, ảnh, commit |
| PostgreSQL của lab | khoảng 155 MB trong volume ẩn danh của `amc-auto-pg` | Không | Có: `up`, `migrate`, publish; toàn dữ liệu tổng hợp | Kết quả cần giữ phải được ghi ra tệp ở `evidence\` (ID, digest, usage, checkpoint), không chỉ nằm trong database |
| Trọng số `models\workforce.gguf` | 491 400 032 byte | Không, Git bỏ qua | Có, theo digest đã ghim | Tải lại theo digest |
| `tmp\` | 29 MB | Không | Có | Thư mục tạm, bỏ được |

## Giữ gìn và kiểm tra toàn vẹn

- Không xóa `evidence\` và `logs\` tự động. `tmp\` bỏ được.
- Toàn vẹn: `HEAD.txt` bằng commit phục hồi được. Khi có bản sao ngoài ổ đĩa, kèm danh sách SHA-256 của từng tệp và đối chiếu sau khi chép.
- Chỉ lịch sử `main` và các tệp không chứa bí mật mới được phép rời máy. Credential, bằng chứng riêng tư và dữ liệu mật không được đưa lên GitHub.
