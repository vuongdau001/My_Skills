# Design Test Model · crm-design-test-model

Dựng biến, giả định, nhánh và đối chứng. Dùng [hướng dẫn 4.7](../UPGRADE-4.7.md) và context với mục đích `test`, đúng target và workstream. Kiểm tra revision trước khi thiết kế.

Chọn bảng quyết định cho tổ hợp điều kiện, tập biên cho miền số, chuyển trạng thái cho sự kiện, hoặc dòng thời gian cho dữ liệu thay đổi. Ghi lý do, giả định và tổ hợp loại trừ. Mỗi nhánh nêu điều kiện và một lỗi cần bắt. Đối chiếu lại nguồn theo cả hai chiều, không ép số model cố định.

Trả kết quả review bằng tiếng Việt, ghi nguồn, phần chưa kiểm và bước tiếp theo. Khi được yêu cầu, cung cấp dữ liệu review JSON theo hợp đồng review-2 trong phạm vi được giao. Chạy `kit.py view --view test` để kiểm và trình bày. Tách ý kiến con người và kết quả chạy. Không sửa nguồn, metadata, quyết định hoặc trạng thái phê duyệt trong luồng này.

Khi xuất HTML, dùng duy nhất `kit.py view --view test --format html` trong kit đang cài. Dùng JSON review-2 với category, kind, technique và presentation theo [hợp đồng hiển thị](../UPGRADE-4.7.md). Không tạo mẫu HTML khác hoặc sửa giao diện sau xuất. Nếu trình bày lại snapshot đã đăng ký, thêm `--test-restyle` vào lệnh dùng `--test-hub`.

Đọc [kiểm chứng liên nguồn](../UPGRADE-4.8.md) và [chuẩn viết rõ nghĩa Test Model, Test Case](../UPGRADE-4.8.md#chuẩn-viết-rõ-nghĩa-test-model-test-case-và-luật-kiểm-cấp-phép-kiểm). Dùng nhãn `category`, `kind`, `technique` bằng tiếng Anh chuẩn ISTQB; viết `why`, `variables`, `assumptions` bằng câu tiếng Việt trọn nghĩa. Trước khi dựng ca, lập danh mục độc lập từ requirement, tách bất biến, ghi quyết định chung và thay đổi khi chọn từng phương án. Kiểm tra cả kênh không áp dụng và ca dự phòng. Đối chiếu thay đổi với danh mục đã lưu. Không tự làm mới danh mục để vượt lỗi kiểm tra.

Ghi tập điều kiện cần phủ, đối chiếu từng nhánh và giải thích tổ hợp bị loại trong why hoặc assumptions. Xem [độ phủ và đối chứng](../UPGRADE-4.9.md#coverage).

Đối với biên, phân vùng, chuyển trạng thái, bảng quyết định và pairwise, lập miền từ nguồn trước khi chọn mẫu. Khi có đủ căn cứ, ghi techniqueCoverage theo [dữ liệu đối chứng 4.9.4](../UPGRADE-4.9.md). Nếu các mẫu rải ở nhiều ca, không tự nhận tất cả đã được chạy trong một ca.

Với thiết kế mới, chọn một lỗi triển khai cho từng nhánh. Áp dụng [phản ví dụ 4.9.5](../UPGRADE-4.9.md#phản-ví-dụ-495) cho mỗi kết luận đã chốt. Ghi rõ phần chưa thể đo. Kiểm riêng dữ liệu đọc lại, tác động phụ và quyền theo từng kênh.
