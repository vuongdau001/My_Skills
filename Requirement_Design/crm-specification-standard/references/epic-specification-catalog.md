# Danh mục nội dung và tiêu chí đặc tả Epic

E01–E16 là câu hỏi kiểm tra, không yêu cầu 16 heading. Giữ E03 để định vị. B được đáp ứng bằng nội dung tại owner hoặc dẫn chiếu đúng scope kể cả gộp E10 vào nhánh lỗi. E13 có thể dẫn kiến trúc áp dụng. E15 chỉ áp dụng khi chia đợt. Ghi gap có tác động ở E16. Đánh giá đầy đủ vẫn kiểm cả catalog khi được yêu cầu.

Mã tài liệu: **CRM-EPIC** · Gói CRM 4.5.0 · 18/12/2026

**Mục đích:** Rà E01–E16 và dẫn tới phương pháp kiểm chi tiết.

**Đọc khi:** Soạn/review phạm vi Epic được chọn trước khi triển khai.


<a id="spec-4"></a>

## Epic cần làm rõ những hạng mục nào?

**B = phải có nội dung cốt lõi. C = có điều kiện; phải quyết applicability.** Không có nghĩa bắt buộc tạo một file cho mỗi dòng.

| ID | Hạng mục Epic | Output tối thiểu | Tiêu chí đủ để review | Owner / reviewer chính |
|---|---|---|---|---|
| <a id="e01"></a>E01 — B | Mục tiêu, boundary và phạm vi | Một actor goal ở cấp user-goal, nguồn, boundary, hành vi đầy đủ và scope đợt | Outcome có ý nghĩa, các mục tiêu lân cận được phân biệt, in/out và acceptance rõ | BA / Business + PM |
| <a id="e02"></a>E02 — B | Actor nghiệp vụ, bên liên quan nghiệp vụ và đối tượng | Actor chính/hỗ trợ, bước tương tác, nhóm chịu tác động, quyền lợi và glossary | Actor có tương tác ở E03, quyền dẫn E07, nhóm chịu tác động có căn cứ. Dẫn E16 hoặc Work Context cho trách nhiệm review và bàn giao | BA / Business + Dev |
| <a id="e03"></a>E03 — B | Một Use Case cấp user-goal | Epic ID, locator E03, trigger, preconditions, luồng chính, nhánh, kết quả và bảo đảm tối thiểu | Lần theo mọi đường áp dụng tới kết quả quan sát được. Pin models áp dụng. Dùng [D01](models/business-flows-and-use-cases.md) | BA / Business + Dev/QA |
| <a id="e04"></a>E04 — C | Business state/lifecycle | State definitions, transition/command matrix, guards và forbidden behavior | Đủ trạng thái/sự kiện trong scope; biết valid, denied/no-op và side effects; xem [D02 — Vòng đời và chuyển trạng thái nghiệp vụ](models/business-state-transitions.md) | BA + Dev / Business + QA |
| <a id="e05"></a>E05 — B | Rule và tổ hợp quyết định | BR IDs; decision table khi nhiều điều kiện ảnh hưởng kết quả | Có priority/default; không chồng lấn mâu thuẫn hoặc bỏ sót tổ hợp khả thi; xem [D03 — Business rules và bảng quyết định](models/business-rules-and-decision-tables.md) | BA / Business + Dev/QA |
| <a id="e06"></a>E06 — B | Data và validation | Từ điển dữ liệu của đối tượng/delta; source, validation, relationships | Chốt bắt buộc, format, normalization, uniqueness và boundary liên quan; xem [D04 — Từ điển dữ liệu và validation](models/data-dictionary-and-validation.md) | BA + Dev / Business + QA |
| <a id="e07"></a>E07 — B | Quyền và phạm vi dữ liệu | Ma trận actor nghiệp vụ × action × resource × điều kiện, quyền xem/sửa trường nếu có | Biết ai được/không được làm gì trên dữ liệu nào, kiểm tại server; xem [D05 — Quyền và phạm vi truy cập dữ liệu](models/permissions-and-data-access.md) | BA + Dev / Business + security/QA |
| <a id="e08"></a>E08 — C | UI và trải nghiệm | Flow màn hình, Prototype/walkthrough theo scope và bước/scenario E03, input/output/error/empty/loading states | UI phản ánh đúng rule, contract và quyền. Áp dụng [gate Prototype](prototype-workflow-and-epic-gate.md) và [D06 — Hành vi UI và trạng thái tương tác](models/ui-behavior-and-interaction-states.md) | BA/UX / Business + Dev/QA |
| <a id="e09"></a>E09 — C | Integration và contract | Interfaces gắn bước/scenario E03, ownership hai đầu, schema/version/error/retry refs | Chốt failure/timeout/duplicate/order và boundary giao tiếp; xem [D07 — Contract API và tích hợp](models/api-and-integration-contracts.md) | Dev/TL / counterpart + QA |
| <a id="e10"></a>E10 — B | Ngoại lệ và edge cases | Catalogue theo rủi ro, trace case → nhánh/kết quả E03, N/A có lý do | Không chỉ liệt kê tên lỗi; tác động dữ liệu/state/side effect và recovery rõ; xem [D08 — Ngoại lệ và edge cases](models/exceptions-and-edge-cases.md) | QA + BA/Dev / authority tương ứng |
| <a id="e11"></a>E11 — C | NFR/control | Metric, ngưỡng, workload/environment, cách đo; constraint bắt buộc | Có thể kiểm chứng; không dùng ngưỡng tự chọn chưa được duyệt; xem [D09 — NFR, migration và vận hành](models/nonfunctional-migration-and-operations.md) | BA + TL/QA / Business + control owner |
| <a id="e12"></a>E12 — C | Migration/vận hành | Mapping, reconcile, cutover/restore/rollback và support impact | Có data authority, tolerance và tiêu chí chuyển giao liên quan; xem [D09 — NFR, migration và vận hành](models/nonfunctional-migration-and-operations.md) | Migration/Release / Data Steward + Ops/QA |
| <a id="e13"></a>E13 — B | Solution và dependency | Hiện trạng→delta, design/contract refs, assumptions/risk và owner/commitment | Khả thi cho scope chọn; không để dependency chưa xác nhận thành “Ready”; xem [D10 — Solution, thiết kế và kiểm chứng](models/solution-design.md) | Dev / TL/peer + QA |
| <a id="e14"></a>E14 — B | AC, coverage và test approach | Scenario/kết quả E03 → AC → test conditions/evidence | Kiểm outcome tích hợp, nhánh và các controls. Phân biệt planned coverage với kết quả chạy | BA + QA / Business + Dev |
| <a id="e15"></a>E15 — C | Phạm vi bàn giao theo đợt | Nếu chia đợt, chỉ rõ phần E03, AC, dependency, phần hoãn và căn cứ | Không bỏ sót hoặc đếm lặp. Kiểm outcome tích hợp sau cùng | BA + Dev + QA |
| <a id="e16"></a>E16 — B | Policy, decision, review và revision áp dụng | Policy use-case-v1, selected scope/revision/revision áp dụng, evidence nghiệm thu trước và open decisions | Evidence pin đúng scope; lịch sử và delta truy được; authority xác nhận phần áp dụng trước handoff | BA điều phối / chuyên môn + PM |

