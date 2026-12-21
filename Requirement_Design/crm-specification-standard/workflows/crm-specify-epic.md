# Specify Epic

ID: **crm-specify-epic** · CRM Workflow Kit 4.5.0 · 18/12/2026

Function: **`crm-specify-epic`** · Agent: **[Requirements Analyst](../agents/profiles/crm-requirements-analyst.md)**
Supported targets: Epic
Đọc [Workflow Execution Protocol](../references/workflow-execution-protocol.md) trước; workflow này là hướng dẫn trong root skill, không phải native slash command hay CLI.

## Domain Knowledge

Đọc nghĩa và nguồn trước E03–E09. Dẫn đúng mục, giữ hành vi, quyền, ngoại lệ và ca đối chứng E14 tại Epic. Khi refine, đổi validation riêng không buộc sửa Domain. Xem [quy trình và tiêu chuẩn](../references/domain-knowledge.md).

## Purpose & Triggers

Specify Epic: Epic spec/model inventory, BR/AC refs, question log, applicability và solution/decomposition inputs. Dùng khi người dùng yêu cầu công việc này hoặc khi bàn giao từ bước trước đã đủ context. Chỉ xử lý target kinds nêu trên; nếu target không phù hợp, dùng CRM Guide chọn lại workflow, không ép target vào loại khác.

## Participants

Requirements Analyst chủ trì góc nhìn AI. Quyền nội dung và gate theo [authority](../references/readiness-completion-and-approval-gates.md); Business/BA/Dev/TL/QA/PM xác nhận đúng phần mình. Người thực hiện có thể kiêm vai trò nhưng phải ghi reviewer/authority thực tế; chuyển profile không thành independent review.

## Required Inputs

Capability và phạm vi đợt, Epic draft, vai trò nghiệp vụ từ Setup Project hoặc C03, người xác nhận theo nội dung, mô hình dùng chung, ràng buộc và revision hiện hành.

## Input Check

Khi tạo hoặc đổi mục tiêu, đối chiếu C06 và các Epic liền kề. E01 mô tả phần được giao. Dùng E15 khi cần chia đợt.

Nếu scope Epic lấy từ function list hoặc đang đổi ranh giới, áp dụng [checkpoint nguồn scope](../references/source-scope-and-decomposition-checkpoint.md). Đối chiếu các fragment/rule dùng chung với Epic lân cận; ghi gap trước khi coi selected scope đủ rõ. Không cần phân rã lại toàn Capability khi chỉ sửa rule không ảnh hưởng allocation.

