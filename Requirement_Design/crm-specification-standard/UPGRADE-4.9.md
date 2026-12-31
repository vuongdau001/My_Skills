# CRM Spec Kit 4.9.5

## Thiết kế và chuyển đổi

Giữ review-2 và capture-1. Bật từng ca bằng `testSurface`. Đặt danh sách ID bắt buộc trong `targets[epic].objectiveCases` của contract. Giữ baseline và duyệt thay đổi inventory trước khi chuyển đổi. Không cập nhật tự động hash của lượt cũ.

- Ghi `objective`, `riskDetected` và `boundary` gồm entry, exit, inScope, outOfScope (mỗi mục có behavior và owner). Ghi nghĩa vụ chưa phân công tại `boundary.open`. Không dùng PASS của phần UI để chốt nghĩa vụ còn mở.
- Chọn FE_BLACKBOX cho UI/FILE, API_BLACKBOX cho API công khai hoặc INTEGRATION_BLACKBOX cho quan sát liên hệ thống. Không tạo ca mới chỉ để thu thêm bằng chứng. Tái sử dụng quan sát trong cùng lần thực hiện nếu đủ căn cứ.
- Mỗi check ghi `minEvidence` gồm observe, where (danh sách tầng khớp proof.layers), sufficientWhen và ifUnavailable nếu cần. Kế thừa expected từ obligation hoặc khai báo riêng. Tối đa một check trong ca kế thừa nguyên câu của một obligation. Khai báo biến trong setup. Rule ngữ nghĩa chỉ gợi ý. Kỳ vọng mô tả không tự cấp PASS khi thiếu proof.expected.
- Với ca chuyển đổi, khai báo `migration` gồm kind, reason và fromChecks (ID mới tới danh sách ID cũ). W chỉ sửa diễn đạt. E cần rà lại bằng chứng. S cần kiểm lại hành vi thay đổi. designHash bao gồm thiết kế, caseHash gồm cả obligation. Phải đối chiếu phiên bản cũ trước khi dùng lại bằng chứng.
- Runner gọi `kit_capture.begin_execution` ngay trước thao tác. Gắn executionId, sequence (tăng dần từ 1, không trùng), observedAt có múi giờ vào từng quan sát tại lúc đo. Chốt capture sau khi đo. Cùng ca dùng một tài khoản, fixture và setup thực tế. Không nối lần mở URL khác. Chạy lại dùng ID mới. Kit kiểm tra khi ghi và khi đọc lại. Không dùng ID để thay thế bằng chứng thực tế.
- Kiểm tra JSON và HTML với baseline và lịch sử. Ca cũ chưa chuyển đổi vẫn dùng quy tắc cũ. Giữ nguyên kết quả gốc và tách mô phỏng khỏi bằng chứng thật.
- Từ 4.9.1, mọi phép kiểm `PASS` và `FAIL` có tầng `UI` trong `capture-1` / `run-3` đều bắt buộc có `image` hợp lệ (`name`, `file`, `sha256`, `screen` khớp màn hình đo, **`annotated: true`** — ảnh PASS khoanh vùng chứng minh đạt, ảnh FAIL khoanh vùng lỗi). Cấm tái sử dụng cùng ảnh (`name` hoặc `sha256`) giữa 2 test case khác nhau; các check trong cùng 1 case được phép dùng chung. Các lượt lịch sử ghim trong `capturePolicy.legacy` giữ nguyên tương thích ngược.

## Coverage

### Thiết kế model

Chọn kỹ thuật theo hành vi trong từng mục Epic. Dùng nhãn hiện có. Ghi căn cứ, miền giá trị, tổ hợp khả thi và loại trừ trong model. Khi BA chưa chốt, phân tích riêng từng phương án và giữ trạng thái chờ.

| Hành vi | Kỹ thuật và căn cứ để kết luận đủ |
|---|---|
| Quyền theo vai trò và trạng thái | Bảng quyết định. Liệt kê tổ hợp khả thi, kết quả cho phép và từ chối. Giải thích các cột gộp hoặc loại. |
| Vòng đời | Đối chiếu từng chuyển hợp lệ và chuyển bị cấm theo nguồn. Thử lệnh tại trạng thái kết thúc. Khi kết quả phụ thuộc bước trước, xét cặp chuyển liên tiếp (1-switch). |
| Miền dữ liệu | Phân hoạch theo hành vi. Chọn đại diện từng lớp hợp lệ và lỗi riêng. Với biên có thứ tự, xét ngay dưới, tại và ngay trên biên theo độ chính xác được phép. |
| Tìm kiếm, lọc | Chọn mẫu phân biệt các thuật toán có thể nhầm. Với contains, tìm ABC trong ABC, ABC1, XABC2 và XYZ. Nếu mọi mã khớp đều bắt đầu bằng ABC, startsWith sai vẫn qua. |
| Bất biến, ghi dữ liệu | Đối chiếu ma trận tạo, đọc, sửa, xóa. Đọc trước và sau cùng khóa. Tổng không đổi chưa chứng minh từng bản ghi hoặc hệ thống liên quan không đổi. |
| Đồng thời, lỗi phụ thuộc | Nêu thứ tự xen kẽ, điểm chèn lỗi, trạng thái sau lỗi và sau thử lại theo nguồn. Nếu chưa rõ rollback, ghi câu hỏi. |

