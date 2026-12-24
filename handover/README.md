# AMC — gói bàn giao, chụp ngày 24/12/2026

## English abstract

This folder is a snapshot of everything that belongs to the **AI Marketing Company (AMC)** project and lived *outside* the Git repository: development evidence, the logs of every scheduled run, the tools written for each run, the environment file of the local lab, the backup tools and the agent's memory notes about AMC. It is published on `main` at the request of the Product Owner, so that anyone who clones the repository can also read **how the code was produced and verified**.

- Nothing in `handover/` is application code. No file here is imported by the product, collected by pytest (`testpaths = ["tests"]`) or linted by CI (`app tests migrations scripts`).
- The folder **contains secrets of a local development lab**: database passwords, signing keys of that lab, lock tokens of runs that ended long ago, test JWTs. They are published on purpose, by the decision of the Product Owner. Every one of them belongs to a service bound to `127.0.0.1` on one developer's machine. The package holds no GitHub token, no cloud or API key, no private key, no customer data and no login of any server. Do not reuse any of these values.
- Every file is listed with its SHA-256 in `MANIFEST-sha256.txt`; `MANIFEST.md` gives the counts and the list of what was left out.
- The code tree the package describes is `main` at commit `e66727c`. The handover commits add files under `handover/` only.

## 1. Gói này là gì

Dự án AMC được phát triển bởi một vòng tự động: một lịch chạy mỗi 15 phút gửi cùng một lời gọi (bản sao của lời gọi nằm trong repo: `docs/AMC-AUTO-DEV-INSTRUCTIONS.md`); mỗi lượt lấy khóa, làm **một** việc của một hạng mục, chứng minh bằng phép thử và đột biến, ghi vào sổ `docs/AMC-AUTO-DEV-LEDGER.md`, commit rồi nhả khóa. Mã, phép thử và sổ nằm trong repo từ trước. Phần còn lại — bằng chứng, log, công cụ của từng lượt, tệp môi trường của lab — tới nay chỉ nằm ngoài repo, trên máy của chủ dự án. Gói này chụp nguyên trạng phần đó tại thời điểm 24/12/2026.

Lịch 15 phút và cách nó gửi lời gọi **không** nằm trong gói: đó là cấu hình của trình tác tử trên máy của chủ dự án.

## 2. Đọc từ đâu

1. `README.md`, `AGENTS.md`, `HANDOFF.md` ở gốc repo: dự án là gì, làm việc trên nhánh nào, cách khởi động.
2. `docs/KNOWLEDGE_MAP.md` và `docs/IMPLEMENTATION_STATUS.md`: bản đồ tài liệu và mức triển khai.
3. `docs/AMC-AUTO-DEV-LEDGER.md` (sổ phát triển tự động): mục 0 trạng thái hiện tại; mục 5 quy trình mỗi lượt (khóa, fingerprint, lab); mục 7 hạng mục; mục 8 phiếu của hạng mục đang làm; mục 10 việc thuộc chủ dự án; mục 13 lưu trữ. Lịch sử các lượt đã đóng: `docs/AMC-AUTO-DEV-ARCHIVE.md`. Bài học: `docs/AMC-AUTO-DEV-LESSONS.md`.
4. `handover/tmp/r133m-state.txt`: ghi chú liên tục của phiên bàn giao — việc đã làm và việc còn nợ của lượt 133.
5. `handover/memory/`: ghi nhớ lâu dài của tác tử về AMC (những điều không suy ra được từ mã và từ lịch sử Git).
6. Bằng chứng của một hạng mục: `handover/evidence/<nhãn hạng mục>/` và `handover/logs/<nhãn>-…` (mục 4).

## 3. Bố cục

