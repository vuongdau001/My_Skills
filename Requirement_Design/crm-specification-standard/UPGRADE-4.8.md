# CRM Spec Kit 4.8.3

## Thiết kế và đối soát

Giữ [Review Hub v8 và run-1](UPGRADE-4.7.md). Thiết kế review-1 vẫn đọc được với nhãn chưa đối chiếu độc lập. Dùng review-2 khi cần quản lý nguồn chung. Mỗi hồ sơ có thêm contract (đường dẫn JSON tương đối từ repo) và basisHash. Chỉ thay đổi thiết kế khi có giao việc. Không tự động sửa requirement hoặc kết luận phê duyệt từ việc chọn thử.

1. Đọc CAP, EPIC, domain, DEC và bằng chứng họp trước. Lập danh mục điều kiện và câu hỏi con độc lập với testcase. Mỗi chiều có thể thay đổi riêng cần một mã. Tách bất biến khỏi lựa chọn mở. Ghi xung đột cùng căn cứ và người chốt. Khi một điều kiện chỉ đúng với một kênh, thử các kênh còn lại và ghi rõ thay đổi.
2. Lập review-contract-1 trong repo. sources ánh xạ đường dẫn nguồn Markdown, TXT hoặc CSV tới SHA-256 của nội dung đọc dạng UTF-8, chuẩn hóa xuống dòng như Python read_text. Đưa vào mọi nguồn chi phối gồm nguồn của quyết định chung. targets ánh xạ target tới file JSON tương đối từ repo và bốn bảng dưới đây. Khai báo shared rỗng nếu không có quyết định chung.
3. cases ánh xạ mã ca tới danh sách mã nghĩa vụ sắp xếp. obligations ánh xạ mã nghĩa vụ tới bộ [mã câu hỏi hoặc chuỗi rỗng, danh sách dòng nguồn sắp xếp, pending]. decisions ánh xạ câu hỏi → phương án → ca → chế độ. Mỗi phương án phải xét cùng tập ca. check kiểm lại, replace thay điều kiện hoặc bước, skip không áp dụng, add kích hoạt ca dự phòng đã thiết kế. Ghi mode trên từng changes cùng expected. Nếu chưa có ca thì khai báo gap. decisionText lưu chữ ký tiêu đề, prompt, nguồn và phương án để phát hiện thay đổi sau rà soát.
4. shared ánh xạ mã chính sách tới members (target → câu hỏi con), options (mã → nhãn chuẩn), state (open, proposed hoặc conflict), reason và sources (các đường dẫn đã ghim). Dùng cùng mã và ý nghĩa cho các lựa chọn tương ứng. Mỗi target có thể thêm incompatible gồm các phần tử có when (câu hỏi → lựa chọn) và message.
5. Các hàm trace(design) và decision_text(design) trong scripts/kit_test_review.py tạo bảng ứng viên. So sánh với danh mục độc lập, xem từng chênh lệch trước khi ghi. Không tái tạo đè danh mục trong lệnh kiểm thử. Sau đối chiếu, basisHash = canonical(basis(book, target)). Khi nguồn đổi, đọc diff, kiểm tra ca phụ thuộc và cập nhật chữ ký sau khi rà soát. Đổi căn cứ làm thay đổi phiên bản phép kiểm, giữ lịch sử bằng --test-baseline.
6. Dựng từng EPIC bằng kit.py view --view test --test-design như 4.7. Dùng --format json --test-choices /path/choices.json để mô phỏng với một object mã câu hỏi → mã lựa chọn. Đọc audit.preview theo target và ca, audit.warnings, audit.gaps và audit.untraced. Phiếu HTML cục bộ không ghi lựa chọn sang file khác. Quyết định chung mâu thuẫn bị từ chối khi đối soát JSON. Chọn thử không cho phép ghi PASS trên nghĩa vụ chờ chốt.

## Giới hạn

sourceDecisions chỉ so tên cha. inventory matched chỉ xác nhận đối chiếu danh mục đã khai báo. Dòng chưa gắn nghĩa vụ trực tiếp có thể là ngữ cảnh, cần người review phân loại. Không dùng số lượng hay hash làm bằng chứng bao phủ đầy đủ. So sánh ngữ nghĩa và phát hiện mâu thuẫn chưa khai báo vẫn cần BA/QA. Nguồn thay đổi trong cùng danh mục sẽ yêu cầu rà soát lại toàn nhóm.


