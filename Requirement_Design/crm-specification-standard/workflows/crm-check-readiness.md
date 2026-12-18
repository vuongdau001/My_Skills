# Check Readiness

ID: **crm-check-readiness** · CRM Workflow Kit 4.5.0 · 18/12/2026

Function: **`crm-check-readiness`** · Agent: **[Quality Reviewer](../agents/profiles/crm-quality-reviewer.md)**
Supported targets: Epic
Đọc [Workflow Execution Protocol](../references/workflow-execution-protocol.md) trước; workflow này là hướng dẫn trong root skill, không phải native slash command hay CLI.

## Domain Knowledge

Đối chiếu nghĩa và điểm mở với hành vi cần nghiệm thu. Nêu rủi ro khi thiếu căn cứ. Không tự tạo gate hay coi liên kết Domain là bằng chứng phê duyệt. Xem [quy trình và tiêu chuẩn](../references/domain-knowledge.md).

## Purpose & Triggers

Check Readiness: DoR check record, evidence/gap list, gate impact và next actions; không thay target hoặc Jira state. Dùng khi người dùng yêu cầu công việc này hoặc khi bàn giao từ bước trước đã đủ context. Chỉ xử lý target kinds nêu trên; nếu target không phù hợp, dùng CRM Guide chọn lại workflow, không ép target vào loại khác.

## Participants

Quality Reviewer chủ trì góc nhìn AI. Quyền nội dung và gate theo [authority](../references/readiness-completion-and-approval-gates.md); Business/BA/Dev/TL/QA/PM xác nhận đúng phần mình. Người thực hiện có thể kiêm vai trò nhưng phải ghi reviewer/authority thực tế; chuyển profile không thành independent review.

## Required Inputs

Target Epic, selected scope/revision, revision áp dụng refs khi áp dụng, policy/approval evidence, plan/checklist, owners/dependencies/capacity và data/env/access.

## Execution Steps

Đánh giá riêng phần có thể khảo sát, code, tích hợp và nghiệm thu. Ghi scope, Epic, revision và bằng chứng cho từng kết luận.

Dùng [hướng dẫn Engineer](../references/engineer-guide.md) cho lựa chọn, thực thi và kiểm chứng.

Kiểm [Use Case](../references/epic-use-case-policy.md), E03 và kết quả từng nhánh, kể cả từ chối và lỗi.

Với Epic UI, kiểm đúng Prototype và walkthrough trong revision áp dụng đã xác nhận, đối chiếu Screen/Scenario IDs và BR/AC với scope đang xét. Nếu thiếu hoặc stale, ghi DoR bị chặn và chuyển lại author/revision áp dụng theo impact. Khi scope không có UI, dùng disposition và contract từ revision áp dụng. Xem [standard Prototype](../references/prototype-workflow-and-epic-gate.md).

Chạy helper lint --gate readiness --target <target-id> với đúng repo/workstream khi có config; ghi record_obligations, record_impacts và stale refs vào check record. Nếu không chạy được thì ghi phần chưa kiểm. Helper chỉ kiểm cấu trúc/declared record dependencies; các điều kiện DoR và authority bên dưới vẫn phải được xét riêng. Không sửa target/record nguồn để đóng findings trong workflow này.

1. Mở các nguồn và kiểm revision áp dụng.
2. Đối chiếu từng điều kiện DoR với bằng chứng thực tế.
3. Kiểm E01–E16 theo applicability và các phát hiện review còn hiệu lực.
4. Kiểm kế hoạch thực hiện hiện có, owners/reviewers/capacity và dependency tại bước bắt đầu; policy bắt buộc Pending thì giữ phần gate chưa đạt.
5. Ghi Đạt/Không đạt/Chưa kiểm/N/A, lý do, phần còn thiếu và owner nếu biết.
6. Chỉ rõ người nhận và workflow xử lý tiếp. Không tự sửa hồ sơ trong bước kiểm.

**References đọc theo nhu cầu:**

- [DoR, AC, DoD và thẩm quyền bàn giao](../references/readiness-completion-and-approval-gates.md)
- [Policy dự án: khai báo, phê duyệt và áp dụng vào gate](../references/project-policy-register.md)

## Outputs


DoR check record, evidence/gap list, gate impact và next actions; không thay target hoặc Jira state.

Dùng [Work Context and Handoff Template](../assets/templates/work-context-and-handoff-template.md) để giữ function/target/revision, evidence, gaps, authority và receiver. Có thể ghi section trong hồ sơ hiện hành, không bắt file mới. **Write boundary:** chỉ ghi check record/evidence index; không sửa target, plan, code hoặc approval, không thay Jira state. Record cùng file chỉ sửa section record được giao, giữ target nguyên vẹn.

**Output templates:**

- [Mẫu bản ghi review](../assets/templates/requirements-review-record-template.md)

## Exit & Handoff

Dev/QA xác nhận sẵn sàng, PM chốt planning theo gate; agent record không tự cho phép chuyển todo→inprogress.

**Next functions** · [Specify Epic](crm-specify-epic.md), [Design Solution](crm-design-solution.md)

## Failure & Rework

Thiếu revision, policy hay quyền truy cập thì nêu ảnh hưởng và phần có thể tiếp tục.

## Usage Examples

> Kiểm readiness của Epic theo revision áp dụng và nêu căn cứ cho từng điều kiện.

Kết quả mong đợi: DoR check record, evidence/gap list, gate impact và next actions; không thay target hoặc Jira state. Record phải chỉ đúng scope/revision, evidence đã xem và phần chưa kiểm. Phản ví dụ cần tránh: kết luận gate/ticket Done chỉ vì agent đã hoàn tất câu trả lời hoặc đổi profile.

Áp dụng [hồ sơ hiện hành](../references/current-state-and-history.md): cập nhật vị trí canonical theo target/scope, không tạo file theo lần chạy hoặc timeline. Review/check không tự sửa target; evidence stale phải được đánh giá lại.
