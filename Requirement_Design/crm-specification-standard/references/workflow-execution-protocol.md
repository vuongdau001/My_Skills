# Workflow Execution Protocol

ID: CRM-WORKFLOW-PROTOCOL · CRM Workflow Kit 4.5.0 · 18/12/2026

## Purpose & Routing

Tự phối hợp các function của [SKILL](../SKILL.md). Status/next step là [hướng dẫn chung](conversational-status-and-next-step.md), không function riêng. Không dùng workflow đã bỏ để tạo package/report/pilot. Khi user đang giao authoring và hỏi status, trả lời ngắn rồi tiếp tục scope đã giao.

Một yêu cầu có thể đi qua assess → author → check → sửa và kiểm lại. Review/check đơn thuần giữ ranh giới đọc. Khi đã được giao “rà soát và sửa” hoặc “triển khai theo đề xuất”, tiếp tục trong phạm vi đó, không hỏi lại từng thao tác. Dùng [hướng dẫn thực thi](engineer-guide.md) cho chọn owner, lan truyền quyết định, phản ví dụ và căn cứ Dev/QA. Không cần tạo agent mới.

## Work Context & Resume

Đọc config, spec_root instructions và canonical artifacts. Context gồm function, workstream, target ID/kind, selected scope, revision hiện hành, nguồn, quyền đọc/sửa và gaps. Không lưu active target hoặc checkpoint theo lượt. Chat chỉ giúp tìm nguồn, không thay nội dung hiện hành.

Nguồn function list/WBS/estimation và allocation áp dụng [scope checkpoint](source-scope-and-decomposition-checkpoint.md). Không biến số dòng nguồn thành số Epic đã được duyệt. Resume đọc lại target/dependency để phát hiện stale evidence; không suy approval từ tracker cũ.

Khi xử lý nguồn, đọc [tri thức và evidence](knowledge-records-and-evidence.md) và kiểm tra cả ghi chú trong thư mục nguồn đã cấu hình. Không sửa nguồn read-only. Dùng artifact_paths do config chỉ định. Áp dụng đúng phạm vi và thẩm quyền khi tiếp nhận câu trả lời. Đánh dấu nguồn chưa xem hoặc thiếu quyền, không mặc định đã được phê duyệt. Khi context tối giản, đọc thêm workflow và quy tắc chuyên biệt trước thực thi.

## Verbs & Write Boundaries

| Verb | Được ghi khi được giao | Giới hạn |
|---|---|---|
| setup/define/specify/design/prepare | Artifact canonical hiện hành trong scope | Không tự approve hoặc mở rộng business policy |
| review/check | Kết quả hiện hành theo target/scope, findings và witness | Không sửa source target đang kiểm |
| assess | Impact assessment và correction/revalidation plan hiện hành | Không tự áp dụng proposed change vào spec |

Read-only/status trả chat. Sửa target bằng workflow tác giả riêng khi được giao. Không tự commit/merge/push, post comment, tạo ticket hoặc thao tác CI. Prototype author được ghi HTML/CSS/JS fixture trong category được giao; product code và QA runtime thuộc tuyến khác.

## Lưu kết quả review

Review/check/assessment mặc định trả kết quả trong chat, gồm scope/revision, findings, evidence đã xem và phần chưa kiểm. Yêu cầu review/check không tự cấp quyền tạo hoặc cập nhật file review/assessment, kể cả khi thư mục reviews đã tồn tại. Chỉ lưu khi người dùng yêu cầu rõ hoặc giao thực hiện policy dự án có yêu cầu lưu; dùng vị trí hiện hành được chỉ định và không tự tạo thư mục. Kết quả trong chat không thay evidence lưu bền mà gate/approval thực tế yêu cầu; thiếu evidence thì báo thiếu, không tự tạo file để qua gate. Giữ nguyên file review cũ và các tham chiếu khi update kit.

## Review & Gate Semantics

Dùng verdict Đạt/Không đạt/Chưa kiểm/N/A theo target/scope/revision. Full review xét catalog và Q01–Q07. Thiếu input/authority ghi Chưa kiểm; có counterexample/gap ghi Không đạt; N/A có lý do. Không lấy điểm trung bình để bù blocker.

Tự chuyển profile vẫn là self-check, không independent review. Approval, QA verdict, PM closure và Business acceptance phải có evidence thật. Kit lint/validator không thay thẩm quyền hoặc runtime. Readiness kiểm trực tiếp hồ sơ/revision/dependency hiện hành; không có gate chuẩn bị Baseline package hoặc merge bắt buộc mặc định. Policy dự án yêu cầu external action thì kiểm evidence thật.

Khi được giao chỉnh lý nhiều hồ sơ, dùng [review theo chủ đề](requirements-review-process-and-verdicts.md#review-chỉnh-lý-theo-chủ-đề): mệnh đề → đích → giữ/tách/gộp/xóa → lý do → consumer/AC → căn cứ còn thiếu; chốt câu chữ đích trước authoring. Duyệt tổ chức/phạm vi khác xác nhận nghiệp vụ đúng authority. Không hỏi lại xác nhận hợp lệ; tiếp tục phần độc lập, không áp quy trình dài cho sửa nhỏ không đổi nghĩa.

## Artifact Writing

Áp dụng [writing standard](artifact-writing-standard.md), schema/IDs/catalog và [current-state policy](current-state-and-history.md). Mỗi đối tượng giữ một ID/path; mỗi target/scope review có một kết quả hiện hành. Không tạo file theo đợt/r1/r2 hoặc nối timeline. Lịch sử thay đổi qua Git khi commit được giao; lý do lựa chọn hiện hành có căn cứ giữ trong hồ sơ; không tự commit để giả lập persistence.

Giữ business content rõ trước metadata; tiếng Việt đầy đủ, links có nhãn có nghĩa và heading Unicode NFC. Không thay source/gate semantics bằng format đẹp. Evidence cũ không áp dụng cho target đổi; review lại, không refresh hash để giữ verdict.

## Output & Handoff

Trả output/artifact refs, function/target/scope/revision, observed checks, gaps, missing authority và next action theo độ sâu nhiệm vụ. Không bắt form dài cho recap. Handoff là refs tới dữ liệu hiện hành; không sinh checkpoint/history artifact sau mỗi lượt.

Phân biệt output prepared, review performed, authority approved và actual action confirmed. Khi commit được giao, đọc [commit policy](commit-message-policy.md), inspect staged diff, validate message và kiểm message thực tế sau commit. Không bypass hooks/CI hoặc ghi Validation không có evidence. Không tự bật hook/remote gate chỉ vì vừa author spec.
