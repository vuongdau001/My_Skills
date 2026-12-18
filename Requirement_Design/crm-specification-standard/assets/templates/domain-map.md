# Domain Map — Bản đồ miền · TPL-DOMAIN-MAP

Theo [chuẩn Domain](../../references/domain-knowledge.md), tạo domain-map.md khi được giao lập bản đồ. Chọn mục phù hợp và thay ví dụ bằng dữ liệu có căn cứ.

## Phạm vi và ngôn ngữ

Một miền xác định nơi thuật ngữ và quy tắc có cùng nghĩa. Một chức năng có thể sử dụng nhiều miền.

## Trách nhiệm

| Bounded Context | Quyết định thuộc miền | Giới hạn trách nhiệm |
|---|---|---|
| Sales Opportunity | Ý nghĩa và vòng đời của cơ hội | Customer Relationship sở hữu trạng thái khách hàng |

## Quan hệ trong sản phẩm

Ghi bên cung cấp → dữ kiện → bên sử dụng. Khi cần sơ đồ, giải thích chiều mũi tên và đánh dấu quan hệ dự kiến. Dẫn đến concept sở hữu. Không biến sơ đồ thành trình tự xử lý.

## Hệ thống ngoài

Nêu ranh giới sở hữu và chiều trao đổi. Dẫn tới Shared Data để tra nguồn và hiệu lực. Giữ giả thuyết đầu tư, phương án kiến trúc và danh sách nơi dùng ngoài bản đồ.

Rà từ từng khái niệm trở về sơ đồ để phát hiện chiều trao đổi còn thiếu. Với thay đổi vòng đời, ghi bên quyết định và bên nhận dữ kiện. Phân biệt quan hệ đã xác nhận với ảnh hưởng còn mở.
