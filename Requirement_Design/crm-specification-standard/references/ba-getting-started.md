# BA Getting Started — từ nhu cầu đến phần việc có thể bàn giao

Bắt đầu bằng điều Engineer có. Với “tôi muốn import Excel”, đọc import gần nhất và luồng tạo, dựng một file ví dụ gồm dòng hợp lệ, lỗi và trùng. Đề xuất cách xử lý khác biệt và nêu điều cần chốt thay vì giao lại bảng câu hỏi. Xem [hành trình thực thi](engineer-guide.md).

ID: CRM-BA-START · Bổ sung onboarding cho CRM Workflow Kit 1.7.1 · 04/11/2026

Đọc khi mới dùng kit, cần chuyển từ BRD/SRS/Use Case sang cách tổ chức Capability/Epic, hoặc chưa biết phân tích tới đâu là đủ. Guide giải thích cách dùng; tiêu chí chính thức vẫn nằm ở các catalog và gate được liên kết. Không cần đọc hết kit trước khi bắt đầu.

Lộ trình: [hiểu khái niệm](#concepts) → [theo ví dụ Customer–Contact](#walkthrough) → [chọn độ sâu](#depth) → [tự thực hành](#practice). Nếu đã có hồ sơ đang làm, vào bước tương ứng trong [START-HERE](../START-HERE.md), không bắt đầu lại từ đầu.

<a id="concepts"></a>

## 1. Ba câu hỏi để hiểu cách tổ chức thông tin

Hãy tưởng tượng người phụ trách kinh doanh nói: “Một người có thể đại diện nhiều công ty. Tôi muốn nhân viên biết đang liên hệ với ai ở từng công ty.” BA cần làm rõ nhu cầu, mô tả hệ thống cần đáp ứng và giúp đội chọn phần việc để bàn giao.

| Câu hỏi | Trục đang xét | Ví dụ |
|---|---|---|
| Yêu cầu nói về điều gì? | Loại requirement | Business, Stakeholder, Functional, Non-functional, Transition |
| Phạm vi nào được tổ chức và bàn giao cùng nhau? | Cấp phạm vi/công việc | Capability, Epic |
| Trình bày thông tin bằng cách nào? | Hồ sơ hoặc mô hình | BRD, SRS, Use Case, decision table, data dictionary |

Một Epic sở hữu một Use Case cấp user-goal và có thể áp dụng nhiều loại requirement. [Policy Epic–Use Case](epic-use-case-policy.md). Một SRS có thể tập hợp nội dung từ nhiều Epic. Khi chia lại Epic, requirement dùng chung vẫn giữ ID và nguồn chuẩn; cập nhật quan hệ phân bổ thay vì chép thành các bản riêng. Xem [requirement types, ID và traceability](requirement-types-identifiers-and-traceability.md).

IIBA phân loại Business requirements (mục tiêu thay đổi), Stakeholder requirements (nhu cầu của các bên), Solution requirements (Functional và Non-functional), và Transition requirements (phục vụ chuyển từ hiện trạng sang trạng thái mới). [IIBA Core Standard, mục 1.5](https://www.iiba.org/globalassets/standards-and-resources/core-standard/iiba-core-standard.pdf).

Áp dụng vào ví dụ: quản lý nhất quán người liên hệ là mục tiêu cần làm rõ; AM cần biết người đó đại diện công ty nào là nhu cầu của bên liên quan nghiệp vụ; cho phép gắn Contact vào Customer là hành vi chức năng. Một ngưỡng phản hồi cần đo là NFR; chuyển đổi dữ liệu quan hệ cũ khi go-live là transition. Các câu này mới minh họa loại thông tin, chưa đủ để coi là requirement đã duyệt.

## 2. Dịch các khái niệm BA sang kit

| Khái niệm quen thuộc | Cách sử dụng trong kit | Giới hạn của mapping |
|---|---|---|
| Business Case | Nguồn cho rationale, outcome và lựa chọn đầu tư của Capability | Capability không tự bao phủ phân tích chi phí/lợi ích và các phương án đầu tư |
| BRD — Business Requirements Document | Nội dung Capability, business/stakeholder requirements, constraints và decisions liên quan là đầu vào biên soạn | Một BRD có thể bao phủ nhiều Capability; không có quy tắc một Capability = một BRD |
| SRS — Software Requirements Specification | Tập hợp requirement từ Epic, shared models/controls và chi tiết/delta liên quan trong Epic theo scope/revision | Cần rà coverage và consistency toàn scope; danh sách Epic riêng lẻ chưa chứng minh SRS đầy đủ |
| FRD/FSD | Có thể dùng phần đặc tả chức năng của Epic để biên soạn theo template tổ chức | Cần thống nhất nghĩa các tên này trong glossary dự án |
| Use Case Specification | E03 giữ mục tiêu, trigger, điều kiện, đường chính và nhánh | Một Use Case thuộc một Epic |
| Technical Design | Solution/contract refs, đặc biệt E09/E13 | Phân biệt lựa chọn thiết kế với requirement; BA không tự quyết cơ chế kỹ thuật chưa được chốt |
| RTM — Requirements Traceability Matrix | Các quan hệ source → requirement/rule → model → Epic/AC → testcase/evidence | Trace có thể nhiều–nhiều; cần kiểm đúng revision và phần chưa phân bổ |

IIBA giới thiệu BRD với mục tiêu, scope, business requirements và constraints. IREB định nghĩa SRS là requirements specification cho một software system và phân biệt với SyRS. Các mapping trong bảng là diễn giải áp dụng cho CRM. [IIBA — BRD](https://go.iiba.org/free-download-business-requirement-document-BRD-template), [IREB — Glossary](https://cpre.ireb.org/en/downloads-and-resources/glossary).

Muốn bàn giao BRD/SRS, chọn phạm vi và revision, tập hợp nội dung chuẩn cùng references, rà phần thiếu và thực hiện review/approval theo thỏa thuận dự án. Đây là cách biên soạn hồ sơ, không phải tính năng tự xuất tài liệu hoặc chứng nhận tuân thủ ISO của kit. [Nguồn và CRM tailoring](standards-and-crm-tailoring.md) giữ giới hạn áp dụng chuẩn.

Hai điểm cần nhớ khi đọc tài liệu từ dự án khác:

- Kit có hai tầng Capability → Epic. Đọc [hướng dẫn viết](capability-and-epic-writing-guide.md) trước khi phân rã.
- BR giữ quy tắc nghiệp vụ. REQ dùng cho yêu cầu cần quản lý độc lập.

<a id="walkthrough"></a>

## 3. Theo một nhu cầu Customer–Contact đến Epic

Toàn bộ EX-* dưới đây là local locators của ví dụ đào tạo, không phải ID dự án được cấp. Các câu trả lời Business là giả định của bài học, không là approval hoặc policy CRM thật. Khi áp dụng vào dự án, dùng source/decision/revision thực tế và giữ câu hỏi chưa trả lời.

### Bước A — Tiếp nhận, hỏi trước những điều làm đổi cách hiểu

Input EX-N1: “Một người có thể đại diện nhiều công ty.” Trước khi vẽ màn hình hoặc chia ticket, BA hỏi:

| Câu hỏi | Câu trả lời giả định cho bài học | Tác động |
|---|---|---|
| Có cần tạo một Contact riêng cho mỗi công ty? | EX-D1: Giữ một Contact identity, liên kết nhiều Customer | Cần mô hình quan hệ; không nhân bản người chỉ để thể hiện công ty |
| Customer nào được gắn thêm Contact? | EX-D2: Customer đích phải Active tại thao tác gắn | Đây là guard của thao tác |
| Contact New/Inactive sẽ thế nào sau khi gắn thành công? | EX-D3: Tự chuyển Active | Gắn và activation nằm cùng kết quả thành công |
| Customer chuyển Inactive sau đó thì sao? | EX-D4: Không tự chuyển Contact Active sang Inactive | Guard lúc gắn không trở thành invariant liên tục |
| Gắn trùng, gắn lại quan hệ cũ và quyền được xử lý thế nào? | EX-Q1: Chưa quyết | Ghi gap ảnh hưởng selected slice, không tự chọn no-op/deny/reopen |

Đầu ra: nguồn trao đổi, những điều đã xác nhận, câu hỏi và phạm vi ảnh hưởng. Dùng [knowledge records](knowledge-records-and-evidence.md) để phân biệt Decision, Assumption, Constraint và nguồn chat/meeting. Nhu cầu được nêu trong chat chưa chứng minh đã có meeting hoặc approval toàn hồ sơ.

Prompt áp dụng, thay các chỗ trong ngoặc bằng dữ liệu thật:

> Dùng crm-setup-project trên workstream [id] để tiếp nhận notes [nguồn/revision]. Phân biệt source facts, quyết định có evidence, assumptions và câu hỏi. Liên kết hồ sơ liên quan; giữ phần chưa xác nhận ở trạng thái phù hợp.

### Bước B — Đặt Capability và chọn một phạm vi Epic

Khi bắt đầu từ function list/WBS/estimation, áp dụng [checkpoint nguồn scope](source-scope-and-decomposition-checkpoint.md) trước khi dùng số dòng làm allocation hoặc báo tiến độ. Giữ nguyên nguồn; số dòng estimation, số Epic candidates và số Epic đủ DoR là các thông tin khác nhau.

Trước khi đặt tên, tìm Capability/Epic hiện có và áp dụng [phép kiểm chọn cấp/cha–con](source-scope-and-decomposition-checkpoint.md#level-selection). Cây dưới là ví dụ có điều kiện; không biến mọi yêu cầu tra cứu thành Capability riêng hoặc mọi CRM thành một cây cố định.

Capability candidate EX-C1: “Quản lý Customer và Contact”. BA làm rõ vấn đề, người hưởng lợi, outcome, in/out scope và cách đánh giá. Không tự đặt KPI hoặc thời gian phản hồi để điền đủ ô. Dùng [Capability C01–C08](capability-specification-catalog.md) và `crm-define-capability`.

Epic candidate EX-E1 “Gắn Contact vào Customer” sở hữu mục tiêu tạo liên kết có hiệu lực. Epic tạo hồ sơ Contact cung cấp Contact ID; hai Epic dẫn model quan hệ/lifecycle dùng chung đúng revision. [Cây phân rã mở rộng](backlog-hierarchy-and-decomposition.md#workflow-3-2) đặt thêm các mục tiêu tạo, nhập và xuất hồ sơ Customer dưới cùng Capability.

Thử ranh giới bằng ba câu hỏi: các hành vi có cùng outcome và mô hình cần hiểu chung không; có thể nghiệm thu phạm vi này rõ ràng không; ai sở hữu những phần nằm ngoài nhưng bắt buộc phải dùng? Epic không mặc định tương đương Bounded Context hay một màn hình.

Một số tình huống để chọn trọng tâm, không phải taxonomy/issue types bắt buộc:

| Phạm vi đang phân tích | Cần chú ý | Khi xem lại cách nhóm |
|---|---|---|
| Tra cứu Customer/Contact | Query semantics, data scope, field visibility, empty/error states | Chỉ nhóm theo màn hình nhưng không có outcome người dùng |
| Tạo/sửa hồ sơ | Validation, duplicate, dữ liệu chung, audit | Chia riêng UI/API/DB thành các Epic cho cùng hành vi |
| Lifecycle | State, command, guard, side effect | Một thao tác trạng thái làm đổi dữ liệu của phạm vi khác nhưng chưa rõ owner |
| Quan hệ Customer–Contact | Identity, cardinality, history, uniqueness | Sửa profile và sửa relation bị trộn, không rõ nguồn dữ liệu chuẩn |
| Import/export | Mapping, lỗi theo dòng/lô, retry, quyền dữ liệu | Gộp vì đều dùng file dù outcome/acceptance khác nhau; chỉ tách khi có lý do thực tế |
| Integration/technical enablement | Consumer, contract, failure, output/quality cần đạt | Việc nhỏ chỉ cần PoC lại được nâng thành Epic |

Import dùng thường xuyên là chức năng sản phẩm; migration một lần để chuyển hệ thống là transition. Permission/NFR dùng chung vẫn áp dụng tại mọi hành vi liên quan, dù có công việc kỹ thuật riêng để hỗ trợ.

### Bước C — Viết flow và liên kết các mô hình cần thiết

Với Use Case “Gắn Contact vào Customer”, BA diễn đạt ngắn:

1. Người dùng chọn hai identity và yêu cầu gắn.
2. Hệ thống kiểm quyền, Customer Active và constraints quan hệ.
3. Nếu hợp lệ, thực hiện gắn và chuyển Contact New/Inactive sang Active.
4. Trả kết quả cho phép người dùng quan sát đúng liên kết theo quyền.

Preconditions gồm các đối tượng tồn tại và dữ liệu đầu vào theo contract. Success postcondition gồm đúng liên kết và Contact Active. Nếu Customer không Active, yêu cầu gắn bị từ chối, không tự đổi Customer để vượt guard. Nhánh trùng/relink, concurrency và lỗi giữa các bước vẫn cần chốt; chưa thể coi bốn dòng trên là đặc tả hoàn chỉnh.

Điểm cần giải thích lại bằng lời: “Customer Active khi gắn” và “Contact phải luôn có Customer Active” là hai quy tắc khác nhau. EX-D4 cho phép Contact giữ Active sau khi Customer chuyển Inactive. Nhầm guard thành invariant sẽ làm sai cả solution và tests.

Chọn model theo câu hỏi cần trả lời: flow cho đường đi; decision table cho tổ hợp điều kiện; state model cho transition; data dictionary cho identity/relation; permission matrix cho ai được làm gì. Dẫn [mapping E → model/evidence](catalog-check-model-mapping.md) và [D01 — Use Case](models/business-flows-and-use-cases.md). Diagram hữu ích khi cần nhìn nhánh/phối hợp; không bắt vẽ lại mọi thông tin đã rõ bằng bảng hoặc bước văn bản.

Prompt áp dụng:

> Dùng crm-specify-epic cho [Epic/revision], selected scope [hành vi]. Walkthrough từ trigger tới postcondition; liên kết rules/data/quyền/state. Ghi rõ expected result đã có nguồn và nhánh còn cần Business/TL/QA quyết định.

### Bước D — Chọn tình huống nghiệm thu cho Epic

EX-FLOW01: “Người dùng có quyền gắn Contact New/Inactive vào Customer Active; khi thành công, Contact chuyển Active để sử dụng đầu mối liên hệ đó.”

Giữ liên kết và kích hoạt trong cùng kết quả. Nếu một trong hai lỗi, phải làm rõ trạng thái sau lỗi trước khi bàn giao.

AC draft của EX-FLOW01:

| Locator | Điều kiện và thao tác | Kết quả mong đợi / mức đã rõ |
|---|---|---|
| EX-AC1 | Contact New, Customer Active, mọi quyền/constraints đạt; gắn thành công | Đúng hai identity được liên kết, Contact chuyển Active |
| EX-AC2 | Contact Inactive, cùng điều kiện hợp lệ; gắn thành công | Cùng Contact chuyển Active; không tạo Contact khác |
| EX-AC3 | Customer không Active; yêu cầu gắn mới | Không tạo liên kết từ yêu cầu bị chặn, giữ status Contact ban đầu |
| EX-AC4 | Trùng/relink hoặc lỗi giữa link và activation | Expected behavior chi tiết Pending; chưa báo toàn thao tác thành công khi thiếu postcondition |

EX-AC1/2 chưa chứng minh toàn Epic đủ rõ: quyền, relation constraints và EX-AC4 còn gap. Có thể tiếp tục refinement; chỉ chọn một phần độc lập khi chứng minh phần đó thực sự không phụ thuộc quyết định chưa có. Không bỏ permission/failure bắt buộc để tạo vẻ Ready.

Trace minh họa: EX-N1 → EX-D3 → rule tự activation → flow gắn → EX-FLOW01 → EX-AC1/2 → test conditions cho New và Inactive. Test run chỉ được bổ sung khi thực thi thật. Dự án dùng IDs/revisions theo [quy ước](requirement-types-identifiers-and-traceability.md), không sao chép EX-* làm registry thật.

### Bước E — Làm rõ solution, review và bàn giao

Dev/TL làm rõ contract và cơ chế đạt postcondition khi lỗi/đồng thời; QA cùng BA xác nhận oracle, test conditions và dữ liệu kiểm. BA không tự chọn DB transaction hay compensation chỉ để khép flow. `crm-design-solution` có thể diễn ra lặp với việc đặc tả và phân rã.

Khi bàn giao, pin revision của rule và model chung, ghi phần áp dụng trong Epic.


Review ghi findings, tác giả sửa bằng workflow authoring, rồi review lại revision. Chuẩn bị revision áp dụng và approval/merge theo [revision áp dụng/change control](revision-and-change-impact.md); kiểm DoR theo [gate](readiness-completion-and-approval-gates.md). Tạo draft, review đặc tả, revision áp dụng approval, đủ DoR và runtime acceptance là các kết luận riêng.

<a id="depth"></a>

## 4. Phân tích tới đâu là đủ cho bước đang làm?

| Thời điểm | Cần đủ để làm gì? | Phần có thể tiếp tục làm rõ |
|---|---|---|
| Mới nhận nhu cầu | Hiểu vấn đề, nguồn, bên liên quan nghiệp vụ, scope sơ bộ và câu hỏi ưu tiên | Chi tiết flow/solution, acceptance chưa chốt ghi Pending |
| Chọn phạm vi Epic | Có outcome, ranh giới, dependencies và shared controls cần điều tra | Những phạm vi tương lai chưa được chọn có thể giữ draft |
| Chuẩn bị selected slice để revision áp dụng | Requirement/model/solution/AC ảnh hưởng lát cắt đủ rõ, review và decisions đúng authority | Phần độc lập ngoài revision áp dụng tiếp tục refinement; ghi disposition và impact |
| Nhận Epic để triển khai | Có revision áp dụng/scope, đủ điều kiện DoR, input/quyền/dependency/capacity tương ứng | Dev quyết chi tiết tổ chức code trong constraints; không tự quyết business behavior còn thiếu |
| Hoàn tất | Có evidence đúng build/revision và acceptance theo gate áp dụng | Lợi ích sau sử dụng được đo theo kế hoạch riêng nếu authority cho phép |

Đây là bảng chỉ đường, không thay gate. Không đòi đóng mọi câu hỏi của cả Capability trước khi làm một scope độc lập. Đồng thời, tất cả yêu cầu áp dụng cho scope được chọn phải được xét: hạng mục “có điều kiện” cần quyết applicability, không tự bỏ vì chưa có thông tin. [Capability theo từng bước](capability-specification-catalog.md), [Epic catalog](epic-specification-catalog.md).

Sau mỗi lượt làm việc, BA nên nói được: “Tôi đang làm target/revision nào; đã làm rõ điều gì; còn quyết định nào chặn phần nào; ai cần trả lời; bước tiếp theo là gì.” Có thể dùng `hướng dẫn status theo yêu cầu` để hỏi next step từ hồ sơ hiện hành, không cần tạo report file cho mỗi câu hỏi.

## 5. Nhận ra cách dùng sai và sửa ngay

| Cách làm dễ gặp | Điều cần sửa |
|---|---|
| Tách riêng mỗi màn hình | Tìm kết quả dùng được và kiểm các màn hình phục vụ kết quả đó |
| Dùng câu trả lời AI làm Decision Approved | Xác minh nguồn, authority và scope; đề xuất vẫn là đề xuất |
| Các test dự kiến đều có tên nên báo QA Pass | Phân biệt coverage dự kiến với kết quả chạy và verdict thật |

<a id="practice"></a>

## 6. Thử tự giải thích và áp dụng

Hãy giải thích vì sao cần quản lý Contact, người nào cần liên kết Contact và điều gì phải đúng nếu liên kết thất bại.

Thử viết C01 và E01 riêng rồi so sánh với [ví dụ Pipeline](../assets/examples/capability-to-epic/01-business-input.md).

Prompt để bắt đầu trên dự án thật:

> Dùng crm-spec-kit. Tôi là BA, workstream [id], có nguồn [file/revision] và target [ID nếu đã có]. Hãy chọn bước phù hợp, làm phần phân tích trong phạm vi [scope], nêu câu hỏi ưu tiên và lý do. Dẫn lại rule/model có sẵn; giữ những điều chưa xác nhận. Cuối lượt cho biết một bước tiếp theo và input cần có.

Người hướng dẫn có thể dùng bài tập này để quan sát BA tự chọn workflow, tạo draft và chỉ ra gaps. Ghi chỗ BA phải hỏi trợ giúp để cải thiện guide. Structural validation hoặc tác giả tự làm bài không chứng minh onboarding đã được BA độc lập thử thành công.

Khi chỉ triển khai một phần Epic, đối chiếu [cách phân bổ dependency theo scope](knowledge-records-and-evidence.md#phân-bổ-dependency-khi-chỉ-bàn-giao-một-phần-epic). Scope viết bằng chữ không thay typed links mà gate sử dụng.
