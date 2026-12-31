# Assess Test Results · crm-assess-test-results

Đối chiếu bằng chứng, lịch sử và tác động khi thay đổi. Dùng [hướng dẫn 4.7](../UPGRADE-4.7.md) và context với mục đích `test`, đúng target và workstream. Kiểm tra revision trước khi thiết kế.

Dùng từng báo cáo chạy riêng, xác minh phiên bản và bằng chứng từng phép kiểm. Theo [chuẩn ghi nhận bằng chứng và ảnh chụp lỗi](../UPGRADE-4.7.md#chuẩn-ghi-nhận-bằng-chứng-và-ảnh-chụp-lỗi), mỗi `subChecks[].note` đã thực thi (`PASS`/`FAIL`/`INSUFFICIENT_EVIDENCE`) phải dùng cấu trúc `[Màn hình]`, `[Các bước]`, `[Thực tế]`, `[Căn cứ Spec]`; mọi lỗi UI (`FAIL`/`DRIFT`) bắt buộc đính kèm ảnh chụp trực tiếp màn hình xảy ra lỗi có khoanh đỏ và nhãn chú thích vị trí sai lệch. Tách chạy sản phẩm, mô phỏng và đánh giá lại bằng chứng. Đối chiếu với phiên bản trước bằng view change. Liệt kê ca cần chạy lại, lỗi, dữ liệu thiếu và quyết định cần người có thẩm quyền. Không tự chạy CRM.

Trả kết quả review bằng tiếng Việt, ghi nguồn, phần chưa kiểm và bước tiếp theo. Khi được yêu cầu, cung cấp dữ liệu review JSON theo hợp đồng review-2 trong phạm vi được giao. Chạy `kit.py view --view test` để kiểm và trình bày. Tách ý kiến con người và kết quả chạy. Không sửa nguồn, metadata, quyết định hoặc trạng thái phê duyệt trong luồng này.

Khi xuất HTML, dùng duy nhất `kit.py view --view test --format html` trong kit đang cài. Dùng JSON review-2 với category, kind, technique và presentation theo [hợp đồng hiển thị](../UPGRADE-4.7.md). Không tạo mẫu HTML khác hoặc sửa giao diện sau xuất. Nếu trình bày lại snapshot đã đăng ký, thêm `--test-restyle` vào lệnh dùng `--test-hub`.

Đọc [kiểm chứng liên nguồn](../UPGRADE-4.8.md). Trước khi dựng ca, lập danh mục độc lập từ requirement, tách bất biến, ghi quyết định chung và thay đổi khi chọn từng phương án. Kiểm tra cả kênh không áp dụng và ca dự phòng. Đối chiếu thay đổi với danh mục đã lưu. Không tự làm mới danh mục để vượt lỗi kiểm tra.

Với hồ sơ mới dùng [phạm vi bằng chứng từng phép kiểm](../UPGRADE-4.8.md#phạm-vi-bằng-chứng-từng-phép-kiểm) và run-3. Tách riêng UI, API, dữ liệu lưu và tích hợp khi chúng có thể cho kết luận khác nhau. Giữ lại baseline và các lượt chạy khi dựng lại báo cáo.

Áp dụng [định danh và đối chiếu bằng chứng run-3](../UPGRADE-4.8.md#định-danh-và-đối-chiếu-bằng-chứng-run-3). Xác minh riêng runId, environment, ca và phép kiểm. Không dùng chung khóa cho đầu vào và đầu ra.

Với dự án có `capturePolicy`, áp dụng [thu bằng chứng từ Runner](../UPGRADE-4.8.md#5-thu-bằng-chứng-từ-runner-483). Tách điều kiện chuẩn bị, quan sát gốc và kết quả đối chiếu. Chỉ chấm tự động khi đủ căn cứ. Giữ nguyên mọi lượt lịch sử đã ghim.

Với ca mới, áp dụng [thiết kế theo mục tiêu](../UPGRADE-4.9.md). Kiểm tra mục tiêu, rủi ro, phạm vi, bằng chứng tối thiểu và nghĩa vụ chưa gán trước khi kết luận.
