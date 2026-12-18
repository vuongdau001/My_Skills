# Danh mục nội dung và tiêu chí Capability

Ưu tiên C05 cho định nghĩa chung, lifecycle, chính sách quyền và dữ liệu cùng nghĩa. Dùng [quy trình chuyển owner](engineer-guide.md#thực-thi-thay-đổi-đã-giao) để xử lý consumer. C07 xác minh invariant xuyên Epic, C08 tập trung quyết định chung.

Mã tài liệu: **CRM-CAPABILITY** · Gói CRM 4.5.0 · 18/12/2026

**Đọc khi:** tiếp nhận năng lực/phạm vi, phân rã thành Epic, nghiệm thu liên Epic. **Đầu vào:** nhu cầu và source có authority, constraints, các Epic hiện có. **Đầu ra:** Capability brief, scope allocation, phương pháp acceptance và quyết định; dùng [mẫu Capability](../assets/templates/capability-specification-template.md).

Capability chỉ ở Git. Không tạo issue type hay status mới. Không bắt một Capability có nhiều Epic, không viết lại state machine/data/API đã thuộc Epic/shared models; dẫn đúng revision.

| ID/tên | Nội dung cần có | Phép kiểm và điều kiện đủ | Người chuẩn bị/xác nhận |
|---|---|---|---|
| <a id="c01"></a>C01 — Nguồn và vấn đề | Capability ID, source, vấn đề/cơ hội, rationale, sponsor/authority | Đi ngược tới nguồn; giải thích ai gặp vấn đề và vì sao cần scope; không dùng ý kiến AI làm nguồn đã duyệt | BA / Business |
| <a id="c02"></a>C02 — Outcome và cách đánh giá | Kết quả mong muốn, population, phương pháp xác nhận; KPI nếu áp dụng | Reviewer nêu được điều kiện đạt/không đạt; KPI có unit/revision áp dụng hoặc kế hoạch đo/target/window/owner; missing target ảnh hưởng gate phải ghi Pending | Business + BA / đúng authority |
| <a id="c03"></a>C03 — Bên liên quan nghiệp vụ | Nhóm sử dụng, hưởng lợi, vận hành hoặc chịu tác động, nhu cầu và quyền lợi | Đối chiếu outcome, tác động và actor liên quan. Dẫn E02 cho actor, C08 cho thẩm quyền xác nhận; trách nhiệm SDLC trả trong chat hoặc hồ sơ bàn giao riêng khi được giao | BA / Business và leads |
| <a id="c04"></a>C04 — Phạm vi và ranh giới | In/out scope, assumptions/constraints, phạm vi giao từng giai đoạn | Mỗi item được giữ/loại/trì hoãn có quyết định; không loại dependency cần thiết khỏi scope để làm giả readiness | BA + PM / Business |
| <a id="c05"></a>C05 — Requirement/control dùng chung | IDs/versions của rule, NFR, data/permission/integration/transition chung | Tìm Epic áp dụng; không có hai policy trái nhau hoặc control bắt buộc chưa được phân bổ; model chi tiết tham chiếu | BA + TL/QA / authority nội dung |
| <a id="c06"></a>C06 — Phân bổ Epic và dependency | Fragment nguồn → một Epic–Use Case nhận mục tiêu, dependency, owner/capacity/mốc sơ bộ | Đi qua từng scope item: có Epic nhận hoặc gap; tìm trùng/giao thoa và cam kết dependency; không đòi estimate chi tiết mọi Epic từ đầu | BA + Dev/QA / PM |
| <a id="c07"></a>C07 — Acceptance liên Epic | Điều kiện nghiệm thu sản phẩm, hành trình liên Epic, data/control chung, phương pháp kiểm | Có expected result/observation cho mỗi AC; luồng giao thoa được phân bổ kiểm; Epic Done không tự thay acceptance Capability | BA + QA / Business, TL phần kỹ thuật |
| <a id="c08"></a>C08 — Quyết định, revision áp dụng và nghiệm thu | Revision/scope, quyết định và xác nhận nghiệp vụ, policy SDLC và evidence review/revision áp dụng/bàn giao | Không có câu hỏi chặn bị giấu; decision đúng authority/revision; khi bàn giao đủ scope/evidence và Business acceptance | BA điều phối / PM + Business |

Áp dụng [quy ước vai trò](artifact-writing-standard.md#business-and-sdlc-roles) khi lập C03 và C08.

Với C04/C06, dùng [checkpoint nguồn scope](source-scope-and-decomposition-checkpoint.md) khi tiếp nhận inventory hoặc thay allocation. Rationale cần dựa outcome/model/control/acceptance; mapping một owner chính trên mỗi dòng nguồn chưa chứng minh mọi fragment đã được bao phủ.

Khi tạo/đổi C04/C06, áp dụng [checkpoint chọn cấp và quan hệ cha–con](source-scope-and-decomposition-checkpoint.md#level-selection). Đối chiếu năng lực với Capability hiện có; kiểm cha–con lặp nghĩa và giải thích quan hệ một–một nếu có. Rationale thiếu là phần cần làm rõ; cây có outcome trùng nhưng không có vai trò riêng là finding phân rã.

## Cách review theo bước, không đòi đầy đủ quá sớm

1. **Cho phép làm rõ/phân rã:** C01–C04 có khung đủ giao việc, C06 có kế hoạch/owner, C08 ghi authority/questions. C05/C07 còn discovery được ghi rõ. Áp dụng DoR Capability hiện có; không tuyên bố đã đủ để code.
2. **Chốt phạm vi cho Epic:** scope chọn của C01–C08 được làm rõ tương ứng; các shared requirement ảnh hưởng phải có nguồn/quyết định; C06 không có gap allocation bị che. Epic tiếp tục làm chi tiết E01–E16 và revision áp dụng trước khi bàn giao triển khai.
3. **Hoàn tất phân tích toàn Capability:** mọi phạm vi hiện hành đều có revision áp dụng yêu cầu/solution tương ứng, allocation và acceptance đủ; phần chưa rõ không được lờ đi. Chốt một phần không bằng hoàn tất toàn bộ.
4. **Nghiệm thu Capability:** kiểm C07/C08 và toàn scope theo [gate Capability](readiness-completion-and-approval-gates.md#workflow-7-3). Business xác nhận sản phẩm trên phạm vi/build xác định; PM chốt hồ sơ.

Ở mỗi bước, đánh giá Q01–Q07 cho target; dùng mô hình khi có tác động, không bắt mọi Capability có đủ D01–D10. Applicability/unknown/verdict có evidence và reviewer theo [quy trình review](requirements-review-process-and-verdicts.md). Catalog C là cách áp dụng CRM, không phải mẫu bắt buộc của framework khác.

## Nghiệm thu sản phẩm khác đánh giá lợi ích

C02 ghi riêng (a) kết quả cần có để nghiệm thu sản phẩm, (b) lợi ích cần quan sát sau khi sử dụng. Ví dụ giả định: chứng minh workflow CRM đúng là acceptance sản phẩm; giảm thời gian xử lý thực tế cần observation window, dữ liệu so sánh và business owner sau go-live. Không đặt số phần trăm giả và không báo lợi ích đã đạt chỉ vì Capability Accepted.

Nếu hợp đồng/authority quy định lợi ích là điều kiện nghiệm thu thì ghi rõ và tuân theo; không tự tách để đóng sớm. Nếu được đo sau acceptance, ghi kế hoạch theo dõi và kết quả Pending cho tới khi có dữ liệu. Outcome định tính vẫn phải có phương pháp/điều kiện đánh giá, không dùng “cải thiện trải nghiệm” không thể kiểm chứng.

**Evidence:** source/outcome record, scope allocation/trace, shared refs, acceptance method, reviewed revision và decisions. Thiếu đầu vào = Chưa kiểm; gap/conflict = Không đạt cho bước ảnh hưởng; phần không áp dụng có reason/authority. PM không thay chuyên môn, AI không điền quyết định còn thiếu.

## Nội dung hiện hành và nơi sở hữu

C01–C04 giữ nhu cầu, outcome và ranh giới hiện hành; proposal/gap còn thực phải được nhận diện rõ. C05 chỉ rõ nơi định nghĩa requirement/control dùng chung; tham chiếu DEC/CST/ASM/shared model đúng revision, không chép thành định nghĩa cạnh tranh. Không đưa layout, validation field hoặc câu lỗi cục bộ lên Capability; rule dùng chung có thể thuộc CAP/shared model, không bắt mọi rule thành DEC.

C06 giữ allocation được chọn và lý do có căn cứ; không nối lịch sử các lần phân rã. C07 kiểm kết quả và tác động dây chuyền liên Epic, không lặp toàn bộ AC cục bộ. C08 tách quyết định đã xác nhận, câu hỏi mở và trách nhiệm bàn giao. Duyệt tổ chức khác xác nhận nghiệp vụ.

Kết luận ASM thuộc trách nhiệm Capability có thể cập nhật trực tiếp vào mục sở hữu cùng evidence, revision và consumers theo [knowledge records](knowledge-records-and-evidence.md#đóng-assumption-theo-nơi-sở-hữu-kết-luận), không cần DEC trung gian. Không xoá gap hoặc làm mất phạm vi chưa kiểm để tạo cảm giác final.

## Ranh giới nội dung C01–C08

Áp dụng [nguyên tắc tối giản](artifact-writing-standard.md#nội-dung-tối-giản-và-một-nơi-sở-hữu). Giữ nghĩa vụ catalog và độ sâu phù hợp bước đang xét; không chép quy trình kit hoặc dựng thêm quyết định để đủ template.

| Mục | Nội dung sở hữu | Dẫn sang nơi khác |
|---|---|---|
| C01 | Ai gặp vấn đề gì, nguồn và rationale cần Capability riêng; sponsor/authority hoặc gap | Rule chi tiết về C05/Epic; trạng thái xác nhận về C08. Không bỏ rationale vì cho là hiển nhiên. |
| C02 | Outcome, nhóm được đánh giá và phương pháp đánh giá tổng quát | C07 giữ hành trình chứng minh. Không tự tạo KPI; chỉ số chưa chọn có thể bỏ, nhưng nghĩa vụ lợi ích/hợp đồng còn mở phải giữ ở C08. Chỉ số được chọn vẫn cần kế hoạch đo. |
| C03 | Bên liên quan, quyền lợi cần bảo vệ và hành trình nghiệp vụ | Actor/quyền cụ thể tại Epic; câu hỏi stakeholder ở C08. |
| C04 | Trong/ngoài phạm vi, giai đoạn, ranh giới, giả định và ràng buộc ảnh hưởng | C06 giữ nơi nhận. Thuộc Capability khác không có nghĩa Customer không cần dependency đó. |
| C05 | Nghĩa vụ chung, nơi định nghĩa và consumer | Rule/validation/state/API chi tiết tại hồ sơ sở hữu. CTL là mã cục bộ tùy chọn. |
| C06 | Phạm vi nguồn → Epic hoặc gap, rationale phân bổ và dependency | Có thể gộp mapping nguồn vào bảng Epic; phải thấy nguồn tách nhiều nơi và fragment chưa nhận. Chỉ giữ kế hoạch dependency riêng, không chép quy trình điều phối chung. |
| C07 | Bối cảnh, hành trình xuyên Epic, kết quả phối hợp và liên hệ outcome | Không lặp nhu cầu/outcome C02, AC cục bộ hoặc chi tiết implementation/testcase. Không cố định số ACC hoặc ép thành bảng. |
| C08 | Xác nhận hiện hành theo scope/revision, quyết định/điểm mở, căn cứ, bên xác nhận và điều kiện riêng còn chặn | Chi tiết quyết định dẫn hồ sơ sở hữu; review evidence dẫn hồ sơ review. Không mặc định nhúng bảng tự kiểm C/Q, lịch sử sửa hoặc quy trình chuyển bước chung. |

Rút gọn không đóng câu hỏi thay BA. Khi câu hỏi có kết luận, cập nhật nơi sở hữu cùng căn cứ và consumer; không chỉ xóa câu hỏi để tạo cảm giác đã hoàn tất. Khi nội dung đã xác nhận có authority/evidence hợp lệ đúng phạm vi thì tái dùng, không yêu cầu chốt lại máy móc.

## Đọc lại CAP như người tiếp nhận yêu cầu

Khung ban đầu có thể chỉ có C01–C04, câu hỏi và nguồn. Đừng suy diễn kế hoạch phân bổ hay người phê duyệt. Chỉ đánh giá điều kiện chuyển bước khi được yêu cầu. Dùng [phép thử bảo toàn ý nghĩa](capability-and-epic-writing-guide.md) khi tài liệu đã có Epic.

| Mục | Câu hỏi cho người viết | Ví dụ đúng mức | Dấu hiệu cần xem lại |
|---|---|---|---|
| C01 | Nếu chưa có hệ thống mới, người dùng thiếu điều gì? | AM cần theo dõi nhiều nhu cầu tại một nơi | Chỉ ghi tên chức năng tạo mới |
| C02 | Ai sẽ ra được quyết định gì? | Lead đánh giá được triển vọng từng khách hàng | Đếm màn hình hoặc tự đặt KPI |
| C03 | Công việc đi qua những ai? | AM ghi nhận, Lead xem danh mục, FC đối soát | Mô tả nút bấm hoặc danh sách người duyệt tài liệu |
| C04 | Trách nhiệm bắt đầu và kết thúc ở đâu? | Nhận thông tin khách hàng từ hồ sơ gốc | Liệt kê lại toàn bộ Epic |
| C05 | Điều gì phải đúng trong nhiều thao tác? | Một khách hàng có nhiều cơ hội riêng | Sao chép điều kiện của từng form |
| C06 | Vì sao kết quả này có thể bàn giao riêng? | Tạo kết thúc khi có thể truy lại cơ hội | Gán một Epic cho mỗi API |
| C07 | Những phần đã giao phối hợp đúng chưa? | Tạo B, cập nhật A rồi đối chiếu cả hai trên danh mục | Chỉ cộng số AC đạt |
| C08 | Ai có quyền chốt và việc gì đang bị chặn? | Chưa chốt định nghĩa dự báo nên chưa thể nghiệm thu tổng số | Sao chép toàn bộ câu hỏi cục bộ |