## Phạm vi bằng chứng từng phép kiểm

Với thiết kế có đối chiếu, khai báo `proof` cho từng phần tử `cases[].checks` và lưu độc lập ở `targets[epic].execution[caseId][checkId]` trước khi tính basisHash. Giữ baseline JSON trước khi sửa. Bản cũ thiếu execution chỉ dùng để tra lịch sử. Kiểm tra thử nghiệm trên bản sao, không tự sinh lại danh mục khi có sai lệch.

- `layers` là danh sách tối thiểu trong UI, API, DB, INTEGRATION, AUDIT, FILE, PERFORMANCE, CONFIG. Tách từng tầng có thể kết luận riêng. Ghi `screen` cho UI có ràng buộc màn hình, `inputs` cho mẫu bắt buộc và `expected` cho giá trị so sánh có kiểu. Ví dụ `{"layers":["UI"],"screen":"/create","inputs":{"nativeZoomPercent":75},"expected":{"labelsVisible":true}}`. Chỉ dùng `splitFrom` khi tách từ một phép kiểm cụ thể trong cùng ca.
- Với hồ sơ lịch sử dùng `run-2`. Mỗi PASS, FAIL, DRIFT có `basis` gồm mã dòng nguồn của nghĩa vụ, `evidence` tương đối từ repo, `evidenceHash` SHA-256, ghi chú bốn nhãn và `actual` gồm layers, data, steps, observed, screen khi có UI. Ghi inputs và outputs từ quan sát thực. PASS và FAIL đều cần đúng mẫu, đủ tầng và đủ khóa đầu ra theo thiết kế. FAIL cần bugRef ở ca. Thiếu phép đo thì ghi NOT_RUN hoặc BLOCKED kèm lý do. Điều kiện chưa chốt dùng PENDING. Trong run-2, DRIFT dùng cho chênh lệch cần xác minh.
- Với lỗi hoặc chênh lệch UI, thêm tên ảnh vào screenshots của ca và `image` ở phép kiểm gồm name, file tương đối từ repo, sha256, screen, annotated. Thiếu ảnh, thiếu nhãn hoặc cần xem lại chú thích sẽ có cảnh báo. Ảnh khai báo sai tên hoặc sai hash chặn xuất. Người review phải đọc nội dung, kiểm chứng vùng khoanh, đối chiếu màn hình và xác nhận quan sát. Hash chỉ kiểm tra file có thay đổi.
- Đối soát dùng EVIDENCE_REAUDIT, cùng environment, sau LIVE_RUN gần nhất, với baseRun, baseDesignHash và baseDigest (hàm canonical của kit trên JSON lần chạy). Ghi fromCheck, excerpt nguyên văn từ note gốc và reviewReason cho mỗi kết luận. Không dùng lần đối soát để ghi nhận thao tác mới. Khi thiết kế đổi, truyền `--test-baseline` với JSON view gốc cùng hai `--test-run` cho lượt chạy và lượt đối soát. Đối chiếu lịch sử riêng trước khi chấp nhận thay đổi verdict.

- Khi Markdown ghi designHash khác với lượt gốc, bổ sung cả hai baseline để kiểm tra. Hồ sơ cũ có cảnh báo. Với run-2, thiếu baseline hoặc đổi nghĩa vụ sẽ chặn xuất. Nếu chỉ điều chỉnh mô tả điều kiện và thao tác, đọc cảnh báo và kiểm lại khả năng tái lập.

## Quy tắc thực thi và chấm kết quả run-3

