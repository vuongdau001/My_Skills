# CRM Spec Kit 4.9.5

- Đối chiếu phản ví dụ với trường chấm điểm, phát hiện sai phạm vi công thức và quyết định. Giữ nguyên khả năng đọc thiết kế cũ.

# CRM Spec Kit 4.9.4

- Đối chiếu mẫu có kiểu với bốn nhóm lỗi giả định, kiểm độ phủ năm kỹ thuật và hiển thị mẫu làm bằng chứng trong Review Hub. Tách kết quả phân tích tĩnh khỏi kết quả chạy.

# CRM Spec Kit 4.9.3

- Kiểm tra phạm vi bằng chứng, báo cáo độc lập và câu hỏi theo từng phép kiểm. Đối chiếu migration với đúng bản trước. Thêm 60 mẫu hồi quy trên ba miền dữ liệu. Giữ tín hiệu DB/SQL trong văn bản ở mức thông tin.

# CRM Spec Kit 4.9.2

- Hướng dẫn chứng minh độ phủ, thiết kế dữ liệu đối chứng và rà ngược từng phép kiểm. Cảnh báo LAYER_ACTION_MISMATCH khi thiếu bước kiểm chứng API. Giữ nguyên review-2 và lịch sử chạy.

# CRM Spec Kit 4.9.1

Bắt buộc ảnh bằng chứng trực tiếp có khoanh chú thích (`annotated: true`) tại đúng màn hình cho **cả PASS UI lẫn FAIL UI** trên `capture-1` / `run-3`. Cấm tái sử dụng cùng ảnh (`name` hoặc `sha256`) giữa 2 test case khác nhau (các check trong cùng 1 case được phép dùng chung). Kit kiểm tra tồn tại file, `name`, `screen`, `sha256` và giữ tương thích ngược cho các lượt lịch sử đã ghim trong `capturePolicy.legacy`.

# CRM Spec Kit 4.9.0

Thiết kế theo mục tiêu trong review-2. Hiển thị phạm vi, nguồn kỳ vọng, bằng chứng và lịch sử trên Hub v8. Kiểm tra chuỗi thực hiện trước khi chấm.

# CRM Spec Kit 4.8.3

Bổ sung capture-1 cho run-3. Runner ghi quan sát trước khi chấm. Kit đối chiếu vai trò, fixture, đầu vào, kỳ vọng, tầng kiểm và lịch sử khi xuất JSON hoặc HTML. Kết quả cũ chỉ được miễn kiểm capture khi khớp mã và hash đã đăng ký. Hồ sơ không bật capturePolicy tiếp tục dùng cơ chế cũ.

# CRM Spec Kit 4.8.2

Siết kiểm tra chất lượng thiết kế kiểm thử ở `prepare()` và `audit_design_checks()`: bắt sớm lỗi cấu trúc `presentation` kèm số dòng/số cột ngay ở `--format json`, thêm `UNDECLARED_CASE_VARIABLE` (đồng nhất biến `<Var_Name>`), mở rộng `ACCOUNT_PROFILE_MISMATCH` cho đủ vai trò CRM dạng gạch dưới và dấu cách, thêm `QUESTION_META_IN_OBLIGATION` (chặn gắn metadata câu hỏi `E16/C08` vào `obligations[].sources`), cảnh báo `NON_STANDARD_MODEL_TAXONOMY` và `MIXED_CHECKLIST_MODEL`, bổ sung cảnh báo `run-3` khi tầng `DB` chỉ dẫn chứng HTTP/REST API, và hỗ trợ `openStates`/`closedStates` tùy chọn trong `proof.rule` (`formula_oracle`) cho các Capability ngoài Pipeline.

# CRM Spec Kit 4.8.1

Chuẩn hóa nhãn Test Model tiếng Anh theo ISTQB, quy chuẩn viết rõ nghĩa cho Test Model và Test Case, bổ sung luật kiểm tùy chọn ở cấp phép kiểm (`proof.rule`: `required_matrix`, `combinatorial`, `formula_oracle`, `set_relation`) và `audit_design_checks`, đồng thời nâng cấp template Review Hub v8 tách bạch 3 phân vùng cho Test Model, Test Case và Test Result, tự ánh xạ `Lxxx` sang mã `BR/AC/STP` và viết lại toàn bộ nhãn hiển thị cho dễ hiểu.

# CRM Spec Kit 4.8.0

