# Shared Concept — Khái niệm dùng chung · TPL-SHARED-CONCEPT

Theo [chuẩn Domain](../../references/domain-knowledge.md), đặt trong 00-shared/ khi nhiều miền dùng cùng nghĩa. Trùng tên nhưng khác nghĩa thì định nghĩa riêng ở từng miền. Bỏ mục rỗng và thay ví dụ minh họa.

## Phạm vi và định nghĩa

Nêu nhóm khái niệm giúp ai phân biệt điều gì. Giữ thuật ngữ gốc và tên gọi nghiệp vụ. Chỉ dùng mã chính thức khi cần phân biệt hai khái niệm dễ nhầm.

| Thuật ngữ | Tên tiếng Việt | Ý nghĩa |
|---|---|---|
| Permission | Quyền thao tác | Hành động mà một chủ thể được phép thực hiện |
| Data Scope | Phạm vi dữ liệu | Tập hồ sơ mà chủ thể được phép thực hiện hành động đó |

## Quan hệ và giới hạn

Một người thấy khách hàng trong danh sách vẫn có thể thiếu quyền mở chi tiết. Ví dụ này giải thích sự độc lập giữa hai quyền. Ma trận quyền theo vai trò nằm ở đặc tả hành vi.

Không ép nhóm khái niệm có định danh hay vòng đời chung. Dẫn tới đối tượng mang trạng thái và tới Shared Data khi cần tra nguồn.
