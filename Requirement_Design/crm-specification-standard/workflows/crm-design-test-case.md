# Design Test Case · crm-design-test-case

Thiết kế ca từ nhánh và liên kết kỳ vọng với nguồn. Dùng [hướng dẫn 4.7](../UPGRADE-4.7.md) và context với mục đích `test`, đúng target và workstream. Kiểm tra revision trước khi thiết kế.

Với từng nhánh, ghi dữ liệu đối chứng, quyền, tiền điều kiện, thao tác, phục hồi và kết quả quan sát được. Theo [chuẩn rõ ràng cho từng Test Case](../UPGRADE-4.7.md#chuẩn-rõ-ràng-cho-từng-test-case), `setup` phải nêu rõ màn hình/URL/khối nghiệp vụ và điều kiện tài khoản/dữ liệu, còn `action` phải ghi từng bước đánh số theo thứ tự (mỗi bước trên một dòng riêng). Mỗi phép kiểm có ID riêng và một nghĩa vụ. Thử bỏ một phép kiểm rồi chỉ ra lỗi nào sẽ lọt. Tách câu hỏi chờ chốt. Không tự suy hành vi từ giao diện hiện tại.

Trả kết quả review bằng tiếng Việt, ghi nguồn, phần chưa kiểm và bước tiếp theo. Khi được yêu cầu, cung cấp dữ liệu review JSON theo hợp đồng review-2 trong phạm vi được giao. Chạy `kit.py view --view test` để kiểm và trình bày. Tách ý kiến con người và kết quả chạy. Không sửa nguồn, metadata, quyết định hoặc trạng thái phê duyệt trong luồng này.

Khi xuất HTML, dùng duy nhất `kit.py view --view test --format html` trong kit đang cài. Dùng JSON review-2 với category, kind, technique và presentation theo [hợp đồng hiển thị](../UPGRADE-4.7.md). Không tạo mẫu HTML khác hoặc sửa giao diện sau xuất. Nếu trình bày lại snapshot đã đăng ký, thêm `--test-restyle` vào lệnh dùng `--test-hub`.

Đọc [kiểm chứng liên nguồn](../UPGRADE-4.8.md). Trước khi dựng ca, lập danh mục độc lập từ requirement, tách bất biến, ghi quyết định chung và thay đổi khi chọn từng phương án. Kiểm tra cả kênh không áp dụng và ca dự phòng. Đối chiếu thay đổi với danh mục đã lưu. Không tự làm mới danh mục để vượt lỗi kiểm tra.

Với hồ sơ mới dùng [phạm vi bằng chứng từng phép kiểm](../UPGRADE-4.8.md#phạm-vi-bằng-chứng-từng-phép-kiểm) và run-3. Tách riêng UI, API, dữ liệu lưu và tích hợp khi chúng có thể cho kết luận khác nhau. Giữ lại baseline và các lượt chạy khi dựng lại báo cáo.

Áp dụng [định danh và đối chiếu bằng chứng run-3](../UPGRADE-4.8.md#định-danh-và-đối-chiếu-bằng-chứng-run-3). Xác minh riêng runId, environment, ca và phép kiểm. Không dùng chung khóa cho đầu vào và đầu ra.
