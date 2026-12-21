# CRM Spec Kit 4.6.1

- Kiểm chứng trích dẫn trong phạm vi nguồn, tách `EVIDENCE_VERIFIED` khỏi nhận định `AI_ASSESSED`.
- Ràng buộc AI Review với phiên bản, nội dung Epic, bản đối chiếu và các nguồn liên quan. Yêu cầu bằng chứng khi bỏ cảnh báo.
- Giữ câu hỏi mở khi thiếu quyết định đúng thẩm quyền. Không chuyển tham chiếu có owner sang CAP cha khi thiếu nguồn.

# CRM Spec Kit 4.6.0

- [Context Engine theo lát cắt](UPGRADE-4.6.md): hỗ trợ `--plan`, `--inline-required`, `--compact`, `--budget` và `--query` kèm kiểm tra bao phủ tham chiếu, khử trùng lặp và giữ nguyên hợp đồng `context` mặc định.
- [Tự chủ Mức 1–4, Thin Epic và Đa góc nhìn Review](references/decision-driven-review.md): tích hợp bộ lọc bảy câu hỏi trước khi hỏi Engineer, quy tắc bảo toàn bảy thuộc tính ngữ nghĩa, chú thích `<!-- crm:covers ... -->`, lệnh `view` (`decision` Markdown/HTML, `spec`, `compiled`, `change`) và `sync-meta` (`--init`, `--check`, `--update`) an toàn không mất pin.
- [Ranh giới kiến trúc bốn lớp & Flow Review Model không Hardcode](references/decision-driven-review.md#5-kiến-trúc-bốn-lớp-và-ranh-giới-chống-hardcode-nghiệp-vụ): tách lõi công cụ tổng quát (`OwnerID::LocalRuleID`, trả về `UNVERIFIED` khi thiếu nguồn, `MISSING_FLOW` khi thiếu bước `E03`, 6 tầng ưu tiên trong `Evidence Graph`, kiểm chứng `Flow Integrity` Nhóm A–D, 5 trục trạng thái độc lập và bộ vẽ HTML/SVG `kit_flow_html.py` đi dây vuông góc tránh cắt khối) khỏi tri thức dự án và lớp phân tích ngữ nghĩa `--emit-review-packet` / `--ai-review` có xác thực mã băm cùng trích dẫn nguồn.

# CRM Spec Kit 4.5.1

- [Chuẩn ngôn ngữ và thuật ngữ](references/artifact-writing-standard.md#1-ngôn-ngữ-và-thuật-ngữ): giữ thuật ngữ Tiếng Anh chuẩn cho đối tượng nghiệp vụ, cơ chế dùng chung (`Snapshot`, `Audit Log`), chiều hạch toán (`External` / `Internal`) và đơn vị đo; bỏ cách dịch gượng Hán–Việt.
- [Domain Knowledge](references/domain-knowledge.md#thuật-ngữ-theo-ngữ-cảnh): kiểm chứng schema và payload tích hợp trước khi gộp định danh gần nghĩa; tập trung danh mục `System Role` và `Record Role` tại một đầu mối dùng chung.
- [Thực thi thay đổi đa tầng](references/engineer-guide.md#thực-thi-thay-đổi-đã-giao): đối soát Code vs Spec theo nguyên tắc không bịa nội dung (`Zero Fabrication`) và quét bảo toàn liên kết `#anchor` trước khi sửa lan `01-domain` → `01-capabilities` → `02-epics`.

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
