# Từ yêu cầu đến kết quả đã kiểm chứng

Đọc cùng [quyền ghi và gate](workflow-execution-protocol.md). Năm vai trò là trách nhiệm trong cùng nhiệm vụ. Guide chọn đường đi, Analyst tìm căn cứ, Advisor giải thích lựa chọn, Executor áp dụng trong phạm vi được giao, Reviewer tìm phản ví dụ. Giữ ngữ cảnh khi chuyển vai. Người dùng không cần gọi từng function.

## Bắt đầu từ điều Engineer có

Bắt đầu từ [nhu cầu và cách phân tầng](capability-and-epic-writing-guide.md). Thử [bài thực hành](../assets/examples/capability-to-epic/01-business-input.md) nếu chưa có CAP. Khi đã có Epic, dùng mục tiêu CAP để kiểm phạm vi trước khi đi vào logic.

- Ý tưởng sơ khai → diễn đạt mục tiêu, ai hưởng lợi, kết quả quan sát được và giới hạn. Tìm chức năng gần nhất. Đưa một flow ngắn và ví dụ để phản hồi ngay.
- Mockup → đi từ thao tác tới điều kiện, quyền, dữ liệu, lỗi, thay đổi trạng thái và tác động ngoài màn hình. Gắn nhãn proposal nếu mới quan sát UI.
- Sản phẩm cũ → đối chiếu code, schema, test và nguồn nghiệp vụ theo revision. Chỉ ra khác biệt giữa hiện trạng và ý định.
- Đổi rule → dùng purpose impact, xác định nơi sở hữu, đối tượng dùng và hệ quả. Khi được giao sửa, hoàn thành vòng thực thi bên dưới.
- Muốn code/test → dùng cùng target, scope và revision, purpose implement/test. Chỉ ra phần có thể làm tiếp, blocker cụ thể và căn cứ nghiệm thu. Handoff cho tác nhân code có quyền.

Chọn bước giảm rủi ro lớn nhất. Giải thích bằng ví dụ nếu Engineer chưa quen. Một yêu cầu nhỏ có thể hoàn tất trong một lượt. Không yêu cầu người dùng điền catalog.

## Chọn chiều phân tích

| Dấu hiệu | Tự tìm và thử phản ví dụ |
|---|---|
| Search, list, export | Quyền theo dòng/cột, matching, sort ổn định, phân trang, giới hạn |
| Create, import | Default, ownership, field nguồn, duplicate, gửi lại, xử lý lỗi từng dòng hay cả file |
| Update, cancel, delete | Field bất biến, hai người sửa, dữ liệu phụ thuộc, mất dữ liệu, phục hồi |
| Chuyển trạng thái, phê duyệt | Ai kích hoạt, điều kiện tại lúc ghi, chuyển bị cấm, thu hồi quyền |
| Tài chính, dashboard | Đơn vị, công thức, phần dư, hiệu lực tỷ giá, nguồn chuẩn và thời điểm đối soát |
| Tích hợp | Dữ liệu còn lại khi lỗi, timeout sau ghi, retry khác tạo mới, recovery |

Chọn nhiều hàng nếu cần. Dùng [mapping model](catalog-check-model-mapping.md) để đọc sâu đúng điểm. Đừng biến bảng này thành danh sách câu hỏi.

## Phân tích trước khi hỏi

Áp dụng bốn mức tự chủ và bảy câu hỏi tự sàng lọc tại [chuẩn tự chủ và Decision Review](decision-driven-review.md). Khi lựa chọn kỹ thuật có thể đảo ngược và thử nghiệm cô lập mà không đổi nghĩa nghiệp vụ, chủ động kiểm chứng rồi trình kết quả thay vì hỏi trước.

1. Đọc nguồn sở hữu và ngoại lệ đúng scope, hiệu lực, authority. Duyệt trace và tìm thêm theo thuật ngữ, link ngược, source, code, test, prototype khi được phép. Candidate, ASM, mockup và code hiện tại chưa chứng minh policy. Báo rõ nguồn không truy cập được.
2. Áp dụng quy định trực tiếp, kế thừa đúng phạm vi và hệ quả duy nhất có thể giải thích từ căn cứ. Tự chọn kỹ thuật khi tương đương về hành vi, đáp ứng contract, kiến trúc, an toàn và trong quyền. Khi thiếu căn cứ hoặc mâu thuẫn, giữ proposal tách biệt. Không chọn theo độ mới hay cấp tài liệu đơn thuần.
3. Thử hai cách làm đều phù hợp câu chữ. So kết quả, quyền, tiền, trạng thái, dữ liệu còn lại, UI và side effect. Nếu khác, tìm chuẩn phân xử hoặc biên độ được phép. Nếu chỉ chấp nhận một kết quả mà chưa biết kết quả nào, chặn đúng nhánh đó.
4. Chỉ hỏi quyết định còn thiếu. Nêu tình huống, căn cứ đã kiểm, lựa chọn, hậu quả, khuyến nghị kèm lý do, ai chốt, phần bị chặn. Ví dụ mất phản hồi sau Save khác với tạo hai cơ hội. Hỏi người dùng cần thấy gì khi gửi lại, để Dev chọn cơ chế. Giữ câu hỏi cục bộ tại E16, dùng mã tham chiếu cạnh nhánh. Câu hỏi chung tại C08 hoặc nơi sở hữu. Tiếp tục việc độc lập.

