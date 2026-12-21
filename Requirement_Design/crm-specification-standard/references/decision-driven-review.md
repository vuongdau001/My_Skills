# Tự chủ Mức 1–4, Thin Epic và Góc nhìn Duyệt Quyết định

ID: **CRM-DECISION-REVIEW**

> **Nguyên tắc nền tảng:** Kit sở hữu phương pháp làm việc và cơ chế kiểm chứng. Dự án sở hữu tri thức nghiệp vụ. AI chịu trách nhiệm khai thác và suy luận trên tri thức đó. Con người giữ quyền quyết định.
>
> **Nguyên tắc trung thực của mọi sản phẩm phái sinh (`Zero Fabrication`):** Mọi góc nhìn đọc và review (`HTML Review`, `Decision View`, `Change View`, `Compiled View`, `Specification View`) phải phản ánh trung thực mức độ hoàn thiện thực tế của Spec. Spec thiếu, đứt đoạn, chưa xác minh hoặc mâu thuẫn ở đâu, người review phải nhìn thấy đúng sự thiếu hụt ở đó; tuyệt đối không tự điền bước, `Trigger`, cạnh chuyển tiếp, nhánh, kết quả, `Actor`, quyền hay chính sách để làm sơ đồ trông hoàn chỉnh.

Tài liệu này quy định ranh giới tự chủ của AI, kiến trúc chống hardcode nghiệp vụ, nguyên tắc bảo toàn ngữ nghĩa khi viết Thin Epic và cơ chế sinh các góc nhìn đọc/review từ một nguồn đặc tả duy nhất.

## 1. Bốn mức tự chủ và bảy câu hỏi tự sàng lọc

| Mức | Loại thông tin | Trách nhiệm của AI |
|---|---|---|
| **Mức 1** | Đã có quy định rõ tại Domain, Capability, Policy hoặc Decision | Tự tra cứu, dẫn chiếu và áp dụng trực tiếp; không hỏi lại |
| **Mức 2** | Hệ quả duy nhất suy ra được từ các quy định hiện hành | Tự suy luận, ghi rõ căn cứ dẫn xuất và kiểm chứng chéo |
| **Mức 3** | Nhiều cách thực thi kỹ thuật tương đương về hành vi nghiệp vụ | Tự chọn theo kiến trúc, quy ước dự án và codebase; ghi nhận khi cần |
| **Mức 4** | Nhiều kết quả nghiệp vụ hợp lý khác nhau về quyền, tiền, trạng thái, dữ liệu hoặc trách nhiệm | Trình bày phương án, hậu quả, khuyến nghị, người có thẩm quyền chốt và phạm vi bị chặn |

Trước khi đưa bất kỳ câu hỏi nào lên `E16` / `C08`, AI bắt buộc tự kiểm tra bảy câu hỏi sàng lọc:

1. Domain Knowledge đã định nghĩa khái niệm, bất biến hoặc vòng đời này chưa?
2. Capability cha (`C04`, `C05`, `C08`) đã quy định hoặc đang theo dõi điểm mở này chưa?
3. Project Standards hoặc `DEC` / `CST` hiện hành đã có quy ước xử lý mặc định chưa?
4. Có thể suy ra duy nhất một kết quả hợp lệ từ các quy định trên không?
5. Đây là quyết định kết quả nghiệp vụ hay chỉ là lựa chọn kỹ thuật tương đương ở Mức 3?
6. Câu hỏi đã tách đúng một quyết định độc lập và chỉ rõ người chốt chưa (nếu chưa rõ phải ghi `Chưa xác định người chốt`)?
7. Nếu chưa chốt ngay, những nhánh và tiêu chí nghiệm thu độc lập nào vẫn triển khai hoặc kiểm chứng bình thường?

## 2. Nguyên tắc Thin Epic và bảy thuộc tính bảo toàn ngữ nghĩa

Epic chỉ ghi nhận hành vi đặc thù của mục tiêu sử dụng hiện tại; không chép lại toàn văn danh sách trường dùng chung, bất biến Domain hoặc kiểm soát `CTL` của Capability cha.

