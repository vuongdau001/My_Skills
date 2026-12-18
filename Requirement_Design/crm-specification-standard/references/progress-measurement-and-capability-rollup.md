# Đo tiến độ phân tích, triển khai và tổng hợp lên Capability

Mã tài liệu: **CRM-MEASUREMENT** · Gói CRM 1.3.1 · 03/11/2026

**Đọc khi:** PM báo cáo, lập ready buffer hoặc kiểm scope đã bàn giao. **Đầu vào:** scope register/revision, C/E review records, artifact/revision refs, snapshot nguồn trạng thái do project chỉ định và acceptance evidence. **Đầu ra:** câu trả lời theo yêu cầu có thời điểm, mẫu số, nguồn và gaps; không lưu report/snapshot file.

Báo Epic theo Use Case và từng revision áp dụng. Tách scope đã nghiệm thu khỏi delta đang làm. Nếu các đợt cùng chạy, ghi Epic/scenario đã tính và phần giao nhau để rollup chỉ đếm mỗi phần bàn giao một lần. [Vòng đời Epic](epic-use-case-policy.md#danh-tính-phạm-vi-và-evidence).

## Đơn vị đo và dữ liệu nguồn

Giữ riêng ba mặt: phân tích/thiết kế, triển khai, nghiệm thu. Không tạo một “% hoàn thành Capability” trộn ba mặt này. Tài liệu Git giữ scope/policy/revision áp dụng; trạng thái động lấy từ nguồn canonical do project chỉ định (Jira hoặc state/engine), cùng snapshot time. Thiếu access/snapshot phải ghi Unknown, không dùng trạng thái cũ như hiện tại.

Scope unit là phần phạm vi có ID, outcome/in-out và Epic nhận trách nhiệm trong Capability allocation, có thể revision áp dụng riêng khi thật sự độc lập. Nó không phải issue type mới. Định nghĩa unit trước khi báo cáo; không tách nhỏ unit đã đạt để làm đẹp số. Nếu scope chưa phân rã đủ, báo phần chưa xác định thay vì tuyên bố đã bao phủ toàn Capability. [Mẫu Capability](../assets/templates/capability-specification-template.md).

Readiness record theo từng E01–E16 áp dụng: target + selected scope + revision + item ID/tên + work signal + applicability + review verdict + output/evidence + owner/reviewer + due/blocker. Work signal Chưa làm/Đang làm/Chờ review/Đã xác nhận khác verdict Chưa kiểm/Không đạt/Đạt/N/A. Đã xác nhận phải có verdict/revision/evidence hợp lệ, không suy từ status nguồn động.

## Chỉ số và cách tính

| Chỉ số | Định nghĩa/cách tính | Cách đọc và điều kiện |
|---|---|---|
| Review coverage | R_pass / R_app; R_app là số hạng mục áp dụng đã xác định; R_pass là phần đã review Đạt đúng revision | Báo riêng N/A và applicability còn Unknown. R_app=0 → N/A, không 100%. Đây là coverage review, không % effort/sản phẩm |
| Gap/blocker | Số finding/câu hỏi chặn còn mở, theo scope/owner; liệt kê E IDs | Một blocker quan trọng vẫn chặn gate dù coverage cao; không lấy trung bình |
| revision áp dụng coverage theo unit | Danh sách B/M scope units: B có revision áp dụng hợp lệ phủ đúng unit, M là units hiện hành được định nghĩa | Báo số lượng và tên units, không gọi B/M là % giá trị; unit partial chưa vào B, ghi phần đã được sử dụng riêng |
| Sẵn sàng và triển khai | Đếm Epic theo phạm vi, trạng thái và bằng chứng kiểm chứng. | Báo rõ phần triển khai dở dang. |
| Review age / blocker age | Review age = snapshot − lúc gửi đủ input để review; blocker age = snapshot − lúc blocker mở | Mặc định báo elapsed giờ liên tục và timestamp/timezone. Nếu POL-REVIEW/BLOCKER chọn working clock thì dùng calendar đã duyệt, ghi rõ. Chưa có threshold không gán overdue màu đỏ giả |
| Acceptance coverage | Số AC Epic/Capability áp dụng đã kiểm đạt / tổng AC áp dụng của scope revision, kèm unknown và evidence build | Chỉ là coverage acceptance; Capability Accepted còn cần Business quyết định và full scope, không tự suy từ tỷ lệ |

Status từ nguồn canonical và evidence không khớp thì báo discrepancy, không tự sửa ticket hay tính là đã đạt. Unknown scope/applicability/estimate phải hiển thị cạnh chỉ số, không lặng lẽ bỏ khỏi mẫu số. Evidence bị thay revision invalidate thì chuyển về chưa xác nhận cho revision mới.

## Quy tắc tổng hợp lên Capability

1. Chốt Capability revision, scope units/Epic allocation và snapshot time. Liệt kê gaps chưa phân bổ, units partial và thay đổi scope trong kỳ.
2. Với phân tích: tổng hợp readiness theo `(Epic, selected scope, item ID, revision)` và list blocker. Cùng E07 ở hai scope có thể là hai review units; không nhập làm một, cũng không gọi hai lần review là hai requirement.
3. Với revision áp dụng: đối chiếu từng scope unit với manifest/commit và shared rules; chỉ full coverage đã duyệt mới vào B. Một unit nhiều revision áp dụng refs vẫn đếm một lần.
4. Với triển khai, đếm mỗi Epic một lần theo ID. Tách đợt giao khỏi đơn vị đếm và tránh cộng lặp effort dùng chung.
5. Với nghiệm thu: kiểm AC/luồng liên Epic và quyết định Business. Epic Done không đủ nếu cross-Epic flow hoặc acceptance còn thiếu. Lợi ích sau sử dụng báo riêng, không suy từ Capability Accepted.
6. So kỳ trước: scope added/removed/split/merged, thay estimate và revision áp dụng revision phải hiển thị. Không silently giảm denominator khi cancel; chỉ loại khỏi scope hiện hành sau quyết định thay scope hợp lệ, giữ lịch sử và chênh lệch.

Không lấy trung bình phần trăm của các Epic khác kích thước. Mặc định báo counts + trạng thái từng scope. Nếu cần tỷ lệ effort có điều kiện như bảng; trọng số/đơn vị phải được chốt trước và không đổi để làm đẹp báo cáo.

## Ví dụ tính — giả định minh họa

Epic có 16 hạng mục: 14 áp dụng, 2 N/A được xác nhận; 12 hạng mục Đạt, 2 Không đạt tại E05/E07. Báo **12/14 review đạt, 2 N/A, 2 gap chặn**; không báo Epic hoàn thành 86%. Nếu có thêm applicability Unknown phải hiện riêng, không gọi scope đã review đầy đủ.

Capability có 3 scope units được định nghĩa: manual đã được sử dụng đầy đủ; import mới revision áp dụng một phần; migration chưa revision áp dụng. Báo **1/3 units full revision áp dụng**, ghi phần import đã chốt; không nói 33% effort hoặc giá trị.

Ví dụ 5 Epic trong phạm vi, 2 đã nghiệm thu, 2 đang thực hiện và 1 chưa bắt đầu. Báo 2/5 Epic đã nghiệm thu. Kiểm các hành trình C07 riêng.

## Kiểm báo cáo trước gửi

PM/BA đối soát scope/version/mẫu số; Dev/QA xác nhận evidence và blockers phần mình. Thử truy ngược mỗi số tới danh sách ID; so với kỳ trước; kiểm không đếm lặp/cancel/unknown. Đạt khi số tái tính được và ý nghĩa đúng; thiếu nguồn ghi chưa xác minh, có mismatch ghi finding. Báo cáo không tự cấp quyền chuyển gate.

Liên quan: [Jira/status](delivery-status-evidence.md), [policy/clock/escalation](project-policy-register.md), [gate](readiness-completion-and-approval-gates.md).

## Chỉ số hoàn thiện phân tích tùy mục đích

Khi user cần mức độ đã rõ trước khi review hoàn tất, dùng [definition maturity scoring](definition-maturity-scoring.md). Chỉ số ordinal 0–3 không thay review coverage hoặc verdict. Rollup catalog và canonical requirements tách ledger, không trung bình phần trăm Epic để gọi % hoàn thành dự án. Scope/revision/mẫu số, Unknown/N/A và blockers luôn đi cùng số. Không tự áp ngưỡng Ready.
