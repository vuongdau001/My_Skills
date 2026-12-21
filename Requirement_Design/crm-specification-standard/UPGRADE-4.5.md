# Nâng cấp CRM Spec Kit 4.5.1 · CRM-UPGRADE-45

Giữ chín workflow, năm profile, schema và đường dẫn hiện có. Dự án chưa có Domain vẫn dùng được. Không cần chuyển dữ liệu hay cập nhật hàng loạt tài liệu.

1. Đọc [INSTALL](INSTALL.md), kiểm tra phiên bản và thay đổi cục bộ. Chạy thử update từ nguồn riêng, đọc danh sách thay đổi rồi áp dụng cho từng đường dẫn cài đặt. Giữ bản sao lưu ngoài thư mục khám phá skill.
2. Codex và Antigravity cùng dùng đường dẫn repo mặc định. Chỉ cập nhật một lần nếu dùng chung. Chạy doctor riêng cho từng công cụ. Tùy chọn both dành cho Antigravity và Claude. Bản Codex cá nhân cần cập nhật riêng nếu có.
3. Chạy context với --purpose review --focus domain, xem [chuẩn ba cấp](references/domain-knowledge.md) và [ví dụ](references/domain-examples.md). Chạy lint, đối chiếu cảnh báo với nội dung thực tế. Tham chiếu ngược chuyển từ lỗi sang cảnh báo. Liên kết hỏng vẫn là lỗi.
4. Mở phiên mới từng công cụ để kiểm tra nhận diện, phiên bản và workstream. Nếu cần quay lại, khôi phục đúng bản sao của từng đường dẫn. Không thay đổi trạng thái duyệt hoặc dữ liệu dự án khi nâng kit.
