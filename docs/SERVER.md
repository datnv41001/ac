# Chạy AMC lần đầu trên máy chủ riêng

Dùng cho **phát triển với dữ liệu giả lập**. API chỉ mở tại `127.0.0.1:8000`. PostgreSQL nằm trong mạng Docker. Worker AI và model tắt. Không mở cổng ra Internet, đưa dữ liệu khách hàng vào hay dùng bản này cho production. Xem [trạng thái giấy phép](../LICENSE-STATUS.md) và [các điều kiện phát hành](https://github.com/datnv41001/ac/blob/main/docs/SECURITY_AND_GA_BLOCKERS.md).

## 1. Chuẩn bị

- Cần Python 3.12 trên máy chủ, Docker Engine chạy Linux containers, Docker Compose v2, quyền dùng Docker và mạng để tải ảnh, gói Python. Dùng Docker context cục bộ, builder mặc định và terminal riêng tư. Cổng 8000 phải trống. Nếu máy dùng lệnh `python3` hoặc `py -3.12`, thay `python` ở các lệnh trên máy chủ.
- **ZIP máy chủ**. So SHA-256 của ZIP với giá trị nhận qua kênh tin cậy. Giải nén vào thư mục riêng mới, giữ cả `.dockerignore` và `.env.example`. Không chép đè bản đang dùng.
- **Hoặc Git**. Nếu có quyền truy cập [kho mã](https://github.com/datnv41001/ac), có thể lấy một phiên bản gần nhất bằng hai lệnh dưới. Đối chiếu commit với SHA được bàn giao trước khi chạy.

```sh
git clone --depth 1 --branch main https://github.com/datnv41001/ac.git ac
git -C ac rev-parse HEAD
```

Mở terminal tại thư mục chứa `compose.yaml` của bản đã chọn. Chỉ dùng một bản cài cho project Docker `amc-local`. Nếu đã có dữ liệu AMC trên máy, kể cả dưới tên project khác, dừng tại đây và xác định đúng phiên bản, bản sao lưu cùng bộ khóa gốc.

## 2. Cài mới một lần

```sh
python scripts/start_server.py
```

Lệnh tạo `.env` bằng `scripts/init_env.py` khi thiếu, dựng ảnh và chạy lần lượt `db`, `migrate`, `api`. Giữ nguyên `.env` trong thư mục riêng, giới hạn quyền đọc và sao lưu an toàn bộ khóa tương ứng với từng bản sao PostgreSQL. Không gửi lại thư mục đã chạy cho người khác.

Khi kiểm tra thành công, mở [AMC](http://127.0.0.1:8000/) trên máy chủ. Nếu dùng máy chủ từ xa qua SSH đã được cấp quyền, chạy lệnh sau trên máy cá nhân, thay `user@server` bằng tài khoản và máy chủ thực tế. Giữ phiên SSH mở rồi dùng cùng địa chỉ AMC trên trình duyệt cá nhân.

```sh
ssh -N -L 127.0.0.1:8000:127.0.0.1:8000 user@server
```

## 3. Đăng nhập thử

Chọn **Tạo tài khoản** với một địa chỉ giả lập mới, ví dụ `owner@example.com`, mật khẩu riêng từ 12 ký tự rồi đăng nhập. Mã xác minh nằm trong hộp thư phát triển trên máy chủ. Chỉ người vận hành được phép đọc mã trong terminal riêng không ghi hình. Thay địa chỉ cuối lệnh bằng email vừa đăng ký.

```sh
docker compose -p amc-local -f compose.yaml exec api python -c "import hashlib,os,sys; from pathlib import Path; d=Path(os.environ['AMC_DEV_MAILBOX_DIR'])/hashlib.sha256(sys.argv[1].strip().lower().encode()).hexdigest(); print(max(d.glob('*.txt'),key=lambda p:p.stat().st_mtime_ns).read_text())" owner@example.com
```

Dán mã vào **Xác minh email**, sau đó tạo không gian làm việc thử. Mã mới nhất dùng một lần trong 20 phút. Nếu hết hạn, chọn **Gửi mã mới** và đọc lại. Không chia sẻ mã, khóa, log thô hay nội dung hộp thư.

## 4. Kiểm tra và khởi động lại

```sh
python scripts/start_server.py --status
docker compose -p amc-local -f compose.yaml ps -a
```

Cần `db` và `api` ở trạng thái `healthy`. `migrate` kết thúc với mã 0 là bình thường. Kiểm tra HTTP `/api/health` chỉ xác nhận dịch vụ phản hồi trong môi trường phát triển. Kiểm tra thêm việc đăng nhập và mở lại workspace.

Để dừng rồi mở lại các container đã cài thành công, chạy lần lượt các lệnh dưới đây. Chờ PostgreSQL sẵn sàng trước khi mở API.

```sh
docker compose -p amc-local -f compose.yaml stop api db
docker compose -p amc-local -f compose.yaml start db
docker compose -p amc-local -f compose.yaml start api
python scripts/start_server.py --status
```

## 5. Xử lý lỗi và quay lui

- **Lỗi trước khi dựng ảnh**. Kiểm tra Docker đang chạy, quyền truy cập, cổng 8000 và tệp ẩn. Trên Linux, kiểm tra chủ sở hữu và chỉ cho phép người vận hành đọc, ghi .env (quyền 600). Nếu thiếu khóa của dữ liệu cũ, khôi phục đúng `.env` gốc. Không tạo khóa thay thế.
- **Lỗi tải ảnh, migration hoặc API**. Kiểm tra mạng, dung lượng và trạng thái từng container bằng `ps -a`. Nếu vừa khởi động, chờ rồi chạy `--status` lại. Nếu `migrate` thất bại, dừng API và kiểm tra riêng lỗi migration trước khi tiếp tục. Không chạy lại cài mới trên volume đã tạo.
- **Cần thêm chi tiết trong log PostgreSQL**. Mặc định log chỉ ghi tên lỗi, tên bảng và tên ràng buộc. Nội dung dòng dữ liệu và câu lệnh bị lược bỏ vì có thể chứa dữ liệu khách hàng hoặc mật khẩu. Một số lỗi sai kiểu dữ liệu vẫn ghi giá trị gây lỗi ngay trong tên lỗi, nên vẫn không chia sẻ log thô. Khi buộc phải chẩn đoán, bật chi tiết cho riêng cơ sở dữ liệu `amc`, khởi động lại `api` để mở kết nối mới rồi lặp lại thao tác lỗi:

  ```sh
  docker compose -p amc-local -f compose.yaml exec db psql -U amc -d amc -c "ALTER DATABASE amc SET log_error_verbosity = 'default'" -c "ALTER DATABASE amc SET log_min_error_statement = 'error'"
  docker compose -p amc-local -f compose.yaml restart api
  ```

  Xem xong phải tắt ngay. Lệnh tắt không xóa phần log đã ghi, nên coi phần log đó là dữ liệu khách hàng:

  ```sh
  docker compose -p amc-local -f compose.yaml exec db psql -U amc -d amc -c "ALTER DATABASE amc RESET log_error_verbosity" -c "ALTER DATABASE amc RESET log_min_error_statement"
  docker compose -p amc-local -f compose.yaml restart api
  ```

- **Quay lui**. Dừng dịch vụ, giữ nguyên `amc-local_postgres_data` và `amc-local_dev_mailbox`. Không dùng `down -v` hoặc xóa volume. Khi cần về phiên bản cũ, khôi phục bản sao lưu đã kiểm chứng cùng khóa và mã nguồn tương ứng trong môi trường cô lập. Chỉ chuyển lại sau khi đối soát dữ liệu phát sinh và thử đăng nhập. Nếu chưa có bản sao phù hợp, giữ nguyên hiện trạng để điều tra.

## 6. Nâng từ lược đồ 26 lên 27

Lần nâng này **phải ngừng dịch vụ**. Không có thứ tự nào để hai bản cùng khởi động trên một cơ sở dữ liệu. Nếu project Docker đang dùng không tên `amc-local`, thay tên đó trong các lệnh dưới.

| Mã | Lược đồ nhận được | Khi gặp lược đồ kia |
| --- | --- | --- |
| Bản cũ (lược đồ 26) | 25 hoặc 26 | Không khởi động trên 27. Lệnh migration cũ cũng từ chối 27. |
| Bản mới (lược đồ 27) | 27 | Không khởi động trên 26. |

Migration không tự ngắt API cũ đang chạy. API đó vẫn ghi được trên lược đồ 27 nhưng không ghi kế hoạch chiến dịch vào bản chia sẻ cho khách, và không khởi động lại được. Vì vậy phải dừng bản cũ trước.

### Thứ tự nâng

1. **Ngừng nhận việc.** Báo người dùng, đóng đường truy cập. Chờ việc AI đang chạy kết thúc.
2. **Dừng bản cũ.** Dừng bộ điều phối và worker trước, API sau. Nếu dùng nhóm worker riêng, xem [POOL-RUNBOOK](POOL-RUNBOOK.md). Lệnh đếm kết nối phải trả về 0.

   ```sh
   docker compose -p amc-local -f compose.yaml --profile workforce stop worker
   docker compose -p amc-local -f compose.yaml stop api
   docker compose -p amc-local -f compose.yaml exec db psql -U amc -d amc -Atc "SELECT count(*) FROM pg_stat_activity WHERE datname='amc' AND usename<>'amc'"
   ```

3. **Sao lưu.** Làm sau khi dừng để không mất thay đổi cuối. Ghi lại commit đang dùng. Cất bản sao cùng `.env` của nó ở nơi an toàn.

   ```sh
   docker compose -p amc-local -f compose.yaml exec db pg_dump -U amc -Fc -f /tmp/amc-v26.dump amc
   docker compose -p amc-local -f compose.yaml cp db:/tmp/amc-v26.dump amc-v26.dump
   ```

4. **Chạy migration** bằng mã mới, giữ nguyên `.env`. Dòng cuối phải là `AMC schema version 27 ready`. Nếu lỗi, toàn bộ thay đổi được hoàn lại và lược đồ vẫn là 26. Khi đó giữ API dừng và tìm nguyên nhân.

   ```sh
   docker compose -p amc-local -f compose.yaml build migrate api worker
   docker compose -p amc-local -f compose.yaml run --rm migrate
   ```

5. **Kiểm bản mới khi chưa mở cho người dùng.** Cả `db` và `api` phải `healthy`. Đăng nhập và mở lại một bản đã chia sẻ trước khi nâng.

   ```sh
   docker compose -p amc-local -f compose.yaml up -d api
   python scripts/start_server.py --status
   ```

6. **Mở lại.** Khởi động worker, rồi mở đường truy cập.

### Đường lùi

Không sửa tay số lược đồ. Đường lùi là bản sao lưu ở bước 3 cùng mã cũ và `.env` cũ. Mọi thay đổi sau bước 3 không có trong bản sao, nên quyết định lùi trước khi mở lại cho người dùng.

1. Dừng worker và API mới.
2. Giữ cơ sở dữ liệu 27 dưới tên khác, rồi khôi phục bản sao vào cơ sở dữ liệu mới.

   ```sh
   docker compose -p amc-local -f compose.yaml exec db psql -U amc -d postgres -c "ALTER DATABASE amc RENAME TO amc_v27"
   docker compose -p amc-local -f compose.yaml exec db createdb -U amc -T template0 amc
   docker compose -p amc-local -f compose.yaml exec db pg_restore -U amc --single-transaction --exit-on-error -d amc /tmp/amc-v26.dump
   ```

3. Trở lại commit cũ và dựng lại ảnh `migrate` và `api`. Đặt `AMC_SESSION_GENERATION` mới trong `.env` (64 ký tự hex ngẫu nhiên), rồi chạy lệnh dưới. Mọi người phải đăng nhập lại; quyền đã thu hồi sau bản sao cần được thu hồi lại.

   ```sh
   docker compose -p amc-local -f compose.yaml run --rm migrate python migrations/apply.py --identity-operation restore-fence
   ```

4. Khởi động API cũ bằng `docker compose -p amc-local -f compose.yaml up -d api`, kiểm đăng nhập, rồi mới mở lại.

### Đã kiểm trong phòng lab

Ngày 02/01/2027, PostgreSQL 16.16, dữ liệu giả lập. Chưa chạy bằng Docker Compose hay trên máy chủ thật.

- Các lệnh cơ sở dữ liệu của mục này chạy đúng thứ tự trên, với bản cuối cùng trước lược đồ 27. Mỗi bản từ chối lược đồ của bản kia. Bản cũ khởi động lại được trên bản sao đã khôi phục. Dòng ghi sau khi sao lưu chỉ còn ở `amc_v27`.
- [Phép thử 26 → 27 → lùi](../tests/check_consultation_cutover.py): biên nhận cũ giữ nguyên, phiên đăng nhập trước khi sao lưu nhận mã 401 sau `restore-fence`.
- [Phép thử bản cũ đang chạy](../tests/test_production_studios.py): API cũ còn chạy vẫn ghi được trên lược đồ 27.
