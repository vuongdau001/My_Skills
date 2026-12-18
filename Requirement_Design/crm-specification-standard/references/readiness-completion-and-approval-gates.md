# DoR, AC, DoD và thẩm quyền bàn giao

## Bàn giao trực tiếp từ Epic


- Trước code, kiểm mục tiêu, quyền, kết quả từng nhánh, solution, dependency, dữ liệu kiểm thử và điều kiện môi trường.
- Bàn giao Dev → QA cần đúng build, evidence code/review, CI theo policy, cấu hình, deploy/smoke, dữ liệu và người nhận. Thiếu hoặc stale chặn phần liên quan.
- Khi hoàn tất, kiểm AC trên build xác định và đối chiếu hành trình liên Epic tại C07.

Mã tài liệu: **CRM-GATES** · Gói CRM 4.5.0 · 18/12/2026

**Mục đích:** Kiểm điều kiện bắt đầu/hoàn tất của Capability, Epic.


Dùng các workflows [Check Readiness](../workflows/crm-check-readiness.md), [Check Handoff](../workflows/crm-check-handoff.md), [Check Completion](../workflows/crm-check-completion.md). Chúng lập record đối chiếu, không tự chuyển status hoặc thay authority. Readiness đọc trực tiếp spec/revision/evidence hiện hành, không cần package hoặc confirmed merge mặc định.


<a id="workflow-7"></a>

Gate của phạm vi đang trình áp dụng [policy Epic–Use Case](epic-use-case-policy.md). Kiểm binding, scope/revision, E01–E16 và evidence đúng revision áp dụng. Epic legacy thuộc closure cần được chuyển đổi. Assessment theo phương pháp cũ cần được đánh giá lại trước khi dùng cho readiness mới.

## DoR, AC và DoD của Capability

Capability chỉ ở tài liệu nên các điều kiện dưới đây không tạo thêm status Jira.


<a id="workflow-7-1"></a>

### DoR để bắt đầu làm rõ/phân rã Capability

- [ ] Có Capability ID, nguồn nhu cầu và mục tiêu nghiệp vụ.
- [ ] Có ranh giới sơ bộ và ưu tiên.
- [ ] Có BA owner, Business authority và PM phụ trách.
- [ ] Có Epic/kế hoạch làm rõ dự kiến và nguồn lực tham gia.
- [ ] PM đã chốt phạm vi giao làm rõ; Business xác nhận hướng nghiệp vụ.

Không đòi toàn bộ rule và solution đã chi tiết ở thời điểm này.


<a id="workflow-7-2"></a>

### AC cấp Capability