Ví dụ E04 có thể N/A cho sửa copy thuần túy, nhưng không được N/A cho luồng duyệt vì chưa nghĩ ra vòng đời. E08 có thể N/A cho backend-only nếu đã xác nhận không có UI delta. E11/E12 vẫn phải rà tác động, không mặc định bỏ qua vì tên Epic không nói đến NFR/migration.


E01 dẫn mục tiêu và ranh giới từ C06. Dùng [checkpoint](source-scope-and-decomposition-checkpoint.md#level-selection) khi đổi mục tiêu. E15 chỉ áp dụng nếu giao nhiều đợt.

## Hình thức hỗ trợ review

Chọn cách trình bày E01–E16 theo [CRM-VISUAL-REVIEW](review-visualization-standard.md#2-áp-dụng-cho-epic-e01e16). Với flow phức tạp cân nhắc diagram; rule tổ hợp dùng decision table; quyền dùng permission matrix; E14 có thể tổng hợp coverage khi cần. Dẫn model dùng chung thay vì vẽ lại. Hình thức không thay nội dung/authority của từng item và không tạo gate đếm diagram.

## Từ mục tiêu tới phạm vi bàn giao

E01–E02 xác định mục tiêu và tác nhân. E03–E05 mô tả hành vi, kết quả và quy tắc. E06–E12 cụ thể hóa dữ liệu, quyền, giao tiếp và vận hành. E13–E14 ghi thiết kế và kiểm chứng. E15 ghi phạm vi theo đợt nếu có. E16 giữ quyết định còn mở.

**Đầu vào:** Capability scope/source, shared models/constraints và selected scope. **Output:** hồ sơ Epic, applicability/coverage, review record và phạm vi bàn giao. Owner/reviewer theo từng dòng catalog; PM chốt gói sau chuyên môn.

Áp dụng [Q01–Q07](requirements-review-process-and-verdicts.md), [inventory](coverage-inventories-and-traceability.md) và model liên quan để thực hiện tiêu chí, không tick bảng vì đã có tiêu đề. Chưa có input: Chưa kiểm; gap/contradiction: Không đạt; N/A cần reason/reviewer.

Có thể revision áp dụng phần độc lập của Epic; shared rule ảnh hưởng scope chọn phải rõ. Phần chưa làm có owner/hạn/impact, không giấu gap bằng cách ghi out-of-scope. Đạt cổng bàn giao không làm Epic Done. [Gate Epic](readiness-completion-and-approval-gates.md#workflow-8-2), [phân rã](backlog-hierarchy-and-decomposition.md), [mẫu Epic](../assets/templates/epic-specification-template.md).


## Định tuyến review và báo cáo

Dùng [mapping E01–E16 → model, evidence và reviewer](catalog-check-model-mapping.md). Từng hạng mục giữ work signal, applicability và verdict tách biệt theo [measurement](progress-measurement-and-capability-rollup.md). Policy/threshold ảnh hưởng kết luận phải dẫn [policy register](project-policy-register.md) đúng version; thiếu quyết định bắt buộc thì chưa qua gate. Capability cha dùng [C01–C08](capability-specification-catalog.md), không chép lại model Epic.


---

**Liên quan:** [Điểm vào gói](../SKILL.md) · [Review và verdict](requirements-review-process-and-verdicts.md) · [Nguồn và cách điều chỉnh](standards-and-crm-tailoring.md).

## Nội dung hiện hành và hấp thụ hồ sơ tri thức

E03–E14 cụ thể hóa chính sách hiện hành thành flow/state/rule/data/permission/UI/API/AC trong selected scope. E13 tách solution được chọn cùng lý do có căn cứ khỏi phương án đang chờ quyết định; không giữ phương án đã bỏ như nội dung cạnh tranh. E16 giữ applicability, refs quyết định, revision áp dụng và gap còn thực, không làm changelog hoặc chép lại mọi DEC.

Phân biệt guard kiểm tại thời điểm thao tác với invariant phải duy trì liên tục. Khi hấp thụ DEC/ASM, bảo toàn quyền, trạng thái, thời điểm commit, side effect, evidence và AC; không coi tất cả là UI. Kết luận cục bộ từ ASM được đưa thẳng vào mục sở hữu theo [knowledge records](knowledge-records-and-evidence.md#đóng-assumption-theo-nơi-sở-hữu-kết-luận), không sinh DEC cầu nối. Shared policy có một đầu mối, mỗi Epic chỉ cụ thể hóa phần của mình.

Mapping chuẩn: E05 BR; E06 dữ liệu/validation; E07 quyền/data scope; E08 UI; E09 API/tích hợp; E10 ngoại lệ; E11 NFR; E12 migration/vận hành; E14 AC. Sau chuyển/gộp, đối chiếu từng mệnh đề còn áp dụng tới đích/trace và AC phù hợp, không chỉ kiểm file đã copy đủ chữ.

## Thử đặc tả bằng tình huống

Đọc [mạch nhu cầu đến hành vi](capability-and-epic-writing-guide.md). Với trường hợp ghi nhận cơ hội thứ hai, đi từ mục tiêu cụ thể tới phép kiểm, giữ từng định nghĩa tại nơi chịu trách nhiệm.

| Mục | Câu hỏi | Ví dụ cần có hoặc dẫn | Dấu hiệu sai tầng |
|---|---|---|---|
| E01 | Người dùng có thêm kết quả nào? | Có thể theo dõi B riêng với A | Chép toàn bộ mục tiêu kinh doanh |
| E02 | Ai khởi tạo, ai chịu tác động? | Phân biệt người tạo hộ và người phụ trách | Lặp bảng quyền |
| E03 | Mỗi bước dẫn đi đâu? | Gửi rồi rẽ nhánh khi mất phản hồi | Liệt kê toàn bộ công thức |
| E04 | Sau mỗi nhánh, điều gì đúng? | A giữ nguyên, B ghi thành công hoặc chưa xác định | Đồng nhất timeout với thất bại |
| E05 | Điều kiện nào phân biệt hai trường hợp? | Tạo độc lập và gửi lại cùng lần tạo | Kể lại các bước nhập liệu |
| E06 | Dữ liệu đến từ đâu và ai được sửa? | Giá trị dẫn xuất và đơn vị | Tự đặt quy tắc còn thiếu |
| E07 | Điều kiện quyền tại lúc ghi? | Thu hồi quyền sau khi mở form | Chỉ ẩn nút |
| E08 | Người dùng thấy gì và có thể làm gì? | Cách xử lý khi chưa có phản hồi | Chốt chính sách từ màu nút |
| E09 | Bên nhận cần bảo đảm gì? | Một lần ghi, một kết quả liên kết | Đồng nhất gửi với nhận |
| E10 | Lỗi để lại dữ liệu nào? | Phân biệt trước ghi và chưa biết kết quả | Chỉ liệt kê thông báo |
| E11 | Chất lượng được đo thế nào? | Ngưỡng và điều kiện đo có nguồn | Ghi nhanh, ổn định mà thiếu cách kiểm |
| E12 | Có ảnh hưởng vận hành hay chuyển đổi? | Đối soát dữ liệu khi có chuyển đổi | Mặc định mọi Epic có migration |
| E13 | Thiết kế nào đáp ứng hành vi? | Dẫn contract và cơ chế bảo vệ khi gửi lại | Chọn công nghệ khi chưa có quyết định |
| E14 | Làm sao chứng minh kết quả? | Tạo B, ngắt phản hồi, gửi lại, kiểm số hồ sơ | Chỉ dẫn mã BR |
| E15 | Phần nào giao đợt này? | Chỉ dẫn AC đủ điều kiện và phần hoãn | Chia đợt để né điều kiện bảo vệ |
| E16 | Điều gì chờ ai chốt? | Chính sách nhận diện trùng ảnh hưởng AC nào | Coi đề xuất là đã phê duyệt |
