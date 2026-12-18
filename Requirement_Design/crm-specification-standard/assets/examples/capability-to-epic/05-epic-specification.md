# 5. Trích Epic ghi nhận cơ hội

## E01 Mục tiêu

AM muốn ghi nhận B để theo dõi riêng với A. Phần này thực hiện O1. Nghiệp vụ sửa A thuộc mục tiêu khác.

## E03 Use Case

Khách hàng đã có A. AM có quyền nhập B và gửi yêu cầu. Hệ thống kiểm dữ liệu và phân loại yêu cầu theo quy tắc bên dưới. Khi hợp lệ, lưu B rồi trả định danh. Nếu mất phản hồi, xác định kết quả lần ghi trước khi quyết định xử lý tiếp.

## E05 Quy tắc

Hai nhu cầu có thể cùng khách hàng. Đề xuất phân biệt lần tạo mới và lần gửi lại của cùng lần tạo. Gửi lại cùng yêu cầu đã thành công chỉ được có một kết quả ghi.

## E14 Nghiệm thu dự kiến

1. Tạo B thành công. Đọc lại A và B. Hai định danh khác nhau, giá trị A giữ nguyên.
2. Ngắt phản hồi sau khi lưu B rồi gửi lại cùng yêu cầu. Kiểm chỉ có một B. Ca này phụ thuộc quyết định nhận diện yêu cầu.

## E16 Điểm còn mở

Cách phát hiện gửi lại, thời hạn nhận diện và chính sách cảnh báo trùng cần xác nhận. Không mặc định dùng tên cơ hội làm khóa.

[Bước tiếp theo](06-review-and-refinement.md)
