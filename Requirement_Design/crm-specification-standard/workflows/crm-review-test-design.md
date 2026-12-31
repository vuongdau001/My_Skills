# Review Test Design · crm-review-test-design

Phản biện độc lập phạm vi và tính đúng đắn của phép kiểm. Dùng [hướng dẫn 4.7](../UPGRADE-4.7.md) và context với mục đích `test`, đúng target và workstream. Kiểm tra revision trước khi thiết kế.

Đọc nguồn trước khi xem ca. Tìm phản ví dụ cho từng nhánh, đối chiếu mệnh đề, nghĩa vụ, expected, phần chưa có ca, giả định chồng chéo và thay đổi nguồn. Đề xuất bổ sung ca khi một lựa chọn mở rộng phạm vi. Chuyển ý kiến BA qua JSON, giữ xung đột và đánh dấu ý kiến cũ.

Trả kết quả review bằng tiếng Việt, ghi nguồn, phần chưa kiểm và bước tiếp theo. Khi được yêu cầu, cung cấp dữ liệu review JSON theo hợp đồng review-2 trong phạm vi được giao. Chạy `kit.py view --view test` để kiểm và trình bày. Tách ý kiến con người và kết quả chạy. Không sửa nguồn, metadata, quyết định hoặc trạng thái phê duyệt trong luồng này.

Khi xuất HTML, dùng duy nhất `kit.py view --view test --format html` trong kit đang cài. Dùng JSON review-2 với category, kind, technique và presentation theo [hợp đồng hiển thị](../UPGRADE-4.7.md). Không tạo mẫu HTML khác hoặc sửa giao diện sau xuất. Nếu trình bày lại snapshot đã đăng ký, thêm `--test-restyle` vào lệnh dùng `--test-hub`.

Đọc [kiểm chứng liên nguồn](../UPGRADE-4.8.md). Trước khi dựng ca, lập danh mục độc lập từ requirement, tách bất biến, ghi quyết định chung và thay đổi khi chọn từng phương án. Kiểm tra cả kênh không áp dụng và ca dự phòng. Đối chiếu thay đổi với danh mục đã lưu. Không tự làm mới danh mục để vượt lỗi kiểm tra.

Với hồ sơ mới dùng [phạm vi bằng chứng từng phép kiểm](../UPGRADE-4.8.md#phạm-vi-bằng-chứng-từng-phép-kiểm) và run-3. Tách riêng UI, API, dữ liệu lưu và tích hợp khi chúng có thể cho kết luận khác nhau. Giữ lại baseline và các lượt chạy khi dựng lại báo cáo.

Áp dụng [định danh và đối chiếu bằng chứng run-3](../UPGRADE-4.8.md#định-danh-và-đối-chiếu-bằng-chứng-run-3) và [chuẩn viết rõ nghĩa Test Model, Test Case và luật kiểm cấp phép kiểm](../UPGRADE-4.8.md#chuẩn-viết-rõ-nghĩa-test-model-test-case-và-luật-kiểm-cấp-phép-kiểm). Xác minh riêng runId, environment, ca và phép kiểm. Rà soát nhất quán `execProfile.account`, biến dữ liệu `<Var_Name>`, số tổng trên ca `live_query`, không gắn dòng metadata câu hỏi vào `obligations[].sources`, tách thuần model `Checklist`, và không gắn `DB`/`INTEGRATION` sai tầng theo [quy tắc 4.8.2](../UPGRADE-4.8.md#4-kỷ-luật-tầng-bằng-chứng-metadata-câu-hỏi-và-kiểm-tra-sớm-482). Không dùng chung khóa cho đầu vào và đầu ra.

Với dự án có `capturePolicy`, áp dụng [thu bằng chứng từ Runner](../UPGRADE-4.8.md#5-thu-bằng-chứng-từ-runner-483). Tách điều kiện chuẩn bị, quan sát gốc và kết quả đối chiếu. Chỉ chấm tự động khi đủ căn cứ. Giữ nguyên mọi lượt lịch sử đã ghim.

Với ca mới, áp dụng [thiết kế theo mục tiêu](../UPGRADE-4.9.md). Kiểm tra mục tiêu, rủi ro, phạm vi, bằng chứng tối thiểu và nghĩa vụ chưa gán trước khi kết luận.

Rà ngược từ nguồn độc lập tới từng phép kiểm. Báo ID, căn cứ, phản ví dụ và cách sửa cho mỗi phát hiện. Xem [độ phủ và đối chứng](../UPGRADE-4.9.md#coverage).

Rà audit.sampleAnalysis theo [dữ liệu đối chứng 4.9.4](../UPGRADE-4.9.md). Kiểm tra miền có độc lập với mẫu không, mẫu có trong bước chạy không và các biến thể còn lọt có thuộc rủi ro nghiệp vụ không. Không công nhận PASS từ điểm mô phỏng.

Với thiết kế mới, chọn một lỗi triển khai cho từng nhánh. Áp dụng [phản ví dụ 4.9.5](../UPGRADE-4.9.md#phản-ví-dụ-495) cho mỗi kết luận đã chốt. Ghi rõ phần chưa thể đo. Kiểm riêng dữ liệu đọc lại, tác động phụ và quyền theo từng kênh.
