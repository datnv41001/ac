# Kết quả kỹ thuật trên nhánh nghiên cứu

Base `9d456b213f9723ae31a714e6d409cc8f49ee3f70`. Windows x64, Python 3.12.14, SQLite 3.53.1, Pydantic 2.14.4, pytest 9.2.0, Ruff 0.17.6. [Archive RED/GREEN](RED-GREEN.zip) chứa JUnit, stdout và chỉ mục ghi hash nguyên bản tại máy chạy. Bản công bố đã lược hostname, đường dẫn riêng và stack dài trong JUnit. Hồ sơ và ZIP của reviewer được giữ nguyên byte.

| Lượt | Kết quả quan sát | Diễn giải |
|---|---|---|
| Baseline, thư mục tạm Windows mặc định | 506 pass, 331 skip, 54 lỗi setup | Pytest không được ghi vào thư mục mặc định. Giữ nguyên lần chạy đỏ. |
| Baseline, clone cùng SHA, basetemp riêng | 558 pass, 333 skip | Giải quyết lỗi setup bằng thư mục tạm mới trong workspace. |
| RED đầu | Lỗi import, kế tiếp 30 ca thất bại với API stub | Đã ghi cả lỗi collection và RED hành vi trước khi viết implementation. |
| RED bổ sung | 3 ca thiếu/sai offer; 1 ca source-only; 1 ca thiếu adapter SQLite; 4 ca tax/unit/KPI/CTA; 1 ca proposal bỏ qua phương pháp cạnh tranh | Log và JUnit riêng. Các lượt xen kẽ có test đã đạt, xem mẫu số từng file. |
| Xanh trước ca cạnh tranh cuối | 50 focused pass, full suite 608 pass và 333 skip | Giữ mốc trung gian để truy vết phát hiện thứ hai về tiền đề. |
| Focused cuối | 51 pass, 0 lỗi, 0 skip | Registry, scope, revision, source-only, ràng buộc thương mại, hồi quy archive và plumbing của công cụ chấm mù. |
| Full suite cuối | 609 pass, 333 skip, 0 lỗi | JUnit final-suite. Các ca skip giữ lý do trong JUnit. |
| Static | Ruff đạt | Phạm vi app, tests, migrations, scripts. |

**Lệnh.** Baseline đầu chạy `python -m pytest -q --junitxml=../evidence/baseline.xml`. Baseline đối chứng và full suite dùng cùng lệnh với `--basetemp=../evidence/unique-pytest-tmp`, đường dẫn mới cho mỗi lượt. RED ban đầu dùng `python -m pytest -q tests/test_mi04_d32.py`. Các nhóm bổ sung chọn đúng file và tên phép thử bằng `-k`. Focused cuối dùng ba file test ghi trong [hướng dẫn](README.md). Các lượt ghi JUnit bằng `--junitxml`. Lint dùng `python -m ruff check app tests migrations scripts`.

**Bằng chứng backend.** Integration SQLite tạo hai session trên cùng manifest tổng hợp. Sau thu hồi nguồn, cùng ticket bị từ chối trước khi tạo phiếu. Test kiểm cả actor, tenant, client, brand, digest và quyền ở lần nhận. Replay offline kiểm 16 Strategy null, so raw hash, byte của các nguồn đã khóa, measurement, điều khoản và scope. Test chặn socket/DNS khi replay 16 bản và kiểm quyền `execution_authorized=false`. Engine không có transport, gọi provider, đường publish hay ledger writer. Đây là bằng chứng ở đường code đã kiểm. Không có phép kiểm PostgreSQL, runner inference hay production mới của D3.2.

**Bảo toàn baseline.** Tree của app, catalog, migrations, workflow CI, harness cũ và đặc tả V1 được ghi trong [manifest](MANIFEST.json). Diff chỉ thêm script/test nghiên cứu, hồ sơ và hai mục bàn giao. Schema DB không đổi. V1 vẫn 49 module, 37 logical AI role, 24 parent workflow, cho Agency và In-house.

**Giới hạn.** SC01–SC08 là hồi quy đã biết. Các development control do Codex viết, gồm cả control kiểm pipeline chấm với 16 slot tổng hợp. Chưa có kết quả holdout độc lập. Các JUnit RED thuộc trạng thái local trong quá trình phát triển, chưa có commit riêng cho từng trạng thái. Chất lượng biên tập, số phút tiết kiệm, chi phí lao động và sử dụng tại doanh nghiệp chưa được đo.