### Thiết kế ca và phản biện

1. Từ từng dòng yêu cầu, đối chiếu nghĩa vụ → nhánh → ca → phép kiểm → bằng chứng và truy ngược. Chỉ rõ phần thiếu, chờ hoặc ngoài phạm vi và căn cứ loại trừ. Đừng suy ra đủ từ số ca.
2. Điều kiện nào cần khởi tạo riêng hoặc kết luận độc lập? Tách ca nếu không thể chấm riêng trong một lượt. Giữ nhiều check cho cùng thao tác. Khác vai trò có thể dùng ma trận nếu ghi được kết quả từng ô. Giữ chuỗi nhiều người khi chính chuỗi là mục tiêu.
3. Nếu thực hiện sai như riskDetected, mẫu nào khiến phép kiểm thất bại? Ví dụ phân biệt khớp đầu và giữa chuỗi. Khai báo biến trong setup kèm ý nghĩa và ví dụ. Giữ nguyên token trong bước thực hiện.
4. Tester có thể thu đủ bằng chứng từ action không? Phân biệt quan sát request UI, gọi trực tiếp để thử từ chối và đọc lại cùng khóa. Nút ẩn không chứng minh API từ chối. Lỗi mạng hoặc sai dữ liệu không chứng minh đúng lý do từ chối.
5. Kết luận có vượt tầng quan sát không? Rà cả expected kế thừa. Chỉ kết luận trong boundary. Tách phần chờ khi phần đã chốt có thể chấm độc lập.

LAYER_ACTION_MISMATCH chỉ gợi ý rà thủ công khi phép kiểm yêu cầu từ chối hoặc đọc lại qua API nhưng thiếu dấu hiệu thao tác tương ứng. Cảnh báo không đổi verdict. Không có cảnh báo cũng không chứng minh đủ coverage.

## Kiểm tra thiết kế 4.9.3

Giữ định dạng review-2 và capture-1. Các thuộc tính sau đặt trên từng check. Khi thiếu khai báo tùy chọn, không suy ra mệnh đề từ câu chữ.

- `supportingReports` là danh sách không lặp gồm DB, CONFIG, PERFORMANCE. Khi có báo cáo, thêm AUDIT vào proof.layers và minEvidence.where. Chỉ khai báo khi cần nguồn độc lập. Thiếu báo cáo lúc thu thập cho kết quả INSUFFICIENT_EVIDENCE. DB cần db.method (SQL hoặc STORAGE_RECONCILIATION), queryId, recordKey, rowCount nguyên không âm. CONFIG cần outputs.configurationId, environment, effectiveAt. PERFORMANCE cần outputs.reportId, metric, window, loadProfile, sampleCount nguyên dương. Người rà vẫn cần xác nhận đúng bản ghi và nguồn đo.
- `claimLayers` liệt kê tầng mà check kết luận. Mỗi tầng phải có trong proof.layers hoặc supportingReports của chính check. boundary.open không miễn trừ cả ca.
- `comparison` gồm afterOutput trỏ tới khóa proof.expected và đúng một trong beforeInput trỏ tới proof.inputs hoặc fixtureRef khớp fixtureId lúc chạy. Với trạng thái biến động hãy thu giá trị thực trước và sau theo cùng khóa. Khai báo này kiểm tra liên kết, chưa tự suy ra hai giá trị phải bằng nhau.
- Gắn questionRef vào proof.rule khi quy tắc chịu quyết định mở của nghĩa vụ. Dùng domainStatus open hoặc unknown đến khi chốt. Câu hỏi của check khác không chặn kết luận độc lập. Vi phạm cấu trúc xem tại audit.checkFindings. REVIEW_STORAGE_STEP chỉ gợi ý phân biệt bước chuẩn bị, đo thời gian và yêu cầu đối soát.
- Với một --test-baseline, kit đối chiếu migration tự động khi ca thay đổi. Nếu truyền nhiều bản lịch sử, dùng --test-migration-base cùng đường dẫn một bản đã truyền để chọn đúng mốc. W thay đổi setup hoặc action cần người rà. E cho phép thêm bằng chứng, giữ yêu cầu cũ. S có thể đổi kỳ vọng, vẫn phải rà khi mất báo cáo hoặc tầng bắt buộc. Không dùng kết quả cũ làm kết luận mới. Cảnh báo migration không chặn chạy lại độc lập.
- Chạy `python3 -B -m unittest discover -s tests` để kiểm tra 60 mẫu BAD, GOOD, EDGE trên ba miền cùng các test hiện có. Mỗi lỗi mới cần mẫu tái hiện và đối chứng. Đo riêng từng rule trên dữ liệu có nhãn. Với suy luận ngữ nghĩa cần ít nhất 30 cảnh báo đã rà, từ 80% cho gợi ý, 95% cho cảnh báo và 99% mới xem xét chặn sau kiểm chứng độc lập.

