# Tạo cơ hội khi khách hàng đã có dự án A

Ví dụ rút từ CAP-CRM-004 và EPIC-CRM-027. Dùng để luyện review, không làm căn cứ nghiệp vụ cho dự án khác.

## Khi chưa có Epic

AM cần theo dõi nhu cầu B dù đang thương thảo A. Sau khi tạo B, AM và Lead phải nhận ra từng cơ hội trong danh mục. Đội triển khai phải lần được WO Sale về đúng B. A vẫn nguyên vẹn. Đó là bối cảnh C01 và tình huống nghiệm thu C07. CTL11 ở C05 giữ quy định mỗi cơ hội tạo thành công qua form hoặc Import có đúng một WO Sale tự sinh.

## Sau khi phân rã

Trước khi rà, ACC01, OUT01 và AC-310 cùng liệt kê Customer, Host, BU, giai đoạn, giá trị và quý. Nếu thêm một trường, ba danh sách có thể lệch.

- ACC01 giữ kết quả xuyên danh mục, chi tiết, WO và Dashboard. Dùng dữ liệu đã kiểm ở AC-310 để đối chiếu tại các điểm nhận trường tương ứng.
- STP04 dẫn DT01 khi gửi. DT01 tách nghi trùng nghiệp vụ khỏi gửi lại. BR-238 bảo đảm cùng lần tạo đã ghi thành công chỉ sinh một Pipeline. BR-240 dẫn CTL11 và bổ sung cách liên kết WO theo mã.
- OUT01 giữ kết quả người dùng tra lại được B cùng WO, A giữ nguyên. E06 định nghĩa từng trường. AC-310 kiểm giá trị đã lưu và định danh.
- AC-316 chủ động ngắt phản hồi sau khi CRM ghi B. Ghi lại mã từ CRM, gửi lại, kiểm chỉ có A và B, mã B giữ nguyên, WO của A không đổi và B có đúng một WO Sale. Giữ phép đếm dù CTL11 đã nêu số lượng. Không suy từ trùng tên dự án rằng đây là lần gửi lại.

## Thử đổi quy định

Giả sử Business đổi thời điểm sinh WO. Kiểm CTL11 trước, sau đó rà thời điểm bàn giao của cả tạo tay và Import, kết quả cuối, nhánh lỗi, liên kết WO và các ca kiểm. Phân biệt sửa định nghĩa với cập nhật hệ quả. Không áp dụng giả định vào spec. Nếu cách nhận diện lần gửi còn mở, giữ câu hỏi tại Epic.
