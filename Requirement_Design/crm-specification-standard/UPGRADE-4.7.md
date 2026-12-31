# CRM Spec Kit 4.7.0 · Review Hub v8

Bản chính thức dùng giao diện Review Hub v8. Giữ chín workflow đặc tả và bốn view cũ. Năm workflow kiểm thử hoạt động theo yêu cầu, không thay đổi trạng thái duyệt. Chạy thử từ bản giải nén riêng. Khuyến nghị Python 3.11+, đã kiểm tra dự phòng trên Python 3.9. Xem [INSTALL](INSTALL.md) khi cần cài. Không cần crm-testing-kit.

## Bắt đầu

- BA có thể nói “Dùng Review Hub v8, mở các điểm cần quyết định trong EPIC đang xét. Cho tôi thấy ca bị ảnh hưởng và khoảng trống khi đổi lựa chọn”.
- Tester có thể nói “Dùng crm-review-testability và crm-design-test-model cho EPIC đang xét. Dựng dữ liệu review-1, kiểm tra bằng view test, xuất HTML v8 và nêu rõ phần chưa có ca”.
- QA có thể nói “Rà từng phép kiểm, bằng chứng, giả định và thay đổi nguồn. Tách đợt chạy thật khỏi rà lại log”.

Chạy từ thư mục gốc gói nguồn đã giải nén. Thay đường dẫn và ID theo dự án. Chọn tên đầu ra mới để không ghi đè hồ sơ đang sử dụng.

```sh
python3 scripts/kit.py context --repo /path/to/repo --workstream p3 --purpose test --target EPIC-CRM-123 --plan
python3 scripts/kit.py view --repo /path/to/repo --workstream p3 --target EPIC-CRM-123 --view test --format json > inventory.json
python3 scripts/kit.py view --repo /path/to/repo --workstream p3 --target EPIC-CRM-123 --view test --test-design pilot/design.json --format html > hub.html
```

Bỏ `--test-design` để xem nguồn chưa có ca. Thiết kế và baseline nhận đường dẫn tương đối trong repo hoặc đường dẫn tuyệt đối đến tệp JSON nháp. RUN và bằng chứng vẫn dùng đường dẫn tương đối trong repo. Công cụ đọc dữ liệu và in ra stdout. Tác giả cùng AI thiết kế nội dung trước khi trình bày. Mọi ý kiến BA là đề xuất cần duyệt. Luôn xuất JSON trước khi chuyển máy.

## Hai cách dùng v8

1. `--test-hub /path/to/original.html` với `--format html` xuất nguyên bản HTML đã đăng ký. Với `--format json` xuất dữ liệu v8 gốc. Đối chiếu SHA-256 của bản HTML và tài liệu nguồn. Không trộn với tham số thiết kế hoặc kết quả mới. Dữ liệu nghiệp vụ và ảnh nội bộ nằm ngoài gói kit. Giữ vị trí tương đối thư mục ảnh khi chuyển bản. Mã kiểm chỉ xác nhận nội dung tệp khớp mốc đã đăng ký, không chứng nhận kết quả chạy hay sửa lịch sử.
2. `--test-design` sinh HTML bằng một mẫu duy nhất trong kit. Thêm `--test-restyle` khi dùng `--test-hub` để đưa dữ liệu snapshot đã đăng ký vào chính mẫu hiện hành. Bỏ cờ này khi cần bản gốc lưu trữ. Ảnh bằng chứng đặt trong thư mục screenshots cạnh HTML.

### Hợp đồng hiển thị model

Khi dựng một EPIC, điền `category` (nhóm), `kind` (loại), `technique` (kỹ thuật) và `presentation` trong từng model của JSON review-1. Không dựng HTML riêng, không chép style và không chỉnh tay tệp sinh ra. Các trường trình bày là dữ liệu văn bản, không nhập HTML. Ví dụ bên trong một model có ca TC-123-001.