## Dữ liệu đối chứng 4.9.4

Đặt `designedSamples` hoặc `techniqueCoverage` trong `checks[].proof.rule`. Giữ nguyên kind và luật runtime đang có. Nếu chưa có rule, dùng `kind: design_only` khi đã có `proof.expected` độc lập. Đọc `audit.sampleAnalysis[caseId][checkId]` và chi tiết phép kiểm trên Review Hub. Mẫu yếu tạo NON_DISCRIMINATING_TEST_DATA, thiếu điều kiện tạo TECHNIQUE_COVERAGE_GAP. Quyết định mở cần domainStatus open và questionRef. Ghi rõ phương án giả định và chỉ dùng kết quả để thảo luận.

Ví dụ kiểm tra tìm chuỗi con không phân biệt hoa thường.

```json
{"kind":"design_only","designedSamples":{"family":"string_match","needle":"Ab","rows":[{"value":"Ab","expected":true},{"value":"Ab1","expected":true},{"value":"xaBy","expected":true},{"value":"XYZ","expected":false}]}}
```

Ghi kết quả chuẩn từ yêu cầu trước, không sao chép kết quả ứng dụng. Kit từ chối kết quả mẫu trái với phép tính chuẩn. Điểm bằng số biến thể bị ít nhất một mẫu phân biệt chia cho số biến thể cố định của nhóm. Dòng minh chứng tính từ 1. Với tổng hợp, một tập bản ghi là một mẫu. Điểm chỉ mô tả tập biến thể đã chọn, không dùng làm điểm chất lượng toàn bộ case hoặc thay cho kết quả chạy.

| family | Dữ liệu | Lỗi giả định |
|---|---|---|
| string_match | needle, rows gồm value và expected boolean | khớp tuyệt đối, tiền tố, hậu tố, phân biệt hoa thường, trả tất cả |
| filter_boolean | operator AND hoặc OR, mỗi dòng có values boolean cùng độ dài và expected boolean | đổi phép toán, bỏ từng điều kiện |
| page_aggregation | rows gồm id, page tính từ 1, amount và include. expected gồm count và total theo mã duy nhất đã lọc, cùng đơn vị | chỉ trang đầu hoặc cuối, đếm trùng, bỏ lọc |
| rounding_order | order product hoặc rate, scale 0..12. Mỗi dòng có quantity, rate, expected. Dùng HALF_UP khi làm tròn | đảo thứ tự, cắt phần dư về 0 |

Dùng số nguyên hoặc chuỗi thập phân dấu chấm. Với techniqueCoverage, cung cấp samples và miền độc lập có căn cứ. Đối chiếu từng mẫu với setup và thao tác. Không tự lấy danh sách mẫu làm miền chuẩn.

- boundary dùng bounds và step dương. Với mỗi biên xét ngay dưới, đúng biên, ngay trên.
- partition dùng required liệt kê nhãn lớp. transition dùng required là các bộ [nguồn, đích, allow hoặc deny] trong cùng một loại sự kiện.
- decision_table và pairwise dùng dimensions là các danh sách giá trị. Mỗi mẫu là một tổ hợp. exclude chỉ chứa row kèm reason. Kiểm cặp trên tập tổ hợp khả thi sau loại trừ. Chỉ số cột bắt đầu từ 0. Tối đa 4096 tổ hợp.
- Chỉ kết luận về độ phủ miền khai báo. Nếu chưa có dữ liệu cấu trúc, ghi chưa đo. Không suy ra đạt từ việc thiếu cảnh báo.

## Phản ví dụ 4.9.5

Chọn một kết quả sai vẫn có thể lọt qua tiêu chí hiện tại. Ghi ở cấp check, cùng cấp với proof.

```json
{"probes":[{"kind":"readback","field":"savedShare","wrong":50}],"proof":{"layers":["API"],"expected":{"savedShare":60}}}
```

Mỗi mẫu sai phải khác giá trị đúng và cùng kiểu. Chọn exact_set để so tập mã và số lần xuất hiện, content cho nội dung có thứ tự, identity cho khóa hoặc phiên bản, readback cho giá trị đọc lại, side_effect cho thay đổi ngoài dự kiến, boundary cho biên. Với tập động, đối chiếu từng mã với nguồn độc lập, giữ danh sách gốc cùng bằng chứng. Với biên, ghi N−1, N và N+1 theo đơn vị đã chốt. Dùng techniqueCoverage khi có miền xác định.

Khai claimLayers cho từng kết luận. Tách quyền tra cứu khỏi quyền ghi. Tách yêu cầu mở thành nghĩa vụ pending và gắn decisionRef đúng question. Không áp công thức tổng danh mục cho làm tròn đơn giá. Không suy ra yêu cầu từ từ khóa. Phản ví dụ chỉ kiểm trường đã khai báo, không chứng minh dữ liệu thu thập là thật hoặc đủ. Thiết kế cũ không có probes vẫn đọc được. Thay bằng chứng cần đánh giá lại kết quả cũ.
