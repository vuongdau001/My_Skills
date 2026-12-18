# Design Solution

ID: **crm-design-solution** · CRM Workflow Kit 4.5.0 · 18/12/2026

Function: **`crm-design-solution`** · Agent: **[Solution Architect](../agents/profiles/crm-solution-architect.md)**
Supported targets: Epic
Đọc [Workflow Execution Protocol](../references/workflow-execution-protocol.md) trước; workflow này là hướng dẫn trong root skill, không phải native slash command hay CLI.

## Domain Knowledge

Đọc Domain để hiểu nghĩa, nguồn và hiệu lực. Dùng CAP và Epic để xác định hành vi. Giữ API, lưu trữ, giao dịch và phương thức đồng bộ ở Solution. Xem [quy trình và tiêu chuẩn](../references/domain-knowledge.md).

## Purpose & Triggers

Design Solution: Solution/contract draft, rationale, dependency/feasibility record, verification approach và open technical decisions. Dùng khi người dùng yêu cầu công việc này hoặc khi bàn giao từ bước trước đã đủ context. Chỉ xử lý target kinds nêu trên; nếu target không phù hợp, dùng CRM Guide chọn lại workflow, không ép target vào loại khác.

## Participants

Solution Architect chủ trì góc nhìn AI. Quyền nội dung và gate theo [authority](../references/readiness-completion-and-approval-gates.md); Business/BA/Dev/TL/QA/PM xác nhận đúng phần mình. Người thực hiện có thể kiêm vai trò nhưng phải ghi reviewer/authority thực tế; chuyển profile không thành independent review.

## Required Inputs

Requirement/models đúng revision, code/schema/API hiện trạng được phép đọc, constraints/policies và dependency owners.

## Execution Steps

Khảo sát code, test và schema truy cập được. So giải pháp theo cùng tiêu chí về tính đúng, khả năng đảo ngược, rủi ro và công sức. Chọn kỹ thuật tương đương trong quyền. Ghi bền contract, lựa chọn khó đảo ngược và lý do. Khi dùng purpose implement, chỉ chuẩn bị context cho Coding Agent, không tự sửa spec, prototype hoặc code.

Dùng [hướng dẫn Engineer](../references/engineer-guide.md) cho lựa chọn, thực thi và kiểm chứng.

Áp dụng [policy Epic–Use Case](../references/epic-use-case-policy.md). Dẫn từng quyết định solution, boundary ghi, failure/recovery và interface về Epic ID, anchor bước/nhánh E03 và revision, cùng rule, data, state, quyền và NFR đã xác nhận. Giữ unknown và proposal tách khỏi hành vi đã chốt.

Sau khi Epic đủ rõ cho scope UI đã chọn, tạo bundle chạy được theo hành trình trong category prototypes của Work Context. Bàn giao từ chính bundle này. Ưu tiên tái dùng file nguồn phù hợp và ghi phần đã giữ hoặc thay đổi. Khi nguồn không dùng được, tạo từ BR/AC, UI contract và tình huốngs. Xác nhận với người dùng phần chỉ dẫn/mẫu còn thiếu trước khi hoàn thiện nhánh bị ảnh hưởng. Chỉ ghi HTML/CSS/JS và fixture giả trong category prototypes khi được giao author. Xem [standard Prototype](../references/prototype-workflow-and-epic-gate.md).

1. Đọc yêu cầu và hiện trạng, phân biệt observed behavior với intended behavior; ghi code/contract revisions đã xem.
2. Xác định current→delta, components, interfaces, data/permission/state effects và lựa chọn/rationale.
3. Theo D07/D10 và models liên quan làm rõ contract, failure/timeout/retry/concurrency khi áp dụng; không tự đặt business threshold.
4. Kiểm feasibility bằng nguồn thực tế/evidence đã có, ghi dependency hai đầu và commitments; nếu cần PoC thì đề xuất scope/timebox để người có quyền quyết.
5. Cùng góc nhìn QA mô tả setup/observe/assert khả thi, test data/env cần và phần backend/UI chưa chứng minh.
6. Ghi solution draft/refs vào canonical artifact, phân biệt assumptions/questions với technical approval.

**References đọc theo nhu cầu:**

- [D10 — Solution, thiết kế và kiểm chứng](../references/models/solution-design.md)
- [D07 — Contract API và tích hợp](../references/models/api-and-integration-contracts.md)
- [Mapping Epic với phép kiểm, mô hình và evidence](../references/catalog-check-model-mapping.md)
- [Q07 — Khả thi và sẵn sàng bàn giao](../references/checks/feasibility-and-handoff-readiness.md)

Dùng [CRM-VISUAL-REVIEW](../references/review-visualization-standard.md) để minh họa boundary, dependency, UI states và sequence theo câu hỏi cần review. Sketch khái niệm phải ghi proposal/unknown cùng question; source/model chuẩn và text trace cùng revision. Preview trong viewer hỗ trợ; chỉ export bản đọc khác khi được giao, không tự tạo nghĩa vụ duy trì hai bản. Không biến diagram thành evidence provider/commit/retry mechanism đã được chọn.

## Outputs


Solution/contract draft, rationale, dependency/feasibility record, verification approach và open technical decisions.

Dùng [Work Context and Handoff Template](../assets/templates/work-context-and-handoff-template.md) để giữ function/target/revision, evidence, gaps, authority và receiver. Có thể ghi section trong hồ sơ hiện hành, không bắt file mới. **Write boundary:** chỉ artifacts trong phạm vi được giao; không product code/test hoặc external mutations.

## Exit & Handoff

TL/technical authority review; Business xác nhận nếu ảnh hưởng nghĩa; QA xác nhận testability. Bàn giao Epic preparation khi scope tương ứng đủ rõ.

**Next functions** · [crm-review-specification](crm-review-specification.md), [crm-check-readiness](crm-check-readiness.md)

## Failure & Rework

Thiếu API/quyền/evidence feasibility phải ghi gap; không gọi tên công nghệ là đã có solution. Không sửa product code hoặc thực hiện PoC trong workflow này. Sau correction, đọc lại affected revision và kiểm lại scope liên quan. Kết quả cũ không áp dụng cho revision mới; đánh giá lại trong record hiện hành, lịch sử qua Git. Khi thiếu quyền/tool/access, ghi giới hạn thay vì báo đã làm.

## Usage Examples

> Dùng crm-design-solution phân tích solution cho scope này, dựa trên code/contract được cung cấp, ghi feasibility gaps và cách kiểm chứng.

Kết quả mong đợi: Solution/contract draft, rationale, dependency/feasibility record, verification approach và open technical decisions. Record phải chỉ đúng scope/revision, evidence đã xem và phần chưa kiểm. Phản ví dụ cần tránh: kết luận gate/ticket Done chỉ vì agent đã hoàn tất câu trả lời hoặc đổi profile.

Áp dụng [hồ sơ hiện hành](../references/current-state-and-history.md): cập nhật vị trí canonical theo target/scope, không tạo file theo lần chạy hoặc timeline. Review/check không tự sửa target; evidence stale phải được đánh giá lại.