AC mô tả kết quả nghiệp vụ tổng thể và các luồng liên Epic phải đáp ứng. Trong [case Customer–Contact](backlog-hierarchy-and-decomposition.md#workflow-3-2), kiểm quy tắc định danh và quyền dùng chung qua cả tạo thủ công lẫn import. AC riêng của import, như kết quả xử lý từng dòng, nằm trong phạm vi import.


<a id="workflow-7-3"></a>

### Hoàn tất phân tích Capability và DoD bàn giao Capability là hai mốc

| Mốc | Điều kiện |
|---|---|
| Hoàn tất phân tích/phạm vi được khóa | Toàn bộ phạm vi hiện hành đã có yêu cầu, solution, AC và kế hoạch Epic được duyệt tại các revision áp dụng tương ứng; không còn câu hỏi chặn |
| Capability Accepted — hoàn tất bàn giao nghiệp vụ | Đủ Epic/phạm vi hiện hành hoàn thành; AC tổng thể và luồng liên Epic đạt; Business nghiệm thu; tài liệu hiện hành cập nhật; vấn đề còn lại được xử lý đúng quyền |

Khóa một phần Capability để làm trước không được báo thành hoàn tất phân tích toàn Capability hoặc Capability Accepted.


<a id="workflow-8"></a>

## DoR, AC và DoD của Epic


<a id="workflow-8-1"></a>

### DoR để bắt đầu làm rõ Epic: `todo` → `inprogress`

- [ ] Có liên kết tới Capability và phạm vi Epic được PM chốt cho làm rõ.
- [ ] Có mục tiêu, actor và ranh giới sơ bộ.
- [ ] Có BA, Dev/solution owner, QA và Business authority được chỉ định.
- [ ] Có input/source và khả năng truy cập thông tin cần thiết.
- [ ] Có kế hoạch làm rõ từng hạng mục, owner, reviewer và thời gian thực hiện trên Epic.

**Epic được `inprogress` ngay khi bắt đầu phân tích, không phải đợi bắt đầu code.**


<a id="workflow-8-2"></a>

### Điều kiện bàn giao phạm vi Epic cho Dev và QA

Đây là cổng bàn giao requirement → development của phần scope được chọn:

- [ ] Bộ hồ sơ tại mục [Đầu vào Epic hiện hành](revision-and-change-impact.md#workflow-5) đã đủ cho phần được chọn.
- [ ] Đã review các hạng mục E01–E16 của [chuẩn đặc tả](epic-specification-catalog.md); phần áp dụng có output/verdict, N/A có lý do và người xác nhận.
- [ ] [Prototype](prototype-workflow-and-epic-gate.md) chạy được và walkthrough Đạt đúng scope/revision nếu có tác động UI, hoặc review N/A có evidence nếu scope không tác động UI.
- [ ] Không còn câu hỏi chặn, bao gồm các rule dùng chung có tác động.
- [ ] Business/BA xác nhận nội dung; Dev/TL xác nhận solution; QA xác nhận testability theo applicability.
- [ ] Mỗi kết quả có BR/AC áp dụng, giới hạn và dependency. Nếu giao nhiều đợt, kiểm E15.
- [ ] PM đã chốt manifest và bộ đầu ra trên đúng revision.
- [ ] Nếu policy dự án yêu cầu merge/approval trước thực thi, đã có evidence đúng scope/revision; kit không mặc định bắt bước này.
- [ ] Có target ID, artifact refs/revision và approval evidence theo policy dự án; commit refs khi thực tế áp dụng.

Đạt cổng này cho phép bàn giao phạm vi đã kiểm. Trước khi code, kiểm các điều kiện thực hiện ở phần dưới.


<a id="workflow-8-3"></a>

### AC cấp Epic

AC mô tả kết quả tổng thể của phần phạm vi Epic. Với phạm vi đợt đầu của Epic Tạo Customer thủ công, kiểm quyền, validation, xử lý trùng và kết quả lưu/phản hồi nhất quán, kể cả khi hành vi được triển khai qua nhiều Epic.

AC nêu kết quả quan sát được, kể cả từ chối và bảo toàn dữ liệu.


<a id="workflow-8-4"></a>

### DoD để đóng Epic: `inprogress` → `done`

- [ ] Toàn phạm vi Epic hiện hành đã được khóa; không còn phần chưa làm rõ bị bỏ sót.
- [ ] AC và kết quả tích hợp giữa các nhánh đã được kiểm chứng.
- [ ] Không còn lỗi chặn; vấn đề được hoãn có owner, quyết định và thời hạn hợp lệ.
- [ ] Business có thẩm quyền xác nhận nghiệm thu Epic trên scope/build được định danh.
- [ ] Tài liệu nghiệp vụ/kỹ thuật hiện hành đã cập nhật theo phần mềm thực tế.
- [ ] Có acceptance/evidence links; PM chốt kết quả và báo cáo.

Nếu Capability chỉ có một Epic và đủ cùng phạm vi, có thể dùng một phiên/bản ghi nghiệm thu cho cả hai, ghi rõ các đối tượng được nghiệm thu. Không cần hai nghi lễ trùng nội dung.


<a id="workflow-9"></a>

## Kiểm tra thực hiện trong phạm vi Epic


<a id="workflow-9-1"></a>

### DoR để bắt đầu triển khai phần đã chọn

- [ ] Outcome, trong/ngoài scope rõ; BR/AC và ví dụ có expected result.
- [ ] Solution/contract/UI/data refs phù hợp phạm vi, còn hiệu lực. Với Epic UI, mở Prototype/walkthrough đã pin trong revision áp dụng và kiểm Screen/Scenario IDs theo scope Epic.
- [ ] Dev và QA đã đọc, hiểu khớp; không còn câu hỏi chặn.
- [ ] Dependency phải có trước khi bắt đầu đã sẵn sàng; dependency cho bước sau có cam kết/kế hoạch rõ và không chặn công việc đang nhận.
- [ ] Có dữ liệu/môi trường/quyền cần cho bước thực hiện; điều kiện kiểm thử phía sau có owner và lịch sẵn sàng.
- [ ] Có Dev owner, QA owner, estimate và capacity được xác nhận.
- [ ] Có test approach, policy chất lượng và reviewer cần thiết.
- [ ] PM chốt kế hoạch triển khai, không có blocker còn hiệu lực.


<a id="workflow-9-2"></a>

### Ví dụ AC theo tình huống

AC phải mô tả điều kiện và kết quả có thể quan sát/kiểm chứng. Ví dụ giả định:

| AC | Điều kiện / thao tác | Kết quả mong đợi |
|---|---|---|
| EX-CUS-AC1 | AM có quyền, gửi dữ liệu hợp lệ không trùng | Tạo đúng một hồ sơ và trả kết quả theo contract. |
| EX-CUS-AC2 | Request không có quyền tạo | Từ chối và giữ nguyên dữ liệu. |
| EX-CUS-AC3 | MST trùng theo rule và phạm vi trạng thái được duyệt | Từ chối, giữ nguyên dữ liệu và phản hồi theo contract. |

Nếu cần ngưỡng hiệu năng hoặc định nghĩa cụ thể về chuẩn hóa/trùng, chúng phải được chốt trong rule/NFR; không để AI tự chọn.


<a id="workflow-9-3"></a>

### Điều kiện Dev bàn giao QA trên build được xác định

- [ ] Code phù hợp revision áp dụng và AC của Epic.
- [ ] Peer/TL review cần thiết đã đạt trên đúng revision.
- [ ] Unit/API/permission tests và required CI checks đạt theo [POL-CHECKS — Required checks](project-policy-register.md#pol-checks) và [POL-QUALITY](project-policy-register.md#pol-quality), có ref/version được dự án phê duyệt và evidence đúng revision/build; skipped/not-run không tính Pass.
- [ ] Build đã được deploy vào môi trường nhận QA; smoke đạt.
- [ ] Có revision áp dụng, code SHA, build/config/environment và hướng dẫn kiểm tra liên quan.
- [ ] QA nhận được bộ bàn giao và dữ liệu/slot kiểm thử cần thiết.

Đây là mốc Dev hoàn tất để QA kiểm chứng, **chưa phải DoD của toàn Epic**.


<a id="workflow-9-4"></a>

### Kiểm chứng trước nghiệm thu Epic

- [ ] Tất cả AC trong phạm vi Epic đã được kiểm chứng.
- [ ] Test matrix được duyệt đã thực hiện, kết quả đạt trên build xác định.
- [ ] Không còn Critical/Major mở, phân loại theo [POL-SEVERITY — Phân loại ảnh hưởng lỗi](project-policy-register.md#pol-severity) và điều kiện đóng theo [POL-QUALITY — Chất lượng và completion](project-policy-register.md#pol-quality); cả hai phải có ref/version và phê duyệt có hiệu lực trong register dự án. Không hạ severity để qua gate.
- [ ] Minor/known issue còn lại được phân loại theo [POL-SEVERITY](project-policy-register.md#pol-severity), có đánh giá tác động và quyết định xử lý đúng thẩm quyền theo [POL-QUALITY](project-policy-register.md#pol-quality), cùng ref/version/decision evidence của dự án.
- [ ] Code, migration/config và tài liệu liên quan hoàn tất trong phạm vi Epic.
- [ ] Evidence truy được revision áp dụng → code/review/CI → build → test/defect/verdict.
- [ ] QA xác nhận Pass đúng revision áp dụng/build còn hiệu lực.
- [ ] PM hoặc người được ủy quyền chốt phạm vi bàn giao theo chính sách dự án.

Các link POL ở checklist dẫn tới định nghĩa nhóm policy trong bộ chuẩn. Hồ sơ Epic phải bổ sung ref/version của policy **thực tế đã được dự án phê duyệt**; link tới hướng dẫn này không tự thay approval. Thiếu policy bắt buộc thì chưa đủ điều kiện đóng.

Chốt quyền nghiệm thu theo policy, phân biệt xác nhận nội dung với điều phối tiến độ.


<a id="workflow-12"></a>

## Ai review và ai có quyền chốt?

| Đối tượng / quyết định | Người chuẩn bị | Người xác nhận nội dung | Người chốt chuyển bước |
|---|---|---|---|
| Khung Capability, Epic và kế hoạch phân tích | BA + PM | Business và leads theo phạm vi | PM trong thẩm quyền; vượt quyền trình Sponsor |
| Rule/AC nghiệp vụ | BA | Business có thẩm quyền; Dev/QA phản biện | Business quyết nội dung; PM kiểm đủ điều kiện bàn giao |
| Solution/contract | Dev | Peer/TL theo rủi ro; QA review testability | Technical authority xác nhận; PM không ký thay kết luận kỹ thuật |
| Nội dung được bàn giao | BA điều phối, Dev/QA bổ sung | Review đúng scope/revision | Authority theo policy dự án; không có package/merge gate mặc định |
| Sẵn sàng triển khai Epic | Dev + QA | Leads xem xét dependency và khả năng thực hiện | PM chốt kế hoạch |
| Epic/Capability nghiệm thu | BA + QA tổng hợp | Business xác nhận kết quả | PM chốt hồ sơ/roll-up; Business giữ quyền nghiệm thu |

Reviewer được chọn theo loại thay đổi và rủi ro. Nội dung không đổi có thể dùng xác nhận còn hiệu lực, với scope/version rõ; N/A phải có lý do và người chịu trách nhiệm. Không tự bỏ review bắt buộc để tăng tốc.

PM có queue review, thời hạn và backup được ủy quyền. Có thể review theo batch, nhưng quyết định phải riêng cho từng target/revision. Quá hạn không tự trở thành phê duyệt.


## Phân biệt nghĩa DoR/DoD và cách dùng gate

DoR bắt đầu phân tích Epic khác DoR bắt đầu triển khai Epic. AC mô tả kết quả cụ thể; DoR xác định điều kiện vào bước; DoD xác định chất lượng/evidence khi hoàn tất. DoD trong [Scrum Guide](https://scrumguides.org/scrum-guide.html) gắn với Increment; checklist hoàn tất Epic ở CRM là điều chỉnh quản trị, không là ba DoD bắt buộc do Scrum quy định.

**Input kiểm gate:** target/scope/revision, các review records, blocker/dependency, authority/ủy quyền và evidence của bước đó. **Output:** gate decision với bước được phép, revision, reviewer/approver, evidence và reason. Đủ dữ liệu mới xét nội dung; thiếu input hoặc authority không được đi tiếp. Không lấy điểm trung bình bù cho một phép kiểm ngữ nghĩa không đạt.

PM chốt phạm vi và kế hoạch. Thay đổi hành vi cần quay lại người có thẩm quyền xác nhận.


## Đầu vào policy và nội dung Capability

Capability dùng [catalog C01–C08](capability-specification-catalog.md) và [template](../assets/templates/capability-specification-template.md) theo bước đang xét. Hoàn tất bàn giao sản phẩm khác đánh giá lợi ích sau sử dụng; điều kiện nghiệm thu có hiệu lực phải được Business xác nhận.

Mọi gate đọc [policy register](project-policy-register.md) được dự án duyệt, đúng ID/version/scope. Severity Critical/Major/Minor, required checks, risk-based coverage và thời hạn review phải có định nghĩa tương ứng trước khi dùng làm căn cứ. Thiếu policy bắt buộc = chưa đủ điều kiện đánh giá gate, không tự đặt ngưỡng. SLA quá hạn không tự Approved; priority không thay severity. Quy tắc không còn Critical/Major mở ở DoD Epic vẫn giữ; không dùng policy chưa duyệt hoặc waiver ngầm để bỏ tiêu chí này.


---

**Liên quan:** [Điểm vào gói](../SKILL.md) · [Review và verdict](requirements-review-process-and-verdicts.md) · [Nguồn và cách điều chỉnh](standards-and-crm-tailoring.md).

## Duyệt tổ chức và xác nhận nghiệp vụ

Theo [review chỉnh lý theo chủ đề](requirements-review-process-and-verdicts.md#review-chỉnh-lý-theo-chủ-đề), duyệt tách/gộp/đích lưu hoặc phạm vi không tự xác nhận statement, rationale, quyền hay kết quả nghiệp vụ. Ghi đúng vai trò và evidence của người xác nhận. Xác minh ASM có thể dẫn thẳng CAP/Epic/shared model/contract; đủ evidence và xử lý dependency quan trọng hơn việc có DEC trung gian. Không thêm gate mới; các nghĩa vụ hiện có vẫn xét đúng scope/revision.
