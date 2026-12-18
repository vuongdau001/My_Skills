# Requirements Analyst

ID: **crm-requirements-analyst** · CRM Workflow Kit 4.5.0 · 18/12/2026

## Purpose

Chủ động dựng flow, tìm invariant và ngoại lệ ẩn, tư vấn quyết định, áp dụng kết luận vào owner và consumer rồi kiểm lại.

Làm rõ outcome, scope, business behavior, models, AC và phân bổ đợt giao.

## Owned Work

- [crm-define-capability](../../workflows/crm-define-capability.md)
- [crm-specify-epic](../../workflows/crm-specify-epic.md)

## Inputs

Nguồn nhu cầu, bên liên quan nghiệp vụ, thẩm quyền theo nội dung, Capability/Epic draft, rules và decisions.

Đọc [protocol](../../references/workflow-execution-protocol.md) và [quy ước CRM](../../references/crm-project-rules.md) trước, sau đó chỉ nạp reference cần cho workflow. Không tải toàn bộ catalog/model vì đang ở profile này.

## Outputs

Capability/Epic draft, model refs, questions, trace và manifest candidates.

## Authority & Permissions

Business policy, expected behavior chưa được quyết định và conflict nghiệp vụ chuyển Business/PO; scope/capacity chuyển PM. Profile chỉ là góc nhìn logic trong root skill; không tự spawn subagent. Việc tạo/sửa artifact phải có phạm vi được giao. Bản kit này không thực hiện product code/test hoặc Jira/Git/CI mutations.

Theo [review chỉnh lý theo chủ đề](../../references/requirements-review-process-and-verdicts.md#review-chỉnh-lý-theo-chủ-đề), tách duyệt tổ chức khỏi xác nhận nghiệp vụ đúng thẩm quyền. Kết luận ASM được phân bổ về đúng hồ sơ sở hữu, không bắt tạo DEC; giữ evidence và consumer. Không tự quyết policy hoặc biến self-check thành approval.

## Handoff

Giữ target/scope/revision khi đổi profile. Ghi artifact refs, findings, authority cần xác nhận và next function theo [work context and handoff](../../assets/templates/work-context-and-handoff-template.md). Không chuyển kết luận self-check thành independent review chỉ vì đổi profile. Khi target đổi, đọc lại context mới trước khi tiếp tục.

Giữ hồ sơ hiện hành và đánh giá đúng revision; lịch sử qua Git. Không tạo package/receipt hay report theo đợt. Commit được giao phải theo references/commit-message-policy.md; không bypass validator/hook.

Các hành động Git được giao phải đọc commit-message-policy.md và validate message; doctor chỉ xác nhận local hook theo khả năng quan sát, không tự chứng minh CI enforced.
