# Check Handoff

ID: **crm-check-handoff** · CRM Workflow Kit 4.5.0 · 18/12/2026

Function: **`crm-check-handoff`** · Agent: **[Quality Reviewer](../agents/profiles/crm-quality-reviewer.md)**
Supported targets: Epic
Đọc [Workflow Execution Protocol](../references/workflow-execution-protocol.md) trước; workflow này là hướng dẫn trong root skill, không phải native slash command hay CLI.

## Domain Knowledge

Bàn giao liên kết Domain để Dev và QA hiểu nghĩa, kèm CAP/Epic và revision để triển khai, kiểm thử hành vi và ngoại lệ. Giữ nguyên yêu cầu bằng chứng. Xem [quy trình và tiêu chuẩn](../references/domain-knowledge.md).

## Purpose & Triggers

Check Handoff: Handoff check record scoped theo revision áp dụng/build, missing/stale evidence và next actions cho Dev/QA. Dùng khi người dùng yêu cầu công việc này hoặc khi bàn giao từ bước trước đã đủ context. Chỉ xử lý target kinds nêu trên; nếu target không phù hợp, dùng CRM Guide chọn lại workflow, không ép target vào loại khác.

## Participants

Quality Reviewer chủ trì góc nhìn AI. Quyền nội dung và gate theo [authority](../references/readiness-completion-and-approval-gates.md); Business/BA/Dev/TL/QA/PM xác nhận đúng phần mình. Người thực hiện có thể kiêm vai trò nhưng phải ghi reviewer/authority thực tế; chuyển profile không thành independent review.

## Required Inputs

Epic/revision áp dụng, code/review refs, required CI evidence, build/config/environment, deploy/smoke và QA handoff/data/slot refs.

## Execution Steps

Kiểm Epic, revision, scope, nhánh E03, mapping rule/AC/contract, build và bằng chứng triển khai.

Dùng [hướng dẫn Engineer](../references/engineer-guide.md) cho lựa chọn, thực thi và kiểm chứng.

Áp dụng [policy Epic–Use Case](../references/epic-use-case-policy.md). Đối chiếu gói bàn giao với Epic ID, locator E03, scope/revision, phần scenario chuyển giao và receiver của từng dependency. Ghi finding nếu receipt, Prototype hoặc evidence trỏ đợt khác. Dùng lint readiness theo target cho closure bàn giao.

1. Xác định target Epic, revision áp dụng scope và code/build/config/environment được bàn giao; mở các evidence refs được phép đọc.
2. Đối chiếu Dev→QA gate: review, POL-CHECKS/POL-QUALITY versions, required tests/CI; skipped/not-run không là Pass.
3. Kiểm deploy/smoke đúng build/môi trường, QA context/data/slot và cách nhận đầu ra; stale evidence ghi riêng.
4. Tách structural/ref checks, semantic comparison và xác nhận cần Dev/QA/authority; không chạy test runtime để tự lấp evidence.
5. Ghi check record, gaps/discrepancies và ai bổ sung; chỉ tạo record, không sửa code/spec hay chuyển trạng thái Epic.

**References đọc theo nhu cầu:**

- [DoR, AC, DoD và thẩm quyền bàn giao](../references/readiness-completion-and-approval-gates.md)
- [Bàn giao context cho AI và đặc tả hard gate](../references/ai-handoff-and-hard-gates.md)
- [Policy dự án: khai báo, phê duyệt và áp dụng vào gate](../references/project-policy-register.md)
- [Status Jira và tiến độ phân tích, triển khai](../references/delivery-status-evidence.md)

## Outputs


Handoff check record scoped theo revision áp dụng/build, missing/stale evidence và next actions cho Dev/QA.

Dùng [Work Context and Handoff Template](../assets/templates/work-context-and-handoff-template.md) để giữ function/target/revision, evidence, gaps, authority và receiver. Có thể ghi section trong hồ sơ hiện hành, không bắt file mới. **Write boundary:** chỉ ghi check record/evidence index; không sửa target, plan, code hoặc approval, không thay Jira state. Record cùng file chỉ sửa section record được giao, giữ target nguyên vẹn.

**Output templates:**

- [Mẫu bản ghi review](../assets/templates/requirements-review-record-template.md)

## Exit & Handoff

Dev cung cấp bộ bàn giao hợp lệ và QA nhận theo gate; đây chưa là DoD toàn scope. Quyền chuyển status vẫn theo workflow dự án.

**Next functions** · [crm-assess-change](crm-assess-change.md), [crm-check-completion](crm-check-completion.md)

## Failure & Rework

CI Pass thiếu deploy/smoke/QA receipt vẫn thiếu điều kiện; không dùng build cũ khi Staging đã đổi mà chưa impact assessment. Sau correction, đọc lại affected revision và kiểm lại scope liên quan. Kết quả cũ không áp dụng cho revision mới; đánh giá lại trong record hiện hành, lịch sử qua Git. Khi thiếu quyền/tool/access, ghi giới hạn thay vì báo đã làm.

## Usage Examples

> Dùng crm-check-handoff rà bộ bàn giao Dev→QA này; chỉ ghi evidence thiếu hoặc không khớp, không sửa target.

Kết quả mong đợi: Handoff check record scoped theo revision áp dụng/build, missing/stale evidence và next actions cho Dev/QA. Record phải chỉ đúng scope/revision, evidence đã xem và phần chưa kiểm. Phản ví dụ cần tránh: kết luận gate/ticket Done chỉ vì agent đã hoàn tất câu trả lời hoặc đổi profile.

Áp dụng [hồ sơ hiện hành](../references/current-state-and-history.md): cập nhật vị trí canonical theo target/scope, không tạo file theo lần chạy hoặc timeline. Review/check không tự sửa target; evidence stale phải được đánh giá lại.
