# Nâng cấp CRM Spec Kit 4.4.0 · CRM-UPGRADE-44

Dùng [INSTALL](INSTALL.md) để kiểm tra thay đổi cục bộ, chạy thử, sao lưu và áp dụng riêng từng bản cài. Không cần chuyển schema, cấu hình, thư mục hoặc tài liệu hiện có. Dự án chưa có Domain vẫn dùng được. Mẫu gộp 4.3 giữ đường dẫn chuyển tiếp.

1. Từ kit, chạy `python3 scripts/kit.py context --repo REPO --workstream p3 --purpose review --focus domain --format json` để lấy [chuẩn](references/domain-knowledge.md), [ví dụ](references/domain-examples.md) và năm mẫu.
2. Thử phân loại các tình huống trong ví dụ. Khi đổi quyền xuất, kiểm Epic. Khi đổi chủ dữ liệu, tra Domain Map và Shared Data. Dùng [lệnh impact và context theo target](UPGRADE-4.3.md) rồi rà cả nơi dùng chưa có liên kết.
3. Chạy lint. Đối chiếu bằng chứng và tám câu hỏi trước khi kết luận. Kiểm cấu trúc và đọc ngữ nghĩa là hai việc riêng.

Muốn quay lại bản trước, dùng bản sao lưu đúng adapter. Việc cài kit không đổi spec, trạng thái kiểm hay phê duyệt.
