# Tiếp quản AI Marketing & Sales Company · V2.0

**Máy mới bắt đầu ở đây.** Mục tiêu là khôi phục đúng phiên bản, quyền, người nhận và công việc tiếp theo mà không cần lịch sử trò chuyện. Mở [AGENTS](../AGENTS.md), [quy chế V2.0](AMC-AUTO-DEV-INSTRUCTIONS.md), [prompt đầy đủ](AMC-MASTER-PROMPT-V2.0.md), [sổ hiện hành](AMC-AUTO-DEV-LEDGER.md) và thực hiện theo thứ tự trong quy chế. Không đồng bộ ký ức cá nhân, `.codex/` của máy cũ, `handover/memory`, `handover/logs`, `handover/tmp`, khóa hay môi trường thử đã lưu.

## 1 · Xác minh bản nhận

Phải biết SHA cần nhận từ chủ dự án hoặc biên nhận bàn giao đáng tin cậy. Không dùng chính giá trị vừa đọc ở HEAD làm đáp án. Checkout có thể ở bất kỳ đường dẫn nào. Dùng Git Bash tại gốc checkout.

```bash
git rev-parse --show-toplevel
git status --short --branch
git rev-parse HEAD
git log -3 --oneline
git remote
```

- **Nếu nhận qua GitHub**, đối chiếu đích được phép, URL đọc và ghi, quyền, chính sách nhánh và SHA. Tên từng được xác minh là `datnv41001/ac`. Không mặc định `origin` là GitHub. Có máy dùng thư mục nội bộ làm origin. Chỉ khi được quyền đồng bộ và xác minh main chứa bản cần nhận, dùng clone một nhánh vào thư mục mới hoặc `git pull --ff-only origin main` trên main sạch. Nếu phân kỳ, thiếu quyền, nguồn chưa xác minh hoặc có sửa dở, giữ nguyên và đối chiếu. Không tự đổi remote hay thêm ngoại lệ sở hữu.
- **Nếu nhận gói Git gia tăng**, cần lịch sử cơ sở đã xác minh. Đối chiếu SHA-256 của tệp từ kênh bàn giao trước khi dùng. Xem `git bundle list-heads "$BUNDLE"` và `git bundle verify "$BUNDLE"` trong repo. Chỉ cập nhật main sạch đã được cấp phép, đúng SHA nền và quan hệ tiến thẳng tới SHA bàn giao. Dùng hướng dẫn đi kèm gói trên bản sao riêng. Kiểm lại SHA. Gói gia tăng không tự clone được trên máy trắng.
- **Nếu chỉ có tệp nguồn**, có thể đọc quy chế và sổ. Không tuyên bố đã xác minh Git, lấy khóa, cập nhật main hoặc ghi ra ngoài.
- **Lịch sử nhạy cảm.** Bản chụp trong `handover/` và lịch sử có thể chứa thông tin lab cũ. Không dùng, hiển thị, gửi lại hoặc chạy nội dung đó. Không phát tán bundle toàn lịch sử. Phục hồi theo [hướng dẫn riêng](AMC-AUTO-DEV-BACKUP.md). Nếu không chứng minh được quyền nhận dữ liệu hoặc lịch sử, dừng chuyển giao phần đó.

## 2 · Kiểm tra chỉ đọc

Đặt `PY` thành đường dẫn Python được kiểm tra trên máy nhận. Kiểm tra ban đầu chỉ dùng thư viện chuẩn. Không chạy tệp từ nguồn chưa xác minh.

```bash
REPO="$(git rev-parse --show-toplevel)" || exit 1
cd "$REPO" || exit 1
"$PY" -B -X utf8 scripts/amc_takeover.py --expect "$EXPECTED_SHA"
```

Đọc SHA, nhánh, cây sạch, tình trạng bản prompt, bốn tầng, checkpoint, lịch và giới hạn. Kiểm tra tự động không chứng minh đã đọc, quyền hay chất lượng. Không tự dùng chương trình của máy khác, không đoán `python3` có trên PATH. Để chạy thử cần CPython 3.12.16 và các gói đúng bản ghim. Xác nhận nguồn và quyền trước khi cài. Dùng `W` là vùng điều phối riêng, cố định, đã xác minh của máy nhận, bên ngoài mọi checkout. Cùng một máy và lab dùng một `W`. Giữ nguyên đường dẫn thực tế ở mục 2 sổ trên máy nguồn. Không sao chép đường dẫn ở §22 sang máy mới.

```bash
: "${W:?}" "${PY:?}"
ENVFILE="$W/lab/auto.env"
"$PY" -X utf8 scripts/auto_runtime_lock.py check
"$PY" -X utf8 scripts/auto_lab.py run-status --env-file "$ENVFILE"
"$PY" -X utf8 scripts/auto_lab.py team-status --env-file "$ENVFILE"
```

