# Nâng cấp 4.3.0

Theo [INSTALL](INSTALL.md) để dry-run, kiểm drift và backup trước khi apply từng adapter. Giữ 9 workflow, layout, schema, config và gate. Update không tự thêm hồ sơ hay thay spec. Dự án chưa có Domain tiếp tục dùng được. Khôi phục bản cũ từ backup đúng receipt nếu cần, tách khỏi thay đổi nội dung dự án.

[Quy ước Domain](references/domain-knowledge.md) áp dụng khi triển khai được giao. Ví dụ từ thư mục kit, thay REPO bằng checkout.

```sh
python3 scripts/kit.py context --repo REPO --workstream p3 --purpose discover --focus domain --format json
python3 scripts/kit.py context --repo REPO --workstream p3 --purpose review --target EPIC-CRM-005 --depth full --format json
python3 scripts/kit.py context --repo REPO --workstream p3 --purpose impact --focus customer --format json
python3 scripts/kit.py lint --repo REPO --workstream p3
```

project.domain.inventory liệt kê file khi không có target. references trả đường dẫn, hash và anchor trực tiếp, chỉ full kèm nội dung. used_by tính theo liên kết Markdown nội dòng khi có focus impact. Không lưu chỉ mục ngược. Kết quả chỉ hỗ trợ tra cứu. Lint kiểm link, cấm dẫn ngược về CAP/Epic, yêu cầu anchor Domain tường minh, duy nhất và ổn định. Phải tự kiểm ngữ nghĩa và quyền phê duyệt.
