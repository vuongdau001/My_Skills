# Review Test Design · crm-review-test-design

Phản biện độc lập phạm vi và tính đúng đắn của phép kiểm. Dùng [hướng dẫn 4.7](../UPGRADE-4.7.md) và context với mục đích `test`, đúng target và workstream. Kiểm tra revision trước khi thiết kế.

Đọc nguồn trước khi xem ca. Tìm phản ví dụ cho từng nhánh, đối chiếu mệnh đề, nghĩa vụ, expected, phần chưa có ca, giả định chồng chéo và thay đổi nguồn. Đề xuất bổ sung ca khi một lựa chọn mở rộng phạm vi. Chuyển ý kiến BA qua JSON, giữ xung đột và đánh dấu ý kiến cũ.

Trả kết quả review bằng tiếng Việt, ghi nguồn, phần chưa kiểm và bước tiếp theo. Khi được yêu cầu, cung cấp dữ liệu review JSON theo hợp đồng review-2 trong phạm vi được giao. Chạy `kit.py view --view test` để kiểm và trình bày. Tách ý kiến con người và kết quả chạy. Không sửa nguồn, metadata, quyết định hoặc trạng thái phê duyệt trong luồng này.

Khi xuất HTML, dùng duy nhất `kit.py view --view test --format html` trong kit đang cài. Dùng JSON review-2 với category, kind, technique và presentation theo [hợp đồng hiển thị](../UPGRADE-4.7.md). Không tạo mẫu HTML khác hoặc sửa giao diện sau xuất. Nếu trình bày lại snapshot đã đăng ký, thêm `--test-restyle` vào lệnh dùng `--test-hub`.

Đọc [kiểm chứng liên nguồn](../UPGRADE-4.8.md). Trước khi dựng ca, lập danh mục độc lập từ requirement, tách bất biến, ghi quyết định chung và thay đổi khi chọn từng phương án. Kiểm tra cả kênh không áp dụng và ca dự phòng. Đối chiếu thay đổi với danh mục đã lưu. Không tự làm mới danh mục để vượt lỗi kiểm tra.

Với hồ sơ mới dùng [phạm vi bằng chứng từng phép kiểm](../UPGRADE-4.8.md#phạm-vi-bằng-chứng-từng-phép-kiểm) và run-3. Tách riêng UI, API, dữ liệu lưu và tích hợp khi chúng có thể cho kết luận khác nhau. Giữ lại baseline và các lượt chạy khi dựng lại báo cáo.

Áp dụng [định danh và đối chiếu bằng chứng run-3](../UPGRADE-4.8.md#định-danh-và-đối-chiếu-bằng-chứng-run-3). Xác minh riêng runId, environment, ca và phép kiểm. Không dùng chung khóa cho đầu vào và đầu ra.
