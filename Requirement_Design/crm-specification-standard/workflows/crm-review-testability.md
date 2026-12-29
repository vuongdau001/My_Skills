# Review Testability · crm-review-testability

Rà từng tiêu chí, tình huống biên và quyết định thiếu. Dùng [hướng dẫn 4.7](../UPGRADE-4.7.md) và context với mục đích `test`, đúng target và workstream. Kiểm tra revision trước khi thiết kế.

Đọc CAP cha, AC/ACC, BR, DEC và E16. Chạy view test định dạng JSON để lấy nguồn. Kiểm từng mệnh đề có thể bác bỏ bằng ví dụ nào. Tách nghĩa vụ độc lập và điều kiện quan sát. Mục chưa phân tích giữ trống và ghi rõ lý do. Cho BA ít nhất hai ví dụ có hệ quả khác nhau khi có điểm mở. Không yêu cầu phải có ca mới được review.

Trả kết quả review bằng tiếng Việt, ghi nguồn, phần chưa kiểm và bước tiếp theo. Khi được yêu cầu, cung cấp dữ liệu review JSON theo hợp đồng review-2 trong phạm vi được giao. Chạy `kit.py view --view test` để kiểm và trình bày. Tách ý kiến con người và kết quả chạy. Không sửa nguồn, metadata, quyết định hoặc trạng thái phê duyệt trong luồng này.

Khi xuất HTML, dùng duy nhất `kit.py view --view test --format html` trong kit đang cài. Dùng JSON review-2 với category, kind, technique và presentation theo [hợp đồng hiển thị](../UPGRADE-4.7.md). Không tạo mẫu HTML khác hoặc sửa giao diện sau xuất. Nếu trình bày lại snapshot đã đăng ký, thêm `--test-restyle` vào lệnh dùng `--test-hub`.

Đọc [kiểm chứng liên nguồn](../UPGRADE-4.8.md). Trước khi dựng ca, lập danh mục độc lập từ requirement, tách bất biến, ghi quyết định chung và thay đổi khi chọn từng phương án. Kiểm tra cả kênh không áp dụng và ca dự phòng. Đối chiếu thay đổi với danh mục đã lưu. Không tự làm mới danh mục để vượt lỗi kiểm tra.
