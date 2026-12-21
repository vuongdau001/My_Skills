# Nâng cấp CRM Spec Kit 4.6.1 · CRM-UPGRADE-46

Giữ nguyên chín workflow, năm profile, schema metadata và toàn bộ đường dẫn hiện có. Tuân thủ nguyên tắc: **Kit sở hữu phương pháp và cơ chế kiểm chứng; dự án sở hữu tri thức nghiệp vụ; AI khai thác và suy luận; con người giữ quyền quyết định.**

1. Đọc [INSTALL](INSTALL.md), chạy thử `update` ở chế độ xem trước từ thư mục nguồn tin cậy, đối chiếu danh sách tệp thay đổi rồi áp dụng với `--apply` để giữ bản sao lưu ngoài thư mục khám phá skill.
2. Context Engine hỗ trợ lập kế hoạch lát cắt theo mục đích qua `kit.py context --plan`, nhúng trực tiếp qua `--inline-required --compact`, giới hạn ngân sách qua `--budget` và truy vấn theo yêu cầu tự nhiên kèm kiểm tra pin/anchor ngược qua `--query`. Lệnh `context` mặc định giữ nguyên hợp đồng đầu ra cũ.
3. Khi soạn mới hoặc chỉnh lý Epic theo [chuẩn tự chủ, ranh giới kiến trúc và Thin Epic](references/decision-driven-review.md), bảo toàn bảy thuộc tính ngữ nghĩa, định danh cục bộ theo chủ sở hữu `OwnerID::LocalRuleID`, và dùng chú thích định vị `<!-- crm:covers ... -->` tương thích ngược trong `lint`, `overlap` và `view`.
4. Dùng `kit.py view --view decision` (`--format markdown|html|json`, kèm `--emit-review-packet` và `--ai-review` khi kết hợp phân tích ngữ nghĩa của AI) để duyệt thiết kế trực quan theo sơ đồ luồng mà không bịa bước hay căn cứ khi thiếu nguồn (`MISSING_FLOW`, `UNVERIFIED`); dùng `--view spec|compiled|change` và `kit.py sync-meta --init|--check|--update` để phục vụ đọc, bàn giao và đồng bộ Metadata an toàn.

5. Từ 4.6.1, xuất lại gói AI Review cũ bằng `--emit-review-packet` trước khi dùng `--ai-review`. Đối chiếu [hợp đồng review](references/decision-driven-review.md) để cập nhật trường bắt buộc, trích dẫn và cách bỏ cảnh báo. Không cần chuyển đổi metadata Epic.