Không in hay nạp shell từ tệp cấu hình chưa xác minh. Nếu thiếu môi trường, dừng công việc phụ thuộc lab. Người phụ trách thiết lập có quyền hạ tầng phải xác minh Docker, image, cổng loopback, quyền, ngân sách và không có bên dùng chung trước khi khởi tạo lab riêng bằng `auto_lab.py up` và `migrate` dưới khóa thiết lập. Không tự tải model hoặc chạy Compose theo ghi chú cũ. Máy có sẵn lab vẫn cần xác minh danh tính và tình trạng migration. Không chạy thử trên dữ liệu sản xuất.

## 3 · Một lượt đã đủ quyền

Đọc đủ sổ, chọn `ITEM` ở mục 0. Xác nhận không có máy khác cùng giữ quyền ghi. Kiểm tra runtime phải ra `APPROVED`. Với khóa hiện hữu dưới hai giờ, báo đang có lượt khác. Với khóa cũ hoặc dấu vết dang dở, chỉ kiểm tra và báo người phụ trách. Không tự thu hồi. Lệnh dưới là từng bước độc lập cho Git Bash, không chạy cả trang thành một script.

```bash
set +x
: "${ITEM:?}" "${ENVFILE:?}" "${PY:?}"
amc_begin_run() {
  local result
  if ! result=$("$PY" scripts/auto_lab.py run-begin --env-file "$ENVFILE" --item "$ITEM"); then
    case "$result" in
      BUSY*) printf '%s\n' 'đang có lượt khác' ;;
      STALE*) printf '%s\n' 'BLOCKED — khóa cũ cần xác nhận thu hồi' ;;
      *) printf '%s\n' 'Chưa lấy được khóa. Dừng ghi và kiểm tra trạng thái.' ;;
    esac
    return 1
  fi
  result=${result%$'\r'}
  [[ "$result" =~ ^token=[0-9a-f]{16}$ ]] || return 1
  TOKEN=${result#token=}
}
amc_begin_run && printf '%s\n' 'Đã lấy khóa. Kiểm tra lại giờ và mã việc.'
git status --short --branch
git log -5 --oneline
git diff --stat
git diff --cached --stat
```

Nếu chưa lấy được khóa, dừng lượt tại đây. Không ghi tệp hoặc chạy thử. Giữ token riêng trong phiên điều phối. Đối chiếu thời điểm bắt đầu và mã chủ sở hữu trong `run-status`. Lập phiếu và khóa con theo [quy chế](AMC-AUTO-DEV-INSTRUCTIONS.md). Kiểm tra trước và sau theo mục 5 sổ, bao gồm sàn mặc định, test nhắm tới đúng lab và kiểm tra UI khi có. Mỗi log và kết quả thử có đường dẫn riêng. Không tái sử dụng kết quả của cây khác.

```bash
"$PY" -m ruff check app tests migrations scripts
"$PY" scripts/acceptance_matrix.py --check
"$PY" scripts/workflow_matrix.py --check
env -u AMC_TEST_PG "$PY" -X utf8 -m pytest -q -p no:cacheprovider
```

## 4 · Chốt lượt

Đối chiếu từng cổng §15. Ghi sổ, lưu trữ và commit phần được phép, kiểm tra không còn việc ghi dở, trả khóa con. Chỉ chạy các lệnh sau khi đã xác minh cùng khóa, mã việc và giờ bắt đầu. Nếu backup sai hoặc còn việc dở, dừng bước trả khóa, giữ bằng chứng và xử lý ngay. Không in token hoặc tham số chứa token.

```bash
amc_check_close() {
  local head listing
  head=$(git rev-parse HEAD) || return 1
  [[ "$(git branch --show-current)" = main ]] || return 1
  listing=$(git status --porcelain) || return 1
  [[ -z "$listing" ]] || return 1
  listing=$("$PY" scripts/auto_lab.py team-status --env-file "$ENVFILE") || return 1
  [[ "${listing%$'\r'}" = '{}' ]] || return 1
  "$PY" scripts/auto_backup.py --folder "$W/backup" || return 1
  test "$(tr -d '\r\n' < "$W/backup/HEAD.txt")" = "$head" || return 1
  git bundle verify "$W/backup/amc-main.bundle" || return 1
  git bundle list-heads "$W/backup/amc-main.bundle" | grep -Fx "$head refs/heads/main" || return 1
  test "$(git rev-parse HEAD)" = "$head" || return 1
  "$PY" scripts/auto_lab.py run-status --env-file "$ENVFILE" || return 1
}
if ! amc_check_close; then printf '%s\n' 'Chưa đủ điều kiện chốt. Giữ nguyên phiên và khóa, xử lý lỗi trước.'; fi
```

Chỉ khi hàm kiểm thành công, đã đối chiếu đúng khóa và tuổi khóa dưới hai giờ, dùng `printf '%s\n' "$TOKEN" | "$PY" scripts/auto_lab.py run-end --env-file "$ENVFILE" --token-stdin`. Xác nhận thành công rồi `unset TOKEN`. Cách này giữ cùng phép kiểm chủ sở hữu của §40 và tránh ghi giá trị vào danh sách tiến trình. Báo A–G bằng tiếng Việt, ghi đúng SHA cục bộ, từ xa, CI và trạng thái lịch nếu đã xác minh.