- **Dễ đọc quan trọng hơn số dòng:** Không dùng số dòng làm chỉ tiêu đánh giá. Không dồn nhiều trạng thái giao diện hoặc nhánh lỗi vào một đoạn văn quá 300–500 ký tự; ưu tiên bảng ngắn và danh sách có cấu trúc.
- **Tương thích cấu trúc và chú thích định vị:** Giữ tương thích với tiêu đề `E01–E16`. Khi gộp tiêu đề tự nhiên, đặt `<!-- crm:covers E05,E07 -->` ngay dưới dòng tiêu đề cấp hai để định vị nội dung (không thay thế kiểm chứng đủ căn cứ).
- **Bảy thuộc tính bắt buộc bảo toàn:** Phạm vi (`Scope`), Điều kiện (`Condition`), Hành vi (`Behavior`), Ngoại lệ (`Exception`), Nguồn thẩm quyền (`Authority`), Trạng thái quyết định (`Decision status` — tuyệt đối không làm rơi nhãn `[Đề xuất]` / `ASM` khi chưa có `DEC` hoặc nguồn đóng hợp lệ cùng chủ đề) và Căn cứ kiểm chứng (`Verification`).

## 3. Bốn góc nhìn đọc và review sinh từ một nguồn duy nhất

Mỗi Epic vẫn là một tệp Markdown chuẩn duy nhất kèm khối `Metadata` ở cuối tệp. Công cụ `kit.py view` sinh bốn góc nhìn phục vụ từng nhu cầu từ mô hình `Review Model` trung gian mà không tạo bản sao cần bảo trì tay:

- **`decision` (`Flow Decision View` — Markdown, Interactive HTML `--format html` & JSON):** Vận hành qua pipeline bốn chặng độc lập `Extract Flow Evidence → Build Evidence Graph → Flow Integrity Validator → Review Model → Pure Renderer`:
  - **Không đồng nhất sự xuất hiện của mã với quan hệ chuyển bước & bất biến theo bề mặt Markdown:** Bộ trích xuất chuẩn hóa các biến thể trình bày Markdown (chữ thường, `` `code` ``, `**đậm**`, liên kết, danh sách, tiêu đề con và bảng) về cùng biểu diễn mệnh đề; ghi nhận tường minh cả bằng chứng khẳng định (`POSITIVE`), bằng chứng phủ định (`negative_evidence` — `polarity: "NEGATIVE"`) và bằng chứng chưa xác định (`unresolved_evidence` — `polarity: "UNRESOLVED"`).
  - **Thứ tự ưu tiên sáu tầng trong `Evidence Graph`:** Mọi đăng ký cạnh đều đi qua cổng kiểm soát trung tâm theo thứ tự ưu tiên giảm dần: (1) Xung đột trực tiếp giữa các nguồn (`CONFLICT` -> báo lỗi đỏ) > (2) Bằng chứng phủ định tường minh (`NEGATIVE` -> chặn quy ước suy diễn và gợi ý) > (3) Trạng thái chưa xác định / chờ chốt (`UNRESOLVED` -> chặn quy ước suy diễn để giữ nguyên chỗ thiếu) > (4) Bằng chứng khẳng định tường minh (`EXPLICIT`) > (5) Quy ước dự án đã công bố (`DERIVED` qua `CONV-FLOW-SEQ-01`, `CONV-FLOW-SINGLE-OUT-02`) > (6) Đề xuất hoàn thiện của AI/Kit (`SUGGESTED` -> tách riêng tại `suggestions`, tuyệt đối không đưa vào `edges`).
  - **Hợp nhất đa bằng chứng & Pure Renderer tránh cắt khối:** Mỗi quan hệ logic `(from, to)` chỉ xuất hiện một lần kèm danh sách `evidence`. Bộ vẽ `kit_flow_html.py` chỉ chiếu đúng dữ liệu từ `Review Model` (thanh bước không tự vẽ mũi tên khi thiếu cạnh trong `edges`, giữ tooltip đầy đủ `<title>` và đi dây vuông góc qua hành lang trống để không cắt ngang các thẻ bước/nhánh ở sơ đồ nhiều hàng).
  - **Kiểm chứng bốn nhóm `Flow Integrity` (A–D) và phân tầng tự chủ Mức 1–4:** Phân biệt lỗi thiếu cấu trúc (Nhóm A: `MISSING_FLOW`, `MISSING_TRIGGER`, `MISSING_ENTRY_STEP`, `MISSING_OUTCOMES`, `MISSING_TRANSITION`, `DEAD_END_STEP`, `DANGLING_BRANCH`, `ORPHAN_OUTCOME`), lỗi đồ thị & cảnh báo kiểm tra (Nhóm B: `UNDEFINED_FLOW_NODE_REF`, `DUPLICATE_FLOW_NODE`, `UNREACHABLE_STEP`, `NO_TERMINAL_PATH`, `LOOP_WITHOUT_EXIT`, `AMBIGUOUS_TRANSITION`, cảnh báo `STEP_SEQUENCE_GAP`), xung đột đa nguồn (Nhóm C: `MERMAID_PROSE_CONFLICT`, `FLOW_RULE_CONFLICT`, `FLOW_AC_CONFLICT`, `UPSTREAM_FLOW_CONFLICT`, `TRANSITION_CONDITION_CONFLICT`) và giới hạn xác minh của công cụ (Nhóm D: `UNSUPPORTED_FLOW_SYNTAX`, `PARTIAL_FLOW_PARSE`, `UNVERIFIED_TRANSITION`, `MISSING_FLOW_EVIDENCE`, `SEMANTIC_REVIEW_REQUIRED`). Mỗi vấn đề gắn nhãn Mức 1–4 để chỉ chuyển quyết định nghiệp vụ Mức 4 cho Engineer/BA.