1. Dùng review-2 và lập `targets[epic].lineReview` cùng `execution`. Mỗi dòng normative chưa gắn nghĩa vụ, chưa loại có căn cứ, cần mục theo mã L với hash của dòng, reason và state. Dùng open khi còn nghi vấn, context khi đã xác minh chỉ là ngữ cảnh, duplicate kèm links tới nghĩa vụ, decision kèm links tới câu hỏi. Mở lại khi nguồn đổi. Thiếu mục sẽ chặn xuất. Có mục open vẫn cho review, chưa được coi là phủ đủ. Không sửa danh mục chỉ để làm mất cảnh báo.
2. Ghi `schema` là `run-3` cho lượt mới, lấy designHash từ JSON view trước khi chạy. Giữ cấu trúc tệp, định danh, căn cứ, hash, ảnh và trường actual như run-2. Không nhập thủ công verdict toàn ca. Mỗi subCheck phải có id, target và obligationId khớp thiết kế, verdict, note, reason giải thích đối chiếu và nextStep nêu việc tiếp theo. PASS có thể ghi đã đủ, lưu bằng chứng. Với nhiều tầng cùng một phép kiểm, thêm `actual.byLayer` ánh xạ từng tầng sang quan sát riêng biệt. Tách phép kiểm khi có thể kết luận độc lập. Ghi bốn nhãn trong note. FAIL cần bugRef ở cấp ca. Ảnh nằm trong screenshots cạnh HTML và khai báo image tại phép kiểm.
3. NOT_RUN khi chưa làm hoặc chưa chạy đúng mẫu. BLOCKED cần blocker cụ thể. PENDING cần quyết định chưa chốt. INSUFFICIENT_EVIDENCE khi đã quan sát nhưng chưa đủ so sánh, vẫn cần actual, basis, evidence và evidenceHash. Dùng `drift` như cờ có expected trùng kỳ vọng và observed trùng quan sát, hai vế phải khác. Chỉ gắn khi có bằng chứng chênh lệch. Không dùng DRIFT làm verdict trong run-3.
4. FAIL ưu tiên cao nhất. Toàn PASS cần hết quyết định chi phối. Có PASS cùng kết quả khác và không FAIL thì PARTIAL. Khi chưa có PASS hoặc FAIL, ưu tiên thiếu bằng chứng, chờ quyết định, bị chặn, chưa chạy. Bộ lọc theo phép kiểm đếm mỗi ca một lần trong mỗi nhóm, các nhóm có thể giao nhau.
5. Khi ẩn đối soát, giữ lượt thật gần nhất và ghi rõ mốc cũ. Không chuyển kết quả cũ thành PASS của thiết kế mới. Lượt lịch sử run-1 và run-2 giữ nguyên nhãn gốc. Trình bày sáu phần từ điều kiện, điều khoản, kỳ vọng, quan sát tới lý do và việc tiếp theo. Kiểm thủ công tính trung thực của ảnh, log và phép so sánh.
6. Với Pipeline, đếm WO theo mã Pipeline sau khi xử lý xong. Không suy ra số WO từ Project Code. Khi đổi Service, chuẩn bị hai mẫu có bằng chứng danh mục, một mã mất hiệu lực và một mã còn hợp lệ. So riêng giao diện, lệnh gửi và dữ liệu đọc lại. Chỉ thấy cùng danh sách chưa đủ chứng minh sai lệch.
7. Không chấp nhận giá trị giữ chỗ (`?`, `-`, `—`, `...`, `TBD`, `TODO`, `N/A`, `placeholder`) trong `reason`, `nextStep`, `blocker`, `actual.*`, `byLayer` và bốn nhãn `[Màn hình]`, `[Các bước]`, `[Thực tế]`, `[Căn cứ Spec]` của `note`. Khi thiếu khóa `byLayer`, thông báo lỗi nêu rõ `<caseId>/<checkId>: missing byLayer.<LAYER>`.
8. Với lượt `run-3` hiện hành (`LIVE_RUN`/`EVIDENCE_REAUDIT`), mỗi phép kiểm `PASS`, `FAIL` hoặc `INSUFFICIENT_EVIDENCE` phải khai báo `locator` (hoặc `actual.locator`) trỏ tới đúng vị trí trong `evidence`. Với tệp `.json`, `PASS`/`FAIL` bắt buộc có `actual.outputs` có cấu trúc khớp nguyên giá trị tại `locator` (cùng các khóa `actual.inputs` nếu có); với `.md`/`.txt`, `locator` phải xuất hiện trong tệp. Lượt lịch sử từ `--test-baseline` chưa có `locator` được giữ nguyên kèm cảnh báo xác minh. Review Hub v8 hiển thị trạng thái xác minh độc lập (`Chờ xác minh độc lập` đối với kiểm UI, ảnh chụp, log văn bản hoặc kỳ vọng chưa ghim `proof.expected`; `Khớp cấu trúc · Chờ duyệt` cho kiểm API/dữ liệu thuần khớp JSON).


## Định danh và đối chiếu bằng chứng run-3

