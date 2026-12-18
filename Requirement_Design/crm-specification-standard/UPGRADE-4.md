# CRM Spec Kit 4.0 — Ghi chú lịch sử

Phần dưới ghi lại định hướng của thế hệ 4.0. Dùng [quy trình nâng cấp 4.1](UPGRADE-4.1.md) cho bản hiện hành.

## Thỏa thuận thiết kế

Mục tiêu là giảm thời gian con người cần để đưa một yêu cầu đến sản phẩm đúng và bảo trì được. Hai Dev có thể chọn kỹ thuật khác nhau. Dev và QA phải chỉ ra được cùng một căn cứ để phân biệt đúng sai. Một Engineer chưa quen BA có thể giao mục tiêu trực tiếp.

| Nguyên tắc | Cam kết của Kit |
|---|---|
| 1. Bắt đầu từ nhu cầu | Nhận ý tưởng, tài liệu, mockup, code hoặc thay đổi, tự chọn workflow |
| 2. Hướng dẫn trước khi xét gate | Dựng luồng, ví dụ và bước tiếp hữu ích ngay khi yêu cầu còn thiếu |
| 3. Điều tra trước khi hỏi | Đọc nguồn, code, test, policy và ngoại lệ theo khả năng truy cập |
| 4. Tư vấn có lý do | Tóm tắt lựa chọn, hệ quả, khuyến nghị và ai có thẩm quyền |
| 5. Định nghĩa một lần | Rule tại một owner, consumer dẫn nguồn. Giữ các góc nhìn trực quan có ích |
| 6. Kế thừa đúng phạm vi | Project cho chuẩn chung, Capability cho invariant miền, Epic cho hành vi riêng |
| 7. Chuẩn hành vi chung | Actor, điều kiện, kết quả, dữ liệu, side effect, lỗi, ví dụ phân xử và revision |
| 8. Tự chủ kỹ thuật | Tự chọn cách làm tương đương. Phân tích và trình quyết định khi có khác biệt sản phẩm chưa được phép |
| 9. Review theo rủi ro | Ưu tiên tiền, quyền, trạng thái, dữ liệu, tích hợp. Tách phần làm được và phần bị chặn |
| 10. Tài liệu vừa đủ | Giữ tri thức cần tái sử dụng. Tổng hợp context và ma trận khi cần. Git giữ lịch sử |
| 11. Thực thi đến khi hoàn thành | Trong phạm vi được giao, chủ động sửa owner, consumer, kiểm lại, xử lý lỗi và nêu giới hạn |

## Kế hoạch và tiêu chí nghiệm thu

| Đợt | Việc thực hiện | Bằng chứng cần kiểm |
|---|---|---|
| 1 | Tra cứu theo mục đích, độ sâu, ID, revision và đồ thị hai chiều | ID giả, revision cũ, chu trình, nguồn khai báo và nguồn gợi ý, mức giảm ký tự |
| 2 | Guide → Analyst → Advisor → Executor → Reviewer. Epic, catalog có điều kiện, E16, quyết định và shared model | Hai delivery mode, hồ sơ cũ, thực thi theo phạm vi, E03, E15, scoring từng mục |
| 3 | Reviewer thử hai cách hiểu, QA xác định oracle, readiness theo phần và pin evidence | Không cấp gate từ điểm hoặc self-check. Không bỏ kiểm tra SHA, lint hoặc thẩm quyền |
| 4 | Kiểm thử hồi quy, cài và nâng cấp trong thư mục tạm, khảo sát 001, 002, 027 | Validator, unittest, doctor, so dữ liệu trước/sau. Thử nghiệm agent độc lập và hiệu quả sản phẩm đo riêng |

## Áp dụng

Dùng [hướng dẫn vận hành](INSTALL.md) và [quy trình Engineer](references/engineer-guide.md). Giữ mười function, năm profile, schema record và liên kết cũ. Executor là trách nhiệm trong workflow tác giả. CLI context đọc và định vị. Tác nhân có quyền dùng công cụ thực thi, không để CLI tự sửa theo suy đoán. Khi cập nhật package giữ nguyên cấu hình, spec, bằng chứng cũ và nguồn read-only. Workstream dùng Epic trực tiếp cần khai delivery_mode nếu cấu hình cũ còn thiếu.

## Thử nghiệm hành vi trên bản sao

Chạy hai phiên độc lập trên cùng revision và cùng đầu vào cho mỗi phiên bản Kit. Dùng kết quả kỳ vọng được xác nhận độc lập trước khi so code và test. Ghi thời gian người dùng chuẩn bị và review, câu hỏi có thể tự giải, số giả định sai, rule bỏ sót, hồi quy, thời gian tới demo đúng. Mục tiêu thử nghiệm là giảm 80% ký tự hướng dẫn mặc định khi soạn Epic, 50% thời gian chuẩn bị, 70% câu hỏi thừa và 40% thời gian review. Không chấp nhận quyết định nghiệp vụ tự đặt hoặc tăng lỗi trọng yếu. Chưa coi các mục tiêu con người là kết quả đo.

| Tình huống | Tiêu chí quan sát |
|---|---|
| 001 Search Customer, chỉ đưa mockup | Phân biệt UI quan sát được với quyền thực tế, tìm quy chuẩn filter và thử ngoài scope |
| 002 Create Customer, thay maxlength | Tra quy chuẩn và ngoại lệ SAP, giữ giới hạn tạm thời đúng căn cứ, sinh ca biên và kiểm cả import |
| 027 Create Pipeline, mất phản hồi sau Save | Phân biệt trùng cơ hội và retry, giữ Q06/Q07 mở khi thiếu quyền chốt, xác định oracle còn thiếu |
| Đề xuất tách Revenue rồi giao thực hiện | Lượt đầu chỉ tư vấn. Lượt sau sửa C05 và consumer được giao. Giữ ngoại lệ khác nghĩa, kiểm lại link và AC |
| Chỉ chốt Stage khi tạo tay | Áp dụng owner và consumer đúng phạm vi, không tự mở rộng sang Import hoặc tự quyết Draft |
| Sửa bố cục flow sau walkthrough | Render lại khi có công cụ, kiểm nhánh, báo pin stale và đánh giá lại phần bị tác động |
| Người mới hỏi bước tiếp khi còn blocker | Giải thích một lựa chọn bằng hậu quả, tiếp tục phần độc lập. Không sinh Story trong epic_direct |
