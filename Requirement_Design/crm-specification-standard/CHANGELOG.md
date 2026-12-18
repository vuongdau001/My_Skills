# CRM Spec Kit 4.5.0

- Rà Domain ở ba cấp, phân biệt thuật ngữ theo miền, nguồn và hiệu lực giá trị, tác động của vòng đời và nơi định nghĩa chính.
- Lint cảnh báo điều hướng thiếu, mẫu chưa điền và tham chiếu ngược. Liên kết hỏng và anchor không ổn định vẫn là lỗi.
- Đóng gói sạch, kiểm phiên bản, thử cài từng adapter và xuất mã SHA-256. Xem [hướng dẫn nâng cấp](UPGRADE-4.5.md).

# CRM Spec Kit 4.4.0

- [Phân tầng Domain](references/domain-knowledge.md), năm mẫu, tám câu hỏi review và ví dụ thay đổi hỗn hợp trong chín workflow. Giữ schema, gate và đường dẫn cũ. Xem [nâng cấp](UPGRADE-4.4.md).

# CRM Spec Kit 4.3.0

- [Domain Knowledge](references/domain-knowledge.md) theo Bounded Context, context theo liên kết, impact tra ngược khi cần và lint anchor. [Nâng cấp](UPGRADE-4.3.md) giữ tương thích dự án chưa có Domain.

# CRM Spec Kit 4.2.0

- [Phân cấp nội dung](references/content-ownership.md), minh họa Pipeline và kiểm bảo toàn sau sửa.
- [Lệnh overlap](UPGRADE-4.2.md), context theo quan hệ cha con và tùy chọn lint --overlap. Giữ nguyên schema, scoring và gate.

# CRM Spec Kit 4.1.0

- Hai tầng đặc tả Capability và Epic. Chín workflow. Bỏ chức năng tạo Story và Task, delivery mode, ID, template, status và scoring tương ứng.
- [Hướng dẫn viết](references/capability-and-epic-writing-guide.md) và chuỗi ví dụ từ đầu vào đến phân tích thay đổi. Review kiểm bảo toàn ý nghĩa trước khi tinh giản.
- E15 dùng cho đợt giao. Scoring dùng crm-definition-v3. C08 nhận diện Q-CAP. Context hiển thị vị trí các section của CAP cha khi có liên kết.
- [Hướng dẫn chuyển đổi và khôi phục](UPGRADE-4.1.md) áp dụng cho dự án cũ. Giữ nguyên mã C01–C08, E01–E16, nguyên tắc evidence và prototype gate.