| Thư mục | Nguồn trên máy của chủ dự án | Nội dung |
|---|---|---|
| `handover/evidence/` | `$W/evidence/` | Bằng chứng theo hạng mục (`AD-01` … `AD-61`, `M1`, `M3`, `browser*`, `lab-check`, `db-readback.json`): kết quả phép thử, ảnh chụp màn hình, báo cáo nguyên văn của các tác tử, mã băm của các tệp bằng chứng. |
| `handover/logs/` | `$W/logs/` | Log của từng lượt theo nhãn (ví dụ `AD-61c-…`), `run-tally.log` (đếm lượt), và các thư mục `memory-before-rNN/` — ảnh chụp ghi nhớ trước khi sửa, ở đây chỉ giữ các ghi nhớ về AMC. |
| `handover/tmp/` | `$W/tmp/` | Công cụ của từng lượt (`r132.py`, `r132_*.sh`, `r132m_*.py` …), thư viện đóng sổ dùng chung (`run_close.py`, `r72_guard.py`, `code_mutate.py`, `code_mutate_pg.py`), kết quả diễn tập (`r132m-*-reh-*.out`, `r132-red-*.log`) và các thư mục nhỏ (ảnh chụp trình duyệt, bản nháp, bản giải nén). |
| `handover/lab/auto.env` | `$W/lab/auto.env` | Tệp môi trường của lab. **Có bí mật** (mục 5). |
| `handover/backup/` | `$W/backup/` | `HEAD.txt` và các công cụ sao lưu trong `backup/tools/`. Không có bundle git. |
| `handover/memory/` | thư mục ghi nhớ của trình tác tử | Ghi nhớ về AMC: `amc-run-NNN-closed.md` (mỗi lượt đã chốt một tệp), các ghi nhớ về dự án, `feedback/amc-*.md` (bài học về cách làm việc) và năm bài học chung. |
| `handover/MANIFEST.md`, `handover/MANIFEST-sha256.txt` | — | Danh mục và mã băm SHA-256 của mọi tệp. |

`$W` là `C:/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01` trên máy của chủ dự án; repo làm việc là `$W/main`. Trong các công cụ và tài liệu của gói, đường dẫn `$W/evidence|logs|tmp|lab|backup/...` tương ứng với `handover/evidence|logs|tmp|lab|backup/...`.

`.gitattributes` trong thư mục này tắt mọi chuyển đổi cuối dòng: mỗi tệp được giữ nguyên từng byte như trên máy gốc, nên `MANIFEST-sha256.txt` kiểm được trên mọi hệ điều hành.

## 4. Bằng chứng của một lượt đọc thế nào

Lấy lượt 132 (nhãn `AD-61c`, phần hai của hạng mục `AD-61`) làm ví dụ. Thứ tự diễn ra của một lượt:

| Bước | Tệp |
|---|---|
| Nhận khóa | `logs/AD-61c-run-begin.out`, `logs/AD-61c-lock.txt` (token đã che) |
| Phép thử của hạng mục | `logs/AD-61c-sqlite-1.log` (SQLite), `logs/AD-61c-lab-1.log` (lab PostgreSQL), `logs/AD-61c-mut-lab-1.log` (đột biến) |
| Bộ mặc định trên cây sạch | `logs/AD-61c-default-1.log` — dòng kết luận có dạng «N passed, M skipped, K subtests passed» |
| Fingerprint của phần mã chạy thời gian thực | `logs/AD-61c-fpcheck-head.out`, `logs/AD-61c-fp-committed.out` |
| Ghi sổ | `logs/AD-61c-write.out`; diễn tập trước khi ghi: `logs/AD-61c-dry-1.out`; kiểm hình dạng tài liệu và kiểm trùng: `logs/AD-61c-docshape.out`, `logs/AD-61c-dupecheck.log` |
| Sao lưu, nhả khóa | `logs/AD-61c-backup.log`, `logs/AD-61c-release.log` |
| Những gì được lưu làm bằng chứng của hạng mục | `evidence/AD-61/`: `closing-facts-132.json` (các sự số do công cụ đo), `agent-132-read.txt` (báo cáo của tác tử đọc), `default-132.log`, `dry-runs-132.log`, `mutation-132.log`, `token-scan-132.txt`, `hashes-132.txt`, `tools-132-sha256.txt`, `release-132.log` … |
| Công cụ của lượt và kết quả diễn tập | `tmp/r132.py` (công cụ đóng sổ), `tmp/r132_*.sh`, `tmp/r132_messages.py`, `tmp/r132_matrix.py`, `tmp/r132_evidence.py`; kết quả diễn tập `tmp/r132m-*-reh-*.out`; các đường phải từ chối `tmp/r132-red-*.log` |