Phát hành chính thức (`review-2`, `run-3`, ràng buộc bằng chứng theo phép kiểm/lượt chạy/môi trường, tách đầu vào/đầu ra, chặn placeholder, `byLayer` nhiều tầng, `lineReview`, và trạng thái xác minh độc lập trên Review Hub v8).

# CRM Spec Kit 4.8.0-beta.4

Ràng buộc bằng chứng JSON với phép kiểm, lượt chạy gốc và môi trường. Kiểm riêng đầu vào và đầu ra, chặn khóa trùng và giữ cảnh báo cho hồ sơ cũ.

# CRM Spec Kit 4.8.0-beta.3

Tách lịch sử và hiệu lực từng ca. Bổ sung run-3, căn cứ kết luận, lọc theo phép kiểm, cờ DRIFT, kiểm kê dòng nguồn và bằng chứng nhiều tầng.

# CRM Spec Kit 4.8.0-beta.2

Kiểm tầng thực thi, dữ liệu đối chứng, bằng chứng theo nghĩa vụ và lịch sử rà soát. Tách quan sát khỏi điều kiện thiết kế, trình bày từng bước và cảnh báo ảnh lỗi.

# CRM Spec Kit 4.8.0-beta.1

Thêm review-2, danh mục kiểm tra độc lập, nguồn phụ, xung đột và mô phỏng tác động liên EPIC. Giữ khả năng đọc review-1.

# CRM Spec Kit 4.7.0

- Phát hành chính thức Review Hub v8. Chặn PASS toàn ca khi quyết định còn mở, giữ kết quả từng phép kiểm. Hiện mã câu hỏi cùng lựa chọn và mốc biên cùng mã ca.

# CRM Spec Kit 4.7.0-beta.5

- Liên kết phương án theo từng ca và câu hỏi. Hiện AC chưa có model, nghĩa vụ chưa có ca, câu hỏi nguồn và hồ sơ thực thi. Hỗ trợ thiết kế nháp ngoài repo.

# CRM Spec Kit 4.7.0-beta.4

- Một mẫu Review Hub cho mọi EPIC. Nhóm kỹ thuật, ma trận, sơ đồ và trạng thái chọn dùng chung. Hỗ trợ trình bày lại snapshot đã đăng ký.

# CRM Spec Kit 4.7.0-beta.3

- Giữ tác giả khi chuyển sổ review, bỏ dòng trống và ghi chú lặp qua nhiều lần xuất nhập. Cập nhật hướng dẫn Python.

# CRM Spec Kit 4.7.0-beta.2

- Sổ review và quyết định trong cùng Review Hub, nguồn phân loại theo khối, lịch sử từng ca, nhãn mô phỏng, tương thích thời gian UTC và định tuyến kiểm thử. Xem [hướng dẫn](UPGRADE-4.7.md).

# CRM Spec Kit 4.7.0-beta.1

- Thêm [review kiểm thử tùy chọn](UPGRADE-4.7.md), 5 workflow, HTML ngoại tuyến, kiểm tra liên kết và bằng chứng. Giữ định dạng cũ của các view hiện hành.

# CRM Spec Kit 4.6.1

- Kiểm chứng trích dẫn trong phạm vi nguồn, tách `EVIDENCE_VERIFIED` khỏi nhận định `AI_ASSESSED`.
- Ràng buộc AI Review với phiên bản, nội dung Epic, bản đối chiếu và các nguồn liên quan. Yêu cầu bằng chứng khi bỏ cảnh báo.
- Giữ câu hỏi mở khi thiếu quyết định đúng thẩm quyền. Không chuyển tham chiếu có owner sang CAP cha khi thiếu nguồn.

# CRM Spec Kit 4.6.0

