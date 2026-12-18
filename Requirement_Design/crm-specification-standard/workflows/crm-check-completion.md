# Check Completion

ID: **crm-check-completion** · CRM Workflow Kit 4.5.0 · 18/12/2026

Function: **`crm-check-completion`** · Agent: **[Quality Reviewer](../agents/profiles/crm-quality-reviewer.md)**
Supported targets: Epic, Capability

Đọc [Workflow Execution Protocol](../references/workflow-execution-protocol.md) trước; workflow này là hướng dẫn trong root skill, không phải native slash command hay CLI.

## Domain Knowledge

Đối chiếu nghĩa với Domain và kết quả thực tế với CAP/Epic tại revision được kiểm. Ví dụ minh họa trong Domain không thay thế tiêu chí nghiệm thu hoặc bằng chứng kiểm thử. Xem [quy trình và tiêu chuẩn](../references/domain-knowledge.md).

## Purpose & Triggers

Check Completion: Completion check record và evidence index, findings, missing authority và điều kiện còn thiếu để chốt. Dùng khi người dùng yêu cầu công việc này hoặc khi bàn giao từ bước trước đã đủ context. Chỉ xử lý target kinds nêu trên; nếu target không phù hợp, dùng CRM Guide chọn lại workflow, không ép target vào loại khác.

## Participants

Quality Reviewer chủ trì góc nhìn AI. Quyền nội dung và gate theo [authority](../references/readiness-completion-and-approval-gates.md); Business/BA/Dev/TL/QA/PM xác nhận đúng phần mình. Người thực hiện có thể kiêm vai trò nhưng phải ghi reviewer/authority thực tế; chuyển profile không thành independent review.

## Required Inputs

Target/scope/revision, AC/DoD/policy, build/test/defect/review evidence, child coverage và specialist/PM/Business decisions theo loại target.

## Execution Steps

Đối chiếu outcome tích hợp, từ chối và ngoại lệ với E03 và E14 theo revision và build.

Dùng [hướng dẫn Engineer](../references/engineer-guide.md) cho lựa chọn, thực thi và kiểm chứng.

Áp dụng [policy Epic–Use Case](../references/epic-use-case-policy.md). Chốt đúng revision áp dụng/scope và đối chiếu evidence cho outcome tích hợp của Use Case trong đợt. Epic done biểu thị phạm vi revision áp dụng đã nghiệm thu. Nếu có đợt đang mở, lưu evidence/acceptance cũ và báo delta riêng.

1. Chọn DoD của Epic hoặc Capability theo phạm vi.
2. Theo applicability của target, đối chiếu AC/test matrix/output evidence với đúng revision áp dụng/build/config/run; ghi untested/failed/stale, không tự chạy test hoặc giả QA verdict.
3. Kiểm defect severity/disposition theo POL-SEVERITY/POL-QUALITY có hiệu lực; không hạ severity hoặc miễn criterion để qua gate.
4. Kiểm AC, bằng chứng tích hợp và xác nhận nghiệp vụ. Với CAP đối chiếu các hành trình C07.
5. Phân biệt Capability product acceptance với benefit observation sau sử dụng theo authority; mọi phần chưa đo giữ rõ.
6. Ghi kết quả check và conditions còn thiếu cho người có quyền chốt; không tự đóng/mở ticket hoặc sửa approval.

**References đọc theo nhu cầu:**

- [DoR, AC, DoD và thẩm quyền bàn giao](../references/readiness-completion-and-approval-gates.md)
- [Danh mục nội dung và tiêu chí Capability](../references/capability-specification-catalog.md)
- [Policy dự án: khai báo, phê duyệt và áp dụng vào gate](../references/project-policy-register.md)

## Outputs


Completion check record và evidence index, findings, missing authority và điều kiện còn thiếu để chốt.

Dùng [Work Context and Handoff Template](../assets/templates/work-context-and-handoff-template.md) để giữ function/target/revision, evidence, gaps, authority và receiver. Có thể ghi section trong hồ sơ hiện hành, không bắt file mới. **Write boundary:** chỉ ghi check record/evidence index; không sửa target, plan, code hoặc approval, không thay Jira state. Record cùng file chỉ sửa section record được giao, giữ target nguyên vẹn.

**Output templates:**

- [Mẫu bản ghi review](../assets/templates/requirements-review-record-template.md)

## Exit & Handoff

Dev và QA cung cấp bằng chứng. Business chốt nghiệm thu theo thẩm quyền và PM điều phối.

**Next functions** · [crm-assess-change](crm-assess-change.md)

## Failure & Rework

CI thành công chưa chứng minh AC tích hợp hoặc kết quả nghiệp vụ.

## Usage Examples

> Dùng crm-check-completion kiểm Epic này; CI đã Pass nhưng chưa có QA report, hãy ghi rõ phần chưa kiểm và người cần xác nhận.

Kết quả mong đợi: Completion check record và evidence index, findings, missing authority và điều kiện còn thiếu để chốt. Record phải chỉ đúng scope/revision, evidence đã xem và phần chưa kiểm. Phản ví dụ cần tránh: kết luận gate/ticket Done chỉ vì agent đã hoàn tất câu trả lời hoặc đổi profile.

Áp dụng [hồ sơ hiện hành](../references/current-state-and-history.md): cập nhật vị trí canonical theo target/scope, không tạo file theo lần chạy hoặc timeline. Review/check không tự sửa target; evidence stale phải được đánh giá lại.