### Quy ước suy diễn Luồng chính (`CONV-FLOW`)

Để BA/Engineer viết Thin Epic ngắn gọn mà không phải lặp lại mũi tên thủ công khi luồng đã rõ:

- **`CRM-DECISION-REVIEW::CONV-FLOW-SEQ-01` (Thứ tự tuần tự Luồng chính):** Các bước đánh số liên tiếp trong `Luồng chính` của `E03` thực hiện theo thứ tự khai báo (`STP(k) → STP(k+1)`), trừ khi tại `STP(k)` có chỉ dẫn dừng luồng, kết thúc sớm hoặc chuyển hướng tường minh khác. Quan hệ sinh từ quy ước này mang nhãn `DERIVED` kèm `evidence: ["CRM-DECISION-REVIEW::CONV-FLOW-SEQ-01", ...]`. Khi có khoảng trống số thứ tự (ví dụ `STP02` sang `STP04` do xóa bước cũ để giữ ID ổn định), công cụ không tự nối qua khoảng trống, phát cảnh báo kiểm tra `STEP_SEQUENCE_GAP` (Mức 3) và `MISSING_TRANSITION` nếu `STP02` chưa khai báo bước đích.
- **`CRM-DECISION-REVIEW::CONV-FLOW-SINGLE-OUT-02` (Kết quả hoàn tất đơn nhất của Luồng chính):** Khi `E03` chỉ khai báo **duy nhất một** kết quả hoàn tất dương tính (`OUT01`) và bước cuối của `Luồng chính` không mang chỉ dẫn dừng lỗi/chờ chốt, bước cuối dẫn xuất duy nhất tới `OUT01` (`DERIVED` kèm `evidence: ["CRM-DECISION-REVIEW::CONV-FLOW-SINGLE-OUT-02", ...]`). Khi `E03` có từ hai `OUTxx` trở lên mà bước cuối không chỉ định rõ `OUTxx` nào, công cụ tuyệt đối không tự chọn `OUT` đầu tiên mà báo `DEAD_END_STEP` / `MISSING_TRANSITION`.
- **`spec` (`Specification View`):** Bản đọc sạch ẩn khối JSON Metadata cuối tệp cho Dev, QA và Reviewer.
- **`compiled` (`Compiled View`):** Bản tự chứa ghép Thin Epic với các lát cắt `Domain`, `CAP CTL` và `DEC`/`CST`/`ASM` kế thừa từ nguồn sở hữu.
- **`change` (`Change Review View`):** Phân loại 5 nhóm (`Changed`, `Impacted, inherited`, `Impacted, verification required`, `No direct dependency found`, `Unassessed`) kèm kiểm tra gãy pin/anchor và nguy cơ ghi đè quy tắc cục bộ.

## 4. Đồng bộ Metadata an toàn (`sync-meta`)

- Tạo mới (`--init`): khởi tạo khối Metadata chuẩn từ liên kết và định danh trong thân bài cho Epic mới chưa có Metadata.
- Kiểm tra (`--check`): báo cáo sai lệch chỉ đọc giữa thân bài và Metadata.
- Cập nhật (`--update`): bổ sung định danh và liên kết mới phát sinh mà không ghi đè `revision`, `review_verdict`, `work_status`, `prototype`, đường dẫn có `#anchor` hoặc mã băm `sha256` đã ghim.