Để đối chiếu một phép kiểm, ghi đúng ID lượt LIVE và môi trường ngay khi thu thập dữ liệu. Lượt EVIDENCE_REAUDIT giữ thông tin của LIVE gốc trong bằng chứng, dùng baseRun và cùng môi trường. Nếu tách phép kiểm, chỉ dùng fromCheck theo splitFrom đã ghim. Kit vẫn hiển thị cảnh báo khi nạp lịch sử cũ thiếu locator qua baseline.

### JSON chuẩn

Ví dụ tệp cho phép kiểm X1 trong TC-001, với locator `checks.TC-001.X1`.

~~~json
{"runId":"RUN-001","environment":"qa","checks":{"TC-001":{"X1":{"missing":"Type","createPosts":0}}}}
~~~

- Khai báo locator tại phép kiểm hoặc trong actual. Hai chỗ cùng ghi phải khớp nhau. Kit tìm đúng khóa ca và phép kiểm, kể cả khi ID chứa dấu chấm. Hai phép kiểm cùng giá trị vẫn cần hai vị trí riêng.
- Với JSON có cấu trúc khác, giữ runId và environment ở gốc và ghim đường dẫn riêng, ví dụ `proof.locator` là `records.0` trong thiết kế và danh mục execution trước khi chạy. Không dùng đường dẫn tùy chỉnh để thay thế nhánh checks chuẩn. Với dữ liệu API thô, lưu bản gốc riêng và đưa quan sát cần so sánh vào tệp có định danh.
- Dùng `actual.inputs` cho điều kiện như `missing` và `actual.outputs` cho kết quả như `createPosts`. So riêng từng giá trị theo đúng kiểu. Đặt tên khác nhau cho dữ liệu trước và sau. Khóa trùng trong JSON hoặc giữa hai nhóm bị từ chối. Quy tắc này cũng áp dụng cho proof.inputs và proof.expected.

### Nhật ký văn bản

Cho phép kiểm mới dùng Markdown hoặc TXT, bắt đầu mỗi phần bằng một dòng đánh dấu như dưới đây. Đặt nội dung locator trong thân phần tương ứng. Mỗi phép kiểm có đúng một phần trong cùng tệp và cùng lượt. Reviewer vẫn cần xác nhận nội dung gốc.

~~~text
@evidence {"runId":"RUN-001","environment":"qa","caseId":"TC-001","checkId":"X1"}
Không có lệnh tạo trong cửa sổ quan sát.
~~~

## Chuẩn viết rõ nghĩa Test Model, Test Case và luật kiểm cấp phép kiểm

### 1. Chuẩn phân loại và diễn đạt Test Model

- **Nhãn kỹ thuật dùng tiếng Anh chuẩn ISTQB:**
  - `category` chọn trong tập nhóm chuẩn tiếng Anh: `Business Rules`, `Access Control`, `State Transition`, `Data & Calculation`, `Concurrency & Timing`, `Data Relationship`, `User Scenario`, `Performance`, `Review Checklist` (không tạo nhóm trùng kiểu vừa `Quy tắc` vừa `Quy tắc nghiệp vụ`).
  - `kind` nêu cấu trúc mô hình bằng tiếng Anh chuẩn (`Decision Table`, `Permission Matrix`, `Data Scope Matrix`, `State Machine`, `Boundary Analysis`, `Set Reconciliation`, `Calculation Oracle`, `Event Timeline`, `Entity Graph`, `Data Mapping`, `Use Case Scenario`, `Workload Matrix`, `Checklist`). Dùng `Checklist` để Review Hub tự tách bộ đếm `N mô hình + 1 checklist`.
  - `technique` nêu tên kỹ thuật kiểm thử chuẩn tiếng Anh kèm trục kiểm chính (ví dụ `Equivalence Partitioning · Single & Multi-Code Matching`, `Decision Table · Role × Stage × Action`, `Independent Oracle + Metamorphic Testing`).