- [Context Engine theo lát cắt](UPGRADE-4.6.md): hỗ trợ `--plan`, `--inline-required`, `--compact`, `--budget` và `--query` kèm kiểm tra bao phủ tham chiếu, khử trùng lặp và giữ nguyên hợp đồng `context` mặc định.
- [Tự chủ Mức 1–4, Thin Epic và Đa góc nhìn Review](references/decision-driven-review.md): tích hợp bộ lọc bảy câu hỏi trước khi hỏi Engineer, quy tắc bảo toàn bảy thuộc tính ngữ nghĩa, chú thích `<!-- crm:covers ... -->`, lệnh `view` (`decision` Markdown/HTML, `spec`, `compiled`, `change`) và `sync-meta` (`--init`, `--check`, `--update`) an toàn không mất pin.
- [Ranh giới kiến trúc bốn lớp & Flow Review Model không Hardcode](references/decision-driven-review.md#5-kiến-trúc-bốn-lớp-và-ranh-giới-chống-hardcode-nghiệp-vụ): tách lõi công cụ tổng quát (`OwnerID::LocalRuleID`, trả về `UNVERIFIED` khi thiếu nguồn, `MISSING_FLOW` khi thiếu bước `E03`, 6 tầng ưu tiên trong `Evidence Graph`, kiểm chứng `Flow Integrity` Nhóm A–D, 5 trục trạng thái độc lập và bộ vẽ HTML/SVG `kit_flow_html.py` đi dây vuông góc tránh cắt khối) khỏi tri thức dự án và lớp phân tích ngữ nghĩa `--emit-review-packet` / `--ai-review` có xác thực mã băm cùng trích dẫn nguồn.

# CRM Spec Kit 4.5.1

- [Chuẩn ngôn ngữ và thuật ngữ](references/artifact-writing-standard.md#1-ngôn-ngữ-và-thuật-ngữ): giữ thuật ngữ Tiếng Anh chuẩn cho đối tượng nghiệp vụ, cơ chế dùng chung (`Snapshot`, `Audit Log`), chiều hạch toán (`External` / `Internal`) và đơn vị đo; bỏ cách dịch gượng Hán–Việt.
- [Domain Knowledge](references/domain-knowledge.md#thuật-ngữ-theo-ngữ-cảnh): kiểm chứng schema và payload tích hợp trước khi gộp định danh gần nghĩa; tập trung danh mục `System Role` và `Record Role` tại một đầu mối dùng chung.
- [Thực thi thay đổi đa tầng](references/engineer-guide.md#thực-thi-thay-đổi-đã-giao): đối soát Code vs Spec theo nguyên tắc không bịa nội dung (`Zero Fabrication`) và quét bảo toàn liên kết `#anchor` trước khi sửa lan `01-domain` → `01-capabilities` → `02-epics`.

# CRM Spec Kit 4.5.0

- Rà Domain ở ba cấp, phân biệt thuật ngữ theo miền, nguồn và hiệu lực giá trị, tác động của vòng đời và nơi định nghĩa chính.
- Lint cảnh báo điều hướng thiếu, mẫu chưa điền và tham chiếu ngược. Liên kết hỏng và anchor không ổn định vẫn là lỗi.
- Đóng gói sạch, kiểm phiên bản, thử cài từng adapter và xuất mã SHA-256. Xem [hướng dẫn nâng cấp](UPGRADE-4.5.md).

# CRM Spec Kit 4.4.0

- [Phân tầng Domain](references/domain-knowledge.md), năm mẫu, tám câu hỏi review và ví dụ thay đổi hỗn hợp trong chín workflow. Giữ schema, gate và đường dẫn cũ. Xem [nâng cấp](UPGRADE-4.4.md).

# CRM Spec Kit 4.3.0

- [Domain Knowledge](references/domain-knowledge.md) theo Bounded Context, context theo liên kết, impact tra ngược khi cần và lint anchor. [Nâng cấp](UPGRADE-4.3.md) giữ tương thích dự án chưa có Domain.

# CRM Spec Kit 4.2.0

- [Phân cấp nội dung](references/content-ownership.md), minh họa Pipeline và kiểm bảo toàn sau sửa.
- [Lệnh overlap](UPGRADE-4.2.md), context theo quan hệ cha con và tùy chọn lint --overlap. Giữ nguyên schema, scoring và gate.

# CRM Spec Kit 4.1.0

- Hai tầng đặc tả Capability và Epic. Chín workflow. Bỏ chức năng tạo Story và Task, delivery mode, ID, template, status và scoring tương ứng.
- [Hướng dẫn viết](references/capability-and-epic-writing-guide.md) và chuỗi ví dụ từ đầu vào đến phân tích thay đổi. Review kiểm bảo toàn ý nghĩa trước khi tinh giản.
- E15 dùng cho đợt giao. Scoring dùng crm-definition-v3. C08 nhận diện Q-CAP. Context hiển thị vị trí các section của CAP cha khi có liên kết.
- [Hướng dẫn chuyển đổi và khôi phục](UPGRADE-4.1.md) áp dụng cho dự án cũ. Giữ nguyên mã C01–C08, E01–E16, nguyên tắc evidence và prototype gate.