## Thực thi thay đổi đã giao

- Chụp trong context danh sách ID, rule, ngoại lệ, AC, locator, revision, nguồn, consumer và evidence trước sửa. So cả liên kết khai báo lẫn Markdown, tên cũ và mã được nhắc. Không tạo báo cáo trung gian.
- So nghĩa, đơn vị, thời điểm, thẩm quyền và lý do thay đổi. Cùng tên chưa đủ để hợp nhất. Rule riêng ở Epic, invariant cùng miền ở C05, chuẩn xuyên miền ở Project hoặc contract có owner. Ưu tiên section đã có. Chỉ tách file khi cần quản lý độc lập. Giữ quyết định, giả thiết, ràng buộc theo [quy tắc tri thức](knowledge-records-and-evidence.md).
- **Đối soát Code vs Spec và nguyên tắc không bịa nội dung (`Zero Fabrication`):** Khi rà soát tài liệu với codebase và nguồn nghiệp vụ, tách bạch phần đã khớp xác thực (cập nhật trực tiếp vào mô hình/quy tắc) với phần xung đột giữa Code, Mockup và biên bản (ghi tường minh thành điểm mở tại `01-domain`, `C08` hoặc `E16` kèm đủ các nguồn đối chứng để review với PO/BA). Tuyệt đối không tự chọn một nhánh thay người có thẩm quyền và không bịa thêm KPI, rule, actor hay chi tiết form/API cho các hồ sơ khung ranh giới chưa mở authoring.
- Khi được giao chuẩn hóa, sửa nơi sở hữu trước. Chuyển từng consumer được phép sang ref, giữ delta và ngoại lệ. Giữ ID ổn định, cập nhật binding và locator khi di chuyển. Chỉ bỏ bản trùng sau khi truy được nghĩa tương đương. Nếu thiếu quyền sửa consumer, duy trì liên kết tương thích hoặc hoãn phần gây đứt gãy và báo rõ.
- **Sửa lan theo tầng (`01-domain` → `01-capabilities` → `02-epics`):** Hoàn tất và kiểm định tầng nguồn trước khi sửa lan sang tầng tiêu thụ. Trước khi đổi chữ bất kỳ dòng tiêu đề hoặc xóa mục nào ở tầng trên, quét toàn bộ liên kết `#anchor` đi vào từ tầng dưới để bảo toàn nguyên văn các tiêu đề đang được tham chiếu (hoặc cập nhật đồng bộ cả hai đầu trong cùng phạm vi được giao). Kết thúc mỗi tầng bằng quét kiểm tra từ vựng theo [chuẩn ngôn ngữ](artifact-writing-standard.md#1-ngôn-ngữ-và-thuật-ngữ), chạy `lint` và `overlap`.
- Khi nhận câu trả lời, xác minh phạm vi và thẩm quyền. Áp dụng một lần tại owner, rà flow, state, BR, field, quyền, UI, sequence, AC, scenario, prototype và consumer. Chỉ sửa phần bị ảnh hưởng. Đóng đúng phần câu hỏi đã giải quyết, giữ phần mở và căn cứ. Stage khi tạo thủ công chưa quyết định stage khi import.
- So trước/sau từng rule và nhánh. Kiểm tra ID, link, revision, index, metadata, render sơ đồ thay đổi khi có công cụ, chạy lint cho từng target và kiểm tra liên quan. Đánh giá lại evidence bị ảnh hưởng, không tự làm mới pin. Sửa lỗi thực thi và kiểm lại đến khi đạt hoặc gặp blocker cụ thể. Báo kết quả thực tế, phần chưa kiểm và quyết định còn cần.

## Cùng căn cứ cho Dev và QA

Tổng hợp theo yêu cầu từ nguồn hiện hành. Với mỗi hành vi quan trọng, chỉ ra actor, điều kiện, thao tác, kết quả được phép, dữ liệu thay đổi hoặc phải giữ, lỗi và side effect cùng ID/locator. Dùng cùng revision cho Dev và QA. Lưu kết luận nghiệp vụ mới đã chốt tại owner, không nhân bản thành spec thứ hai.

Test oracle là căn cứ phân xử đúng sai độc lập với implementation. Giữ ví dụ được xác nhận có thể phân biệt sai khác. AI mở rộng thành ca biên, ca từ chối, tổ hợp, race và regression. Đối chiếu nhánh → rule → AC → test → kết quả chạy, chỉ ra thiếu và bao phủ một phần. ID cùng dòng chỉ giúp tìm chỗ đọc. Thiếu oracle thì chưa thể kết luận pass/fail nghiệp vụ. Tách planned coverage, kết quả đã chạy và rủi ro còn lại.

## Kiểm tra nơi định nghĩa

Áp dụng [ma trận phân cấp và bảo toàn](content-ownership.md). Xem [ví dụ Pipeline](../assets/examples/capability-to-epic/08-overlap.md).

## Domain Knowledge

Tra [quy ước Domain](domain-knowledge.md) trước khi định nghĩa hoặc dùng lại thuật ngữ. Mỗi concept có một nơi định nghĩa trong ngữ cảnh. Chỉ bên sử dụng dẫn đến concept.
