# Design Test Case · crm-design-test-case

Thiết kế ca từ nhánh và liên kết kỳ vọng với nguồn. Dùng [hướng dẫn 4.7](../UPGRADE-4.7.md) và context với mục đích `test`, đúng target và workstream. Kiểm tra revision trước khi thiết kế.

Với từng nhánh, ghi dữ liệu đối chứng, quyền, tiền điều kiện, thao tác, phục hồi và kết quả quan sát được. Theo [chuẩn rõ ràng cho từng Test Case](../UPGRADE-4.7.md#chuẩn-rõ-ràng-cho-từng-test-case), `setup` phải nêu rõ màn hình/URL/khối nghiệp vụ và điều kiện tài khoản/dữ liệu, còn `action` phải ghi từng bước đánh số theo thứ tự (mỗi bước trên một dòng riêng). Mỗi phép kiểm có ID riêng và một nghĩa vụ. Thử bỏ một phép kiểm rồi chỉ ra lỗi nào sẽ lọt. Tách câu hỏi chờ chốt. Không tự suy hành vi từ giao diện hiện tại.

Trả kết quả review bằng tiếng Việt, ghi nguồn, phần chưa kiểm và bước tiếp theo. Khi được yêu cầu, cung cấp dữ liệu review JSON theo hợp đồng review-2 trong phạm vi được giao. Chạy `kit.py view --view test` để kiểm và trình bày. Tách ý kiến con người và kết quả chạy. Không sửa nguồn, metadata, quyết định hoặc trạng thái phê duyệt trong luồng này.

Khi xuất HTML, dùng duy nhất `kit.py view --view test --format html` trong kit đang cài. Dùng JSON review-2 với category, kind, technique và presentation theo [hợp đồng hiển thị](../UPGRADE-4.7.md). Không tạo mẫu HTML khác hoặc sửa giao diện sau xuất. Nếu trình bày lại snapshot đã đăng ký, thêm `--test-restyle` vào lệnh dùng `--test-hub`.

Đọc [kiểm chứng liên nguồn](../UPGRADE-4.8.md). Trước khi dựng ca, lập danh mục độc lập từ requirement, tách bất biến, ghi quyết định chung và thay đổi khi chọn từng phương án. Kiểm tra cả kênh không áp dụng và ca dự phòng. Đối chiếu thay đổi với danh mục đã lưu. Không tự làm mới danh mục để vượt lỗi kiểm tra.

Với hồ sơ mới dùng [phạm vi bằng chứng từng phép kiểm](../UPGRADE-4.8.md#phạm-vi-bằng-chứng-từng-phép-kiểm) và run-3. Tách riêng UI, API, dữ liệu lưu và tích hợp khi chúng có thể cho kết luận khác nhau. Giữ lại baseline và các lượt chạy khi dựng lại báo cáo.

Áp dụng [định danh và đối chiếu bằng chứng run-3](../UPGRADE-4.8.md#định-danh-và-đối-chiếu-bằng-chứng-run-3) và [chuẩn viết rõ nghĩa Test Model, Test Case và luật kiểm cấp phép kiểm](../UPGRADE-4.8.md#chuẩn-viết-rõ-nghĩa-test-model-test-case-và-luật-kiểm-cấp-phép-kiểm). Xác minh riêng runId, environment, ca và phép kiểm. Đồng nhất 100% tên biến giữa `setup`, `action`, `checks[].target` và `expected`; khai báo `proof.rule` khi cần ràng buộc tham số, công thức (kèm `openStates`/`closedStates` ngoài Pipeline) hoặc tập mã. Không dùng chung khóa cho đầu vào và đầu ra. Tuân thủ [kỷ luật tầng bằng chứng, metadata câu hỏi và kiểm tra sớm](../UPGRADE-4.8.md#4-kỷ-luật-tầng-bằng-chứng-metadata-câu-hỏi-và-kiểm-tra-sớm-482): read-back REST thuộc `API` (không gắn `DB`), validation nội bộ không gắn `INTEGRATION`, không đưa dòng metadata câu hỏi vào `obligations[].sources`.

Với dự án có `capturePolicy`, áp dụng [thu bằng chứng từ Runner](../UPGRADE-4.8.md#5-thu-bằng-chứng-từ-runner-483). Tách điều kiện chuẩn bị, quan sát gốc và kết quả đối chiếu. Chỉ chấm tự động khi đủ căn cứ. Giữ nguyên mọi lượt lịch sử đã ghim.

Với ca mới, áp dụng [thiết kế theo mục tiêu](../UPGRADE-4.9.md). Kiểm tra mục tiêu, rủi ro, phạm vi, bằng chứng tối thiểu và nghĩa vụ chưa gán trước khi kết luận.

Thử một cách xử lý sai cụ thể với dữ liệu đã chọn. Ghi lỗi vào riskDetected và dấu hiệu phân biệt vào minEvidence. Xem [độ phủ và đối chứng](../UPGRADE-4.9.md#coverage).

Với tìm kiếm, lọc, tổng qua trang hoặc thứ tự làm tròn, khai báo mẫu có kiểu theo [dữ liệu đối chứng 4.9.4](../UPGRADE-4.9.md). Dùng dữ liệu nhất quán với setup. Xác định kết quả chuẩn độc lập. Nếu lỗi giả định còn lọt, bổ sung mẫu có căn cứ hoặc giải thích vì sao lỗi đó không áp dụng.

Với thiết kế mới, chọn một lỗi triển khai cho từng nhánh. Áp dụng [phản ví dụ 4.9.5](../UPGRADE-4.9.md#phản-ví-dụ-495) cho mỗi kết luận đã chốt. Ghi rõ phần chưa thể đo. Kiểm riêng dữ liệu đọc lại, tác động phụ và quyền theo từng kênh.