- **Nội dung nghiệp vụ viết tiếng Việt trọn câu, tự giải thích:**
  - `why` phải trả lời rõ hai ý bằng câu hoàn chỉnh: *(1) quy tắc/tình huống nghiệp vụ nào dễ sai* và *(2) phép kiểm sơ sài nào sẽ bỏ lọt lỗi*. Cấm viết cụm từ cụt hoặc ký hiệu mồ côi chưa định nghĩa (như `"Chỉ sửa B"`, `"Cho F1 về sau F2"`).
  - `variables` ghi rõ dạng `[Các yếu tố đầu vào thay đổi (và yếu tố giữ cố định)] → [Hành vi / dữ liệu đầu ra phải kiểm chứng]`.
  - `assumptions` ghi rõ đường dẫn màn hình/API thật và hành vi hiện tại trên môi trường thử, tách khỏi quy định của Spec.

### 2. Chuẩn viết Test Case tự chứa và đồng nhất tên biến

- **Đồng nhất 100% tên biến mẫu:** Mọi biến dữ liệu (`<User_Marketing>`, `<P_MatchAll>`, `<P_Shared>`, `<Filter_1>`, `<Code_NoMatch>`...) dùng trong `action`, `expected` và `checks[].target` phải trùng đúng tên đã khai báo trong `setup`. Cấm để sót ký hiệu cũ không tồn tại trong `setup` (như `A`, `B`, `ACD`, `PL-999`, `D,E`).
- **Nhất quán hồ sơ thực thi (`execProfile`):** Nếu `setup` chỉ định một vai trò cụ thể (như `Marketing`, `FC`, `AMS`, `BOD`), `execProfile.account` phải là `specific_role` (không để `any_reader`).
- **Đánh số bước và tách tiêu chí rõ ràng:** `action` ghi từng bước đánh số `1.`, `2.`, `3.` mỗi bước trên một dòng riêng. Trên ca `live_query` không ghi số tổng cứng vô căn cứ (trừ trường hợp tập rỗng xác nhận `0` có `set_relation: confirmed_empty`).

### 3. Luật kiểm tùy chọn ở cấp phép kiểm (`proof.rule`)

Để chặn `PASS` khi thiếu tham số bắt buộc, thiếu tập mã hoặc lệch công thức nhưng vẫn cho phép lưu nháp và ghi nhận các trạng thái khác `PASS` (`PENDING`, `BLOCKED`, `INSUFFICIENT_EVIDENCE`, `FAIL`, `NOT_RUN`), mỗi `checks[].proof` có thể khai báo thêm trường tùy chọn `rule`:

- `required_matrix`: khai báo `dimensions` (và `exclude`, `groupBasis` tùy chọn). Khi chấm `PASS`, `actual.matrix` phải phủ đủ mọi tổ hợp tham số bắt buộc dù gộp dưới cùng một `check.id`.
- `combinatorial`: tách riêng `recordPairs` (cặp thuộc tính bản ghi) và `activeFilterSets` (tập bộ lọc đang bật). Khi `domainStatus` là `open` hoặc `unknown`, không tính tỷ lệ `%` phủ giả và chặn `PASS` cho tới khi chốt quy tắc.
- `formula_oracle`: chế độ `absolute` tự tính độc lập `openAmount` và `openEV` từ `actual.records` (khử trùng đa team theo mã bản ghi, loại `Cancel`/`Completed` hoặc `closedStates`); chế độ `delta_plus_absolute` đối chiếu cả mức chênh lệch biến đổi lẫn tổng tuyệt đối trước và sau để bắt sai lệch cộng hằng. Có thể khai báo thêm `openStates` và `closedStates` (hai danh sách khác rỗng, rời nhau) để dùng cho các Capability ngoài Pipeline (ví dụ `Project Code`, `Work Order`, `Customer`).
- `set_relation`: chế độ `stale_response_guard` bắt buộc khai báo đủ tập mã và số lượng phân biệt của `f1Ids`/`f2Ids`, `renderedIds`, `summaryCount`; chế độ `confirmed_empty` xác nhận tập rỗng (`summaryCount == 0` là hợp lệ).

### 4. Kỷ luật tầng bằng chứng, metadata câu hỏi và kiểm tra sớm (4.8.2)

