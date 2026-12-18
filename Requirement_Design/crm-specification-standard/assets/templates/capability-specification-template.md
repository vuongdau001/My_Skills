# Mẫu hồ sơ Capability

Tra [Domain Knowledge](../../references/domain-knowledge.md) và đặt liên kết một chiều tại nội dung sử dụng. Giữ điều kiện riêng và ngoại lệ. Không chép cả định nghĩa hoặc tạo mục truy vết ngược.

Viết tình huống C07 trước khi có Epic. Sau phân rã, bổ sung liên kết tới dữ liệu đối chứng E14. Giữ kết quả xuyên nghiệp vụ ở CAP. Rà [các cặp nội dung](../../references/content-ownership.md) trước khi bàn giao.

Khi mới tiếp nhận, viết C01–C04 và câu hỏi C08 trước. Giữ phần chưa rõ ở mức khám phá. Thử che bảng Epic và kiểm xem CAP còn giải thích được vì sao cần xây dựng năng lực này. Xem [ví dụ](../examples/capability-to-epic/02-capability-initial.md).

Khi được giao tách shared model, kiểm nghĩa, đơn vị và ngoại lệ trước khi hợp nhất ở C05. Cập nhật consumer và kiểm tác động theo [hướng dẫn](../../references/engineer-guide.md).

Mã tài liệu: **TPL-CAPABILITY** · Gói CRM 4.5.0 · 18/12/2026

Dùng [catalog C01–C08](../../references/capability-specification-catalog.md) và [chuẩn viết](../../references/artifact-writing-standard.md#nội-dung-tối-giản-và-một-nơi-sở-hữu). Thay hướng dẫn bằng nội dung riêng; không chép template như kết quả đã đạt. Giữ C01–C08, viết đến độ sâu của bước đang xét; không bắt số bảng, ACC hoặc câu hỏi.

Mở đầu: ID/tên, mô tả năng lực ngắn, revision và context cần thiết. Trạng thái xác nhận ghi một lần ở đầu hoặc C08. Không đưa nhật ký chỉnh sửa vào nội dung hiện hành.

## C01 — Nguồn và vấn đề

Ai gặp vấn đề gì, nguồn/locator, rationale vì sao cần Capability này và sponsor/authority hoặc gap. Phân biệt nguồn với đề xuất; không viết rule chi tiết.

## C02 — Outcome và cách đánh giá

Kết quả mong muốn, nhóm được đánh giá và phương pháp đánh giá tổng quát; dẫn C07 cho hành trình chứng minh. Phân biệt nghiệm thu sản phẩm với lợi ích sau sử dụng. Không tạo KPI để đủ mẫu; nếu lợi ích/hợp đồng chưa rõ thì giữ câu hỏi tại C08. Chỉ số đã chọn cần đơn vị, target, kỳ đo và người phụ trách hoặc gap tương ứng.

## C03 — Bên liên quan nghiệp vụ

Mô tả một tình huống từ lúc phát sinh nhu cầu tới lúc các bên có kết quả. Nhóm sử dụng, hưởng lợi, vận hành hoặc chịu tác động và quyền lợi cần bảo vệ. Dẫn actor tại Epic, thẩm quyền tại C08; không chép ma trận permission hoặc RACI dự án.

## C04 — Phạm vi và ranh giới

Trong/ngoài phạm vi, phần chưa cam kết giao, ranh giới với năng lực khác và ASM/CST ảnh hưởng. Dependency thuộc nơi khác vẫn phải được nhận diện; giới hạn authoring khác phạm vi sản phẩm.

## C05 — Requirement và kiểm soát dùng chung

Nghĩa vụ cần thống nhất xuyên Epic, nơi định nghĩa và nơi áp dụng. Dẫn hồ sơ sở hữu theo [chính sách liên kết](../../references/revision-and-change-impact.md#liên-kết-cấu-trúc-dependency-và-bằng-chứng); không chép rule/field/API thành định nghĩa cạnh tranh. CTL là nhãn cục bộ tùy chọn.

## C06 — Phân bổ Epic và dependency

Đi từ outcome tới mục tiêu độc lập, nêu lý do gộp hoặc tách. Đối chiếu từng phần nguồn với Epic hoặc gap; rationale phân cấp và ranh giới từng mục tiêu. Có thể gộp nguồn vào bảng Epic, nhưng giữ rõ nguồn tách nhiều nơi và phần chưa nhận. Dependency ghi bên cung cấp, đầu ra, capacity/mốc sơ bộ khi có; chưa có thì giữ gap. Quan hệ cấu trúc không pin revision/hash hai chiều.

## C07 — Tình huống nghiệm thu liên Epic

Mỗi tình huống giữ mã ổn định, bối cảnh → hành trình xuyên Epic → kết quả phối hợp quan sát được; dẫn outcome, nơi phối hợp và điểm mở. Không lặp nhu cầu C02, AC cục bộ hoặc cơ chế triển khai. Chọn bảng hoặc mục ngắn theo độ dễ đọc; không mặc định số tình huống. Tiêu chí đề xuất khác kết quả đã nghiệm thu.

## C08 — Quyết định, revision áp dụng và bàn giao

Trạng thái xác nhận theo scope/revision nếu chưa có ở đầu. Quyết định/điểm mở ghi kết luận hoặc câu hỏi, căn cứ, nơi sở hữu, bên cần xác nhận và tác động. Khi đã có kết luận, lưu ở nơi sở hữu với evidence; không tự đóng thay BA.

Điều kiện riêng còn chặn chỉ ghi khi chưa thể hiện đủ trong bảng điểm mở. Dẫn policy cho gate chung và hồ sơ review cho kết quả đánh giá; không nhúng mặc định bảng tự kiểm C01–C08/Q01–Q07 hoặc lịch sử chỉnh sửa.

Kết thúc bằng [metadata](artifact-metadata-template.md); tuân [hồ sơ hiện hành](../../references/current-state-and-history.md), không tạo báo cáo theo lần chạy.