Áp dụng [chuẩn hấp thụ vào Epic](../references/epic-specification-catalog.md#nội-dung-hiện-hành-và-hấp-thụ-hồ-sơ-tri-thức). Kết luận ASM cục bộ vào mục sở hữu, không DEC cầu nối. Giữ guard/invariant, quyền, state, commit/side effect, evidence và AC; E13 tách proposal khỏi solution đã chọn, E16 không changelog.

## Execution Steps

[Hướng dẫn viết hai tầng](../references/capability-and-epic-writing-guide.md)

Đọc C01–C06 của CAP cha và câu hỏi C08 liên quan. Viết E01 từ kết quả đã giao. Nếu đầu vào chưa có CAP, tìm năng lực hiện có hoặc phác nhu cầu và ranh giới để làm rõ trước, chưa cấp ID khi thiếu căn cứ. Với sửa đổi nhỏ, chỉ đối chiếu phần bị ảnh hưởng.

Đi qua đường chính E03, thêm nhánh rồi kiểm kết quả từng nhánh. Định nghĩa điều kiện tại BR hoặc mục dữ liệu, quyền, tích hợp tương ứng. Dùng E14 kiểm các cặp tình huống dễ nhầm. Chỉ phản hồi về CAP khi thay đổi outcome, phạm vi, nguyên tắc chung hoặc nghiệm thu liên Epic.

Từ mục tiêu, dựng flow, nhánh, kết quả và một ví dụ quyết định cách hiểu. Tìm quy chuẩn trước khi hỏi. Giữ riêng delta, dẫn invariant kế thừa. Thử hai implementation hợp lệ cho kết quả khác nhau. Khi nhận quyết định, cập nhật owner, AC, sơ đồ và consumer đúng scope rồi kiểm lại.

Dùng [hướng dẫn Engineer](../references/engineer-guide.md) cho lựa chọn, thực thi và kiểm chứng.

Dùng lại phân loại vai trò từ Setup Project và C03. Ở E02, chỉ đưa vai trò vào nhóm actor khi xác định được tương tác trong E03. Tách bên liên quan chịu tác động, dẫn quyền runtime ở E07 và giữ người soạn, reviewer, người xác nhận và người chốt bàn giao ở phần tương ứng trong E16 hoặc Work Context. [Quy ước vai trò](../references/artifact-writing-standard.md#business-and-sdlc-roles).

Áp dụng [policy Epic–Use Case](../references/epic-use-case-policy.md). Thực hiện [D01](../references/models/business-flows-and-use-cases.md) và chọn mục áp dụng trong [mẫu Epic](../assets/templates/epic-specification-template.md). Xác nhận binding 1–1, ghi đầy đủ hành vi tại E03 và làm rõ các mục E01–E16 áp dụng cho đợt. Đặt mã dẫn E16 cạnh nhánh thiếu expected result.

Trước khi viết E08, đọc candidate Prototype/mockup đã có và tự khảo sát các nguồn liên quan trước khi hỏi. So màn hình, trạng thái và quyền với rule/contract. Ghi gap/decision khi hai nguồn khác nhau. Chuyển sang crm-design-solution để hoàn thiện Prototype sau khi scope và expected behavior đủ rõ. Xem [standard Prototype](../references/prototype-workflow-and-epic-gate.md).

1. Chốt scope chọn và source/actor register; rà E01–E16 applicability, chưa biết không ghi N/A.
2. Theo mapping chọn models cần làm rõ; dựng inventory flow/state/rule/data/permission/edge cùng expected results.
3. Đối chiếu source và authority cho các rule; đọc lại bằng ví dụ và counterexample, ghi conflict/question thay vì tự quyết.
4. Gắn AC/verification conditions và scope allocation dự kiến; dùng refs cho shared artifacts, không copy tạo bản khác.
5. Tổng hợp blocker đúng scope trong chat và self-check Q01–Q07 đúng revision.

**References đọc theo nhu cầu:**

- [Danh mục nội dung và tiêu chí đặc tả Epic](../references/epic-specification-catalog.md)
- [Mapping Epic với phép kiểm, mô hình và evidence](../references/catalog-check-model-mapping.md)
- [Inventory, coverage, AC và truy vết](../references/coverage-inventories-and-traceability.md)
- [Tự chủ Mức 1–4, Thin Epic và đồng bộ Metadata](../references/decision-driven-review.md)

Chọn hình thức E01–E16 theo [CRM-VISUAL-REVIEW](../references/review-visualization-standard.md): diagram cho trình tự/quan hệ khó đọc; decision table, permission matrix và coverage matrix cho điều kiện/quyền/AC. Giữ source có thể tìm kiếm, locator và gap; không nhân bản shared model hoặc tự chọn kết quả để khép hình.

## Outputs


Epic spec/model inventory, BR/AC refs, question log, applicability và solution/decomposition inputs.

Dùng [Work Context and Handoff Template](../assets/templates/work-context-and-handoff-template.md) để giữ function/target/revision, evidence, gaps, authority và receiver. Có thể ghi section trong hồ sơ hiện hành, không bắt file mới. **Write boundary:** chỉ artifacts trong phạm vi được giao; không product code/test hoặc external mutations.

**Output templates:**

- [Mẫu hồ sơ Epic](../assets/templates/epic-specification-template.md)

## Exit & Handoff

Bàn giao Dev/TL/QA làm rõ solution và cách kiểm chứng. Business xác nhận nghĩa. Kiểm readiness trên chính phạm vi Epic.

**Next functions** · [crm-design-solution](crm-design-solution.md), [crm-review-specification](crm-review-specification.md)

## Failure & Rework

Nếu đã được sử dụng, đề nghị thay nghĩa phải chuyển crm-assess-change trước; unknown ảnh hưởng scope vẫn chặn, dù diagram đầy. Sau correction, đọc lại affected revision và kiểm lại scope liên quan. Kết quả cũ không áp dụng cho revision mới; đánh giá lại trong record hiện hành, lịch sử qua Git. Khi thiếu quyền/tool/access, ghi giới hạn thay vì báo đã làm.

## Usage Examples

> Dùng crm-specify-epic làm rõ Epic này theo E01–E16, ghi model applicability và các câu hỏi chặn.

Kết quả mong đợi: Epic spec/model inventory, BR/AC refs, question log, applicability và solution/decomposition inputs. Record phải chỉ đúng scope/revision, evidence đã xem và phần chưa kiểm. Phản ví dụ cần tránh: kết luận gate/ticket Done chỉ vì agent đã hoàn tất câu trả lời hoặc đổi profile.

Áp dụng [hồ sơ hiện hành](../references/current-state-and-history.md): cập nhật vị trí canonical theo target/scope, không tạo file theo lần chạy hoặc timeline. Review/check không tự sửa target; evidence stale phải được đánh giá lại.

## Rà nội dung trùng

Dùng [ma trận phân cấp](../references/content-ownership.md). Đọc CAP trước Epic. Khi có target, dùng `overlap --target ID --include-epics` trong workstream. So từng cặp, thử đổi một rule và truy lại bằng chứng. Nêu vị trí, nơi định nghĩa, tác động và điểm chưa kiểm. Chỉ sửa khi được giao.