- **Trung thực tầng bằng chứng (`layers`):** thao tác đọc lại qua REST API là tầng `API`, không gắn `DB`. Chỉ gắn `DB` khi thực sự kiểm chứng truy vấn hoặc đối soát dữ liệu lưu độc lập (SQL/bảng/batch/transaction); chỉ gắn `INTEGRATION` tại ranh giới hệ thống ngoài, không dùng cho validation nội bộ CRM. Trong `run-3`, nếu phép kiểm tầng `DB` (`PASS`/`FAIL`) chỉ dẫn chứng `GET`/`POST`/`PUT`/`PATCH`/`DELETE /api/` hoặc `HTTP 2xx/4xx/5xx` mà thiếu đối soát dữ liệu lưu, hệ thống sẽ phát cảnh báo xác minh.
- **Metadata câu hỏi `E16/C08`:** các dòng như `- **Người chốt:**`, `- **Phạm vi bị chặn:**`, `- **Mức ưu tiên:**`, `- **Trạng thái chốt:**`, `- **Hạn chốt:**` thuộc `questions[].sources` hoặc `lineReview` (`state: "decision"`), **không** gắn vào `obligations[].sources` (`QUESTION_META_IN_OBLIGATION`).
- **Tách thuần mô hình `Checklist` và kiểm sớm `presentation`:** giữ các ca `PERFORMANCE` (`Workload Matrix`) và bảng quyết định `Migration` ở mô hình riêng thay vì gộp vào `Checklist` (`MIXED_CHECKLIST_MODEL`). Lỗi cấu trúc bảng `presentation` (lệch số ô so với `columns`, thiếu ca, sai `tones`) được kiểm ngay ở `prepare()` / `--format json` kèm số dòng cụ thể.
- **Tự động rà biến `<Var_Name>` và vai trò:** `audit_design_checks` kiểm đồng nhất mọi biến `<Var_Name>` giữa `setup` và `action`/`mustNot`/`expected`/`checks[].target` (`UNDECLARED_CASE_VARIABLE`), bắt đủ vai trò CRM cụ thể dạng gạch dưới lẫn dấu cách trên `any_reader` (`ACCOUNT_PROFILE_MISMATCH`), và cảnh báo nhãn ngoài tập ISTQB chuẩn (`NON_STANDARD_MODEL_TAXONOMY`).

### 5. Thu bằng chứng từ Runner (4.8.3)

Khai báo `capturePolicy` ở gốc review-contract-1. Mỗi lượt mới dùng `run-3` và một tệp `<runId>.capture.json` riêng. Lượt lịch sử được xác minh bằng đúng ID và digest chuẩn của JSON. Chỉ ghi vào `legacy` những lượt đã đối soát trước khi bật quy tắc. Nếu digest thay đổi, dừng kiểm tra.

```json
{"capturePolicy":{"schema":"capture-1","directory":"spec/05-review/evidence","legacy":{}}}
```

- Dùng [module thu bằng chứng](scripts/kit_capture.py) từ bản cài. Lấy view JSON hiện hành. Gọi `new_capture`, `record` cho từng phép kiểm, `save_capture` để ghi một lần và `assemble` trên file đã chốt hash. Không nhận verdict hoặc expected từ Runner.
- Chuẩn bị setup độc lập trước khi chạy. Thu role, phạm vi, ID fixture, trạng thái trước thao tác và điều kiện cần từ nguồn thực tế. `setup.required` và `setup.observed` phải khớp cả kiểu và giá trị. Mỗi quan sát cần `source`, `steps`, `observed`, `layers`, `inputs`, `outputs`. Tách từng tầng khi hai tầng có thể cho kết luận khác nhau.
- Không đủ căn cứ thì ghi INSUFFICIENT_EVIDENCE. Chỉ chấm PASS hoặc FAIL khi có `proof.expected` độc lập và đúng đầu vào. Sai giá trị cần mã lỗi. UI sai cần ảnh chú thích đúng màn hình. DB phải có `db.method` bằng SQL hoặc STORAGE_RECONCILIATION, `queryId`, `recordKey` và `rowCount`. Không đưa mật khẩu, token hay DSN vào bằng chứng.
- Kit kiểm tra cả JSON và HTML, kể cả lượt cũ hơn trong lịch sử. Khi đánh giá lại, dùng capture của baseRun và caseHash của lần đo. Không chép lại capture từ bảng kết quả. Hash giúp phát hiện dữ liệu bị đổi sau khi lưu. QC vẫn phải xác nhận tài khoản và nguồn đo độc lập.
- Với hồ sơ cũ dùng `proof.rawScope`, Kit tiếp tục kiểm tra theo từng phép kiểm khi chưa bật capturePolicy. Khi bật capturePolicy, dùng chung định dạng capture-1 cho cả dự án.