```json
{
  "category":"Access Control",
  "kind":"Permission Matrix",
  "technique":"Negative Testing · Role × Action Isolation",
  "presentation":{
    "type":"matrix_2d",
    "columns":["Vai trò","Mở form","Gửi yêu cầu"],
    "rows":[{"cells":["Chỉ đọc","Ẩn","Chặn"],"tones":["err","err"],"cases":["TC-123-001"]}]
  }
}
```

> Xem thêm [chuẩn viết rõ nghĩa Test Model, Test Case và `proof.rule`](UPGRADE-4.8.md#chuẩn-viết-rõ-nghĩa-test-model-test-case-và-luật-kiểm-cấp-phép-kiểm) cho quy ước nhãn tiếng Anh chuẩn ISTQB và viết câu trọn nghĩa.

Mỗi hàng phải có số ô bằng số cột. Danh sách cases trỏ đến ca của model và toàn bảng phải bao gồm đủ ca. Dùng danh sách rỗng để đánh dấu nhánh thiếu ca. Với ma trận, ô đầu là nhãn hàng, các ô còn lại có thể dùng tones gồm ok, err, warn, neutral. Dấu — dành cho ô chưa kiểm. Chỉ gộp các ô nếu cùng ca thực sự kiểm từng ô. Với các ca khác nhau, tách hàng theo điểm kiểm.

- decision_table cho điều kiện và kết quả.
- state_flow cho trạng thái đầu, sự kiện, kết quả. timeline cho ba mốc thời gian. entity_tree cho thực thể, liên kết và bất biến. Các kiểu này cần ít nhất ba cột.
- boundary_set cho biên, set_cards cho checklist, matrix_2d cho trục hàng và cột. Kiểu cũ thiếu presentation được chọn theo kind, mặc định là bảng nhánh.

Đọc màu trên sơ đồ ba tầng theo chú giải. Bấm thẻ để chọn hoặc bỏ chọn. Màu liên kết không phản ánh kết quả chạy. Với EPIC có E14, xem liên kết AC trực tiếp trong danh mục. Không suy ra mức đủ của requirement từ số liên kết.

V8 tích hợp Sổ review. `--test-notes` mở cùng sổ. Xuất review-book-2 trước khi đóng, nhập lại trên cùng nguồn và thiết kế. Sổ nhận cả notes-1 và phiếu 2.2 có hash khớp. Giữ xung đột để người review xử lý. Khi chưa dựng mô hình, xem các quyết định từ view decision và phân biệt điểm cần xác minh với lựa chọn nghiệp vụ. Không tự chép vào spec.

Lưu kết quả `--format json` của thiết kế trước khi sửa. Ví dụ khi đã lưu vào pilot/before.json, chạy lệnh sau từ thư mục tài liệu.

```sh
python3 "$KIT" view --repo . --workstream p3 --view test --target EPIC-CRM-068 --test-design pilot/068.json --test-baseline pilot/before.json --test-run pilot/run.json --format html > review.html
```

Có thể lặp --test-baseline cho nhiều phiên bản. Ca đã đổi giữ lịch sử và cần chạy lại. Giữ ID ca ổn định, ca đã xóa cần xem trong bản lưu riêng. Mỗi result nhận `bugRef` và `screenshots` là danh sách tên ảnh đặt trong thư mục screenshots cạnh HTML. Nghĩa vụ có thể dùng `question` trỏ đến ID câu hỏi. Chọn bản mô phỏng riêng để xem kết quả minh họa. Kiểm tra giờ UTC dạng Z cả trên Python 3.9 khi chạy dự phòng.


## Hợp đồng review-1

Dùng trường `template` từ inventory.json. Giữ nguyên `sourceHash` và `target`. Mã nguồn L được lấy từ `source` của đúng phiên bản. Khi tệp nguồn thay đổi, chạy lại inventory, đối chiếu diff và neo liên quan, chủ động duyệt lại thiết kế. Không thay hash để bỏ qua cảnh báo. Mỗi ID duy nhất trong tập tương ứng. JSON dưới đây minh họa một lát, thay thông tin mẫu trước khi dùng.

```json
{
  "schema":"review-1","target":"EPIC-CRM-123","sourceHash":"COPY_FROM_INVENTORY",
  "obligations":[{"id":"O1","title":"Tách lỗi","sources":["L10"],"expected":"Bảng chính vẫn đọc được","fault":"Xóa mọi dữ liệu khi một vùng lỗi","pending":false}],
  "models":[{"id":"M1","title":"Phạm vi lỗi","kind":"Bảng quyết định","why":"Phân biệt lỗi toàn cục và cục bộ","branches":[{"id":"B1","condition":"Chỉ vùng phụ lỗi"}]}],
  "cases":[{"id":"TC-123-001","title":"Lỗi cục bộ","branch":"B1","setup":"Có dữ liệu hợp lệ","action":"Mở bảng trong lúc vùng phụ không tải được","checks":[{"id":"X1","obligationId":"O1","target":"Bảng chính"}]}],
  "questions":[{"id":"Q1","title":"Hiện nút thử lại ở đâu?","owner":"BA","sources":["L10"],"options":[{"id":"local","label":"Ở vùng phụ","gap":"Cần ca chỉ tải lại vùng phụ"},{"id":"global","label":"Toàn trang","changes":[{"id":"TC-123-001","expected":"Giữ kết quả chính trong lúc thử lại"}]}]}],
  "context":[],"exclusions":[]
}
```

Khi có ngữ cảnh phụ dùng `{"id":"L11","cases":["TC-123-001"]}` trong context. Nếu loại dòng khỏi thiết kế, thêm `{"id":"L12","reason":"Tiêu đề"}` vào exclusions. Một quan hệ trực tiếp phải đi qua nghĩa vụ và phép kiểm. Dòng chưa gắn nghĩa vụ là danh sách cần xem xét, không đồng nghĩa mọi dòng đều phải có ca. Giữ điều kiện, phản ví dụ, phạm vi loại và câu hỏi độc lập. Nhánh có thể chưa có ca ở giai đoạn thiết kế.

### Chuẩn rõ ràng cho từng Test Case

- `setup` phải nêu rõ **màn hình/URL/khối nghiệp vụ cần mở** và **điều kiện tài khoản/dữ liệu** (viết tổng quát theo vai trò và trạng thái dữ liệu, không hardcode tên cá nhân không tồn tại trên hệ thống).
- `action` phải ghi rõ **các bước thao tác đánh số theo thứ tự**, mỗi bước trên một dòng riêng (`1. ...`, `2. ...`) để Review Hub v8 hiển thị dạng danh sách bước rõ ràng và người hoặc AI đều tái lập được đúng vị trí kiểm thử.

## Bằng chứng và phạm vi tin cậy

Chạy lại lệnh có thiết kế với `--format json` để lấy `designHash`. Thêm một `--test-run pilot/run.json` cho từng đợt. Đợt mới cần `schema` bằng `run-1`, `target`, `designHash`, `id`, `at` theo ISO 8601 có múi giờ, `environment`, `kind` và `results`. Mỗi kết quả có id ca và subChecks. Mỗi phép kiểm cần đúng id, target, obligationId từ thiết kế, note mô tả quan sát và verdict thuộc PASS, FAIL, DRIFT, BLOCKED, PENDING, NOT_RUN. Hệ thống ưu tiên FAIL khi có lỗi, PARTIAL khi các kết quả khác nhau và không có FAIL. Mỗi nghĩa vụ pending không được ghi PASS. Nếu tất cả phép kiểm độc lập đều PASS nhưng ca còn quyết định ảnh hưởng kỳ vọng, kết quả toàn ca là PENDING (E16). Khai PASS toàn ca trong tình huống này bị từ chối. Có thể bỏ trường verdict tổng để kit tự tính.

Câu hỏi chi phối khi có changes cho ca hoặc có nghĩa vụ của ca trỏ đến question. Câu hỏi chỉ tham khảo dùng sources và không khai hai liên kết trên. Lựa chọn trong phiếu BA chỉ để so sánh. Sau khi chốt, cập nhật nguồn và thiết kế, đưa kỳ vọng đã duyệt vào nghĩa vụ, gỡ liên kết quyết định mở tương ứng và chạy lại ca bị ảnh hưởng. Lịch sử được tính theo thiết kế tại lúc chạy.

LIVE_RUN và EVIDENCE_REAUDIT yêu cầu evidence là đường dẫn nội bộ repo và evidenceHash là SHA-256 của tệp bằng chứng không rỗng cho từng PASS hoặc FAIL. Rà log phải trỏ baseRun tới lần chạy thật gần nhất của ca trong cùng môi trường. SIMULATION dùng dữ liệu minh họa và không được tính là kiểm chứng sản phẩm. QC vẫn phải đọc bằng chứng để xác minh nội dung. Gói HTML có thể chứa dữ liệu và ghi chú nội bộ. Chỉ chia sẻ trong phạm vi được phép.

### Chuẩn ghi nhận bằng chứng và ảnh chụp lỗi

- `subChecks[].note` cho mọi phép kiểm đã thực thi (`PASS`/`FAIL`/`DRIFT`) cần viết rõ theo cấu trúc nhãn: `[Màn hình] ... | [Các bước] (1) ... → (2) ... | [Thực tế] ... | [Căn cứ Spec] ...` (hoặc xuống dòng theo từng `[Nhãn]`) để Review Hub v8 tự tách dòng dễ đọc và làm rõ đã test ở đâu, thao tác thế nào, thấy gì, đối chiếu điều khoản nào.
- Với mọi kết quả lỗi UI (`FAIL`/`DRIFT`), `screenshots` **bắt buộc đính kèm ảnh chụp trực tiếp màn hình xảy ra lỗi** (không dùng ảnh màn khác như Detail cho lỗi xảy ra ở form Create) và **khoanh vùng nổi bật (khung đỏ + nhãn chú thích)** chỉ chính xác vị trí, trường hoặc trạng thái sai lệch.

## Thử và quay lại

Kiểm tra bản cài trong workspace thử. Kiểm cả CAP/EPIC chưa có ca, ca còn chờ quyết định, thiếu phép kiểm, sai nội dung WO và đổi phiên bản. Chạy `python3 -B -m unittest discover -s tests` trong bản nguồn. Nếu cần quay về, xuất sổ, giữ hồ sơ riêng và chuyển về bản ổn định đã cài. Bản này không thay đổi schema metadata hay tự ghi quyết định nghiệp vụ.

## Kiểm tra quyết định trong 4.7

Dùng một ID câu hỏi cho mỗi quyết định độc lập. Có thể dùng hậu tố # cho câu hỏi con. Với ca phụ thuộc nhiều quyết định, gắn từng nghĩa vụ vào đúng question, khai báo changes riêng theo ID ca trong từng phương án và ghi gap khi còn thiếu kiểm chứng. Kiểm tra lựa chọn từng nhóm trên màn ca và Phiếu BA. Những câu hỏi nguồn chưa lập mô hình tiếp tục hiện để tham khảo. Các kết quả dự kiến cần được BA xác nhận trước khi sửa nguồn.

Trong cases, execProfile tùy chọn gồm mode (read_ui_api, cdp_fault, mutate_or_2sess, backend_or_gov), account (any_reader, scoped_pair, specific_role) và data (live_query, seeded_fixture). Thiếu trường nào, trường đó hiện unknown. Không dùng kết quả mô phỏng để nghiệm thu.