## 5. Kiến trúc bốn lớp và ranh giới chống Hardcode nghiệp vụ

Công cụ Python của bộ kit không chứa quy tắc nghiệp vụ đặc thù của một phân hệ, ngoại lệ theo mã hồ sơ cụ thể, vai trò tổ chức mặc định hay câu chữ chính sách giả định khi thiếu nguồn:

1. **Tri thức dự án (`Project Knowledge`):** `Domain`, `Shared Data`, `Capability`, `DEC`, `CST`, `ASM` và `Epic` sở hữu toàn bộ quy tắc, ngoại lệ và thẩm quyền. Không tạo tệp YAML/JSON quy tắc song song bắt Engineer/BA bảo trì kép.
2. **Lõi công cụ tổng quát (`Generic Kit Core`):** Phân tích cấu trúc, định danh có phạm vi `OwnerID::LocalRuleID` (`CAP-CRM-004::CTL01`), đồ thị phụ thuộc, kiểm chứng `anchor`/`sha256`, chuẩn bị gói đối chiếu (`--emit-review-packet`) và trả về `UNVERIFIED` (`MISSING_AUTHORITY_SOURCE`) khi thiếu tệp nguồn.
3. **Phân tích ngữ nghĩa bởi AI (`AI Review`)**. Agent xuất `--emit-review-packet` mới, giữ nguyên `artifact_id`, `revision` và `packet_sha256` trong mọi kết quả `--ai-review`, kể cả khi không có phát hiện. Dùng cùng bản `--before` ở cả hai lệnh. Khi nội dung hoặc nguồn đã đổi, chạy lại review. CLI ghi `NOT_EXECUTED` nếu chưa chạy AI.
   - Dẫn đúng `upstream_reference_id` hoặc `upstream_path` trong packet. Dùng nguyên dòng hoặc nguyên câu cho `epic_statement` và `upstream_rule`. Với ID cụ thể, có thể bỏ `upstream_rule` để công cụ lấy nội dung gốc. `EVIDENCE_VERIFIED` xác nhận trích dẫn, `AI_ASSESSED` là nhận định của Agent. Trích dẫn sai giữ review ở `PENDING`.
   - Để bỏ một cảnh báo do heuristic, gửi `dismissals` gồm `candidate_id`, `reason` và `evidence` lấy nguyên từ `upstream_rule` của ứng viên. Kết quả JSON lưu dấu vết tại `ai_review.dismissals`. Trường cũ `dismissed_heuristic_locations` không còn hợp lệ. Khi không có phát hiện, gửi `reviewed_clean=true` và `reviewer` cùng ba trường bắt buộc.
   - Câu hỏi mở tại owner vẫn cần xử lý. Khi không có xung đột, kit nhận xác nhận đóng tại owner hoặc quyết định được dẫn chiếu đúng phạm vi, đúng thẩm quyền, ghi rõ mã câu hỏi ngay sau cụm xác nhận như `Đã chốt SET64-Q01` trong `record.statement`. Cách diễn đạt khác được giữ lại để kiểm tra thủ công.
4. **Năm trục trạng thái độc lập và Pure Renderer trong `Review Model`:** `Flow Integrity` (`VALID` / `INVALID` / `PARTIAL_OR_UNVERIFIED` / `MISSING` / `NOT_APPLICABLE`), `Coverage` (`COMPLETE` / `PARTIAL` / `UNKNOWN` — không bao giờ là `COMPLETE` khi `Flow Integrity ≠ VALID` hoặc còn giới hạn parser), `Finding` (`CONFLICT` / `STRUCTURAL_ERROR` / `OPEN_DECISION` / `NO_STRUCTURAL_FINDING_SEMANTIC_UNCHECKED` / `NO_FINDING`), `Authority` (`CONFIRMED` / `PROPOSED` / `ASSUMED` / `UNVERIFIED` / `UNKNOWN`) và `Semantic Review` (`AI_REVIEW_APPLIED` / `PENDING`). Renderer (`HTML` / `Markdown` / `JSON`) chỉ hiển thị `Review Model` đã kiểm chứng, không tự sinh dữ liệu nghiệp vụ.
