# Shared Data — Dữ liệu dùng chung · TPL-SHARED-DATA

Theo [chuẩn Domain](../../references/domain-knowledge.md), dùng cho 00-shared/shared-data.md. Chọn các mục có dữ liệu thực. Tách trao đổi nội bộ, danh mục, nguồn ngoài và chuyển quyền sở hữu khi hữu ích.

## Nguồn và hiệu lực

| Dữ liệu | Nguồn chuẩn | Bên quản lý giá trị | Bên sử dụng | Hiệu lực và giới hạn |
|---|---|---|---|---|
| Thị trường trên hồ sơ khách hàng | Miền quan hệ khách hàng | Miền quản lý hồ sơ chọn từ danh mục | Miền cơ hội | Còn mở cách phản ánh thay đổi sau khi lập cơ hội |

Tách quyền quản trị danh mục khỏi trách nhiệm ghi giá trị trên hồ sơ. Phân biệt giá trị hiện hành (`Current Value`), giá trị chốt tại mốc sự kiện (`Snapshot`) và giá trị theo kỳ hiệu lực (`Effective-dated`). Chỉ chọn khi có căn cứ.

## Định danh và chuyển quyền

Phân biệt khóa nhận biết, dấu hiệu tìm ứng viên và liên kết đã xác lập. Nếu có chuyển đổi, nêu nguồn trước và sau mốc chuyển. Với điểm mở, ghi điều chưa rõ về nghĩa hoặc thẩm quyền. Giữ chính sách xử lý lỗi, điều kiện lưu, quyền từng chức năng và hợp đồng kỹ thuật ở tài liệu sở hữu.

Khi điền bảng, xác định riêng nguồn gợi ý, bên quyết định nghĩa chuẩn và người được sửa giá trị trên hồ sơ. Ghi rõ bên sử dụng và hiệu lực khi nguồn đổi. Nếu cùng tên nhưng khác nghĩa hoặc nguồn, tách dòng theo ngữ cảnh.