Quy ước đặt tên: `r< số lượt>` là công cụ chính của lượt đó; `r< số lượt>m` là công cụ của phiên chính (diễn tập, kiểm tra, sửa); nhãn `AD-<số><chữ>` chỉ hạng mục và phần của hạng mục.

Những gì một lượt **chưa** làm xong thì không có trong sổ nhưng vẫn có trong gói — xem mục 6.

## 5. Giá trị nhạy cảm có trong gói

Theo quyết định của chủ dự án, gói giữ nguyên các bí mật của lab cục bộ để người đọc tái lập được đúng môi trường. Kiểm bằng công cụ trên toàn bộ gói (xem bảng trong `MANIFEST.md`):

| Lớp | Ở đâu | Bảo vệ cái gì |
|---|---|---|
| `POSTGRES_PASSWORD`, `AMC_RUNTIME_PASSWORD`, `JWT_SECRET`, `AMC_DB_PROOF_KEY`, `AMC_SESSION_GENERATION`, `AMC_QUOTA_KEY`, `DATABASE_URL`, `AMC_MIGRATION_DSN`, `PG_PORT` | `lab/auto.env` | Cơ sở dữ liệu PostgreSQL của lab (một container Docker trên `127.0.0.1`), phiên đăng nhập của lab, chữ ký bằng chứng và hạn ngạch của lab. |
| DSN có mật khẩu `postgresql+psycopg://…@127.0.0.1:…` | 57 chỗ: 4 trong `evidence/`, 14 trong `logs/`, 39 trong `tmp/` | Cùng cơ sở dữ liệu lab đó (các bản sao trong log và công cụ của các lượt cũ). |
| `token=…` | 130 chỗ: 127 tệp `logs/*-run-begin.out` của các lượt đã kết thúc và 3 chỗ trong `tmp/` | Khóa của từng lượt. Mỗi token chỉ có nghĩa với chính lượt đó; mọi lượt đều đã nhả khóa. |
| `Bearer eyJ…` | 22 chỗ: 21 trong `logs/`, 1 trong `tmp/` | JWT do `JWT_SECRET` của lab ký, của các phép thử cũ. |
| Một giá trị khóa 64 ký tự | `logs/AD-56d-webhooks2-lab.log` | Một khóa của lab in ra trong một log thử nghiệm. |

Các DSN `postgresql://…@db.invalid` còn lại là dữ liệu thử tổng hợp trong các phép thử.

Không có trong gói: token GitHub, khóa của dịch vụ đám mây hay API, khóa riêng, dữ liệu khách hàng thật, thông tin đăng nhập của máy chủ nào.

Những giá trị này không mở được gì ngoài máy gốc. Nếu dựng lại lab trên máy khác, hãy sinh giá trị mới (mục 7).

## 6. Trạng thái tại thời điểm chụp

- Lượt định kỳ chốt gần nhất: **lượt 132**, đóng lúc 20:59:47 ngày 18/12/2026; commit ghi sổ `a8eaa79`. Sổ phản ánh đúng tới đây.
- Sau đó, **phép thử của phần ba hạng mục `AD-61`** đã được chứng minh và đưa lên `main` ở commit `e66727c` (một tệp `tests/test_error_response_hygiene.py`, +74/−3; phép thử `test_failed_request_on_a_module_route_returns_one_generic_body_and_leaves_no_row` với 16 biến thể: bốn module `billing`, `commercial`, `influence`, `support` × hai loại lỗi `service`, `database` × hai cơ sở dữ liệu).
- Đo trên cây `e66727c` ngày 24/12/2026:

| Phép đo | Kết quả | Tệp |
|---|---|---|
| Bộ mặc định (SQLite) | 1345 phép thử thu thập; 811 đạt, 534 bỏ qua, 0 lỗi, 43 subtest đạt | `logs/handover-20261224-default-1.log` |
| Phép thử phần ba, nhánh SQLite | 8 đạt, 8 bỏ qua (các biến thể PostgreSQL cần lab) | `logs/handover-20261224-sqlite-1.log` |
| Phép thử phần ba, nhánh lab | 16 đạt | `logs/handover-20261224-lab-1.log` |
| Đột biến của phép thử phần ba (đo ngày 18/12/2026) | 3 trên 3 đột biến bị bắt, 2 trên 2 đối chứng xanh | `tmp/r133m-mut-prelock-2.log` |
| Fingerprint phần mã chạy thời gian thực | `APPROVED` | `scripts/auto_runtime_lock.py check` |

- **Chưa làm**: phần ghi sổ của lượt 133 (phiếu `AD-61` ở mục 8, dòng ma trận, các dòng sàn, checkpoint). Sổ chưa nhắc tới `e66727c`. Đây không phải lỗi của cây mã; lượt 133 sẽ ghi sổ. Chi tiết việc còn nợ: `tmp/r133m-state.txt`.

## 7. Chạy lại trên máy khác

- Cách cài và khởi động: `docs/AMC-START-ON-ANOTHER-MACHINE.md`, `HANDOFF.md`, `README.md` ở gốc repo. Quy trình lab (khóa, fingerprint, migrate): mục 5 của sổ.
- Giá trị trong `lab/auto.env` chỉ để đọc và đối chiếu. Khi dựng lab mới, sinh giá trị mới theo `HANDOFF.md`; đừng dùng lại giá trị đã công bố.
- Gói này chiếm khoảng 470 MB. Nếu chỉ cần mã, lấy bản clone bỏ thư mục `handover/` (đã thử: 0 tệp dưới `handover/` trên đĩa, mọi tệp khác có đủ; mẫu `!/handover/**` chọn vậy vì Git Bash trên Windows đổi đối số dạng `!/handover/` thành đường dẫn Windows):

```bash
git clone --filter=blob:none --no-checkout https://github.com/datnv41001/ac.git ac
cd ac
git sparse-checkout init --no-cone
git sparse-checkout set '/*' '!/handover/**'
git checkout main
```

- Kiểm toàn vẹn của gói:

```bash
cd handover
sha256sum --quiet -c MANIFEST-sha256.txt
```

## 8. Những gì không có trong gói

- Ghi nhớ và tệp về **các dự án khác** của chủ dự án và về **máy chủ** của chủ dự án: không thuộc AMC, giữ riêng trên máy gốc. Quy tắc loại bỏ theo cả tên tệp lẫn nội dung.
- 315 bản clone của repo và 56 workspace diễn tập dưới `$W/tmp`: đều là bản sao của lịch sử và của bằng chứng đã có trong gói.
- Bundle git `amc-main.bundle`: lịch sử đã có trên GitHub.
- Bảy ảnh chụp trang web của bên thứ ba (`.html`), thư mục nhớ đệm, cơ sở dữ liệu nhị phân (`.db`, `.sqlite`), các tệp `.pyc`.
- Kịch bản dựng gói và các tệp làm việc của phiên bàn giao: kịch bản phải liệt kê đúng những tên cần loại bỏ nên không công bố.

Số liệu của từng loại: `MANIFEST.md`.
