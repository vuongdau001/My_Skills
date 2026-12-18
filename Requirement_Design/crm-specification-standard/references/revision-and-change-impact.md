# Revision và tác động thay đổi

Sau đánh giá dùng purpose impact, xử lý consumer theo [quy trình áp dụng quyết định](engineer-guide.md#thực-thi-thay-đổi-đã-giao) nếu được giao. Link tìm thấy là gợi ý. Kiểm cả phần không có metadata và báo consumer ngoài quyền.

ID: CRM-REVISION-IMPACT · CRM Workflow Kit 4.5.0 · 18/12/2026

<a id="workflow-4"></a>

## Revision áp dụng

Consumer khai liên kết theo mục đích: cấu trúc, phụ thuộc nội dung hiện hành hoặc bằng chứng đánh giá. Không pin revision/hash chỉ để khai cha–con. Working tree là nội dung chưa commit; không tự gọi đó là nội dung đã merge hoặc đã được duyệt.

<a id="workflow-4-1"></a>

## Nguồn hiện hành

Requirement, solution, phân bổ đợt giao và Prototype có một bản canonical. Dùng commit reference khi cần truy xuất nội dung cũ; không tạo package snapshot song song.

<a id="workflow-4-2"></a>

## Phạm vi đã được xét

Review và approval phải chỉ đúng scope/revision. Thiếu authority hoặc evidence thì ghi Chưa kiểm. Nội dung rõ không tự chứng minh authority đã chấp thuận.

<a id="workflow-4-3"></a>

## Phụ thuộc

Shared model/policy và consumer được nối bằng typed references. Giữ ID nguồn. Một Epic không mặc định tương ứng một Bounded Context.

<a id="workflow-5"></a>

## Đầu vào thực thi

Dev và QA đọc Use Case, BR/AC/contracts, allocation, Prototype khi áp dụng và findings hiện hành. Không yêu cầu một Baseline package, receipt hoặc PM merge gate do kit tự đặt.

<a id="workflow-5-1"></a>

## Review trước nhận việc

BA/Dev/QA review phần phù hợp; Business/PM authority theo policy dự án. Agent không giả chữ ký, không gộp các authority vào lint PASS.

<a id="workflow-5-2"></a>


<a id="workflow-6"></a>

## Từ đặc tả đến thực thi

Làm rõ Capability/Epic → solution và phân bổ đợt giao → review → kiểm readiness → bàn giao triển khai. Không tự tạo ticket, merge hoặc thay status vì đã soạn xong tài liệu.

<a id="workflow-14"></a>

## Thay đổi và revalidation

crm-assess-change so delta với nội dung hiện hành, truy consumer và chỉ rõ evidence mất hiệu lực. Khi được giao author, cập nhật bản canonical rồi review lại phần ảnh hưởng. Giữ ID cùng mục tiêu, tăng revision; lịch sử và rationale qua Git. Không tự giữ old approval cho new behavior.

Các anchor workflow-* được giữ để truy nguồn bản standard gốc; policy hiện hành ở nội dung 3.0.0 này. Xem [hồ sơ hiện hành](current-state-and-history.md).

## Liên kết cấu trúc, dependency và bằng chứng

Một quan hệ cấu trúc chỉ khai một chiều tại nơi nhận: Epic ghi `parent` tới CAP. Công cụ suy chiều ngược. C06 vẫn giải thích allocation và dẫn Epic để đọc hiểu, không lưu danh sách pin con phải đồng bộ. `applies-to` cũ tiếp tục được đọc như cấu trúc phân bổ; nếu đang dùng nó để diễn đạt policy bắt buộc, chuyển thành `depends-on` tại consumer khi được giao migration. Không tự sửa hồ sơ dự án khi update kit.

`trace_links[].binding` có ba giá trị:

| Binding | Dùng cho | Dữ liệu và phép kiểm |
|---|---|---|
| `structural` | `parent`, `applies-to` | ID, path, relation. Kiểm tồn tại, ID và locator; không so revision/hash. Pin cũ vẫn đọc nhưng không buộc đồng bộ. |
| `live` | Dependency nội dung như `depends-on`, `derived-from` | ID, path/locator và relation; revision/hash tùy chọn là căn cứ đã đối chiếu. Nếu có pin và nội dung đổi, cảnh báo `dependency-review`, không tự kết luận sai nghiệp vụ hoặc bắt sửa consumer. |
| `snapshot` | `verifies`, evidence hoặc input cần đối chiếu chính xác | Revision và SHA-256 bắt buộc. Sai khác là lỗi evidence, không tự refresh để giữ verdict. |

Mặc định: `parent`/`applies-to` là structural, `verifies` và evidence là snapshot, các relation còn lại là live. Không cho evidence/verifies hạ thành live hoặc structural. Các quan hệ vẫn tham gia dependency closure theo chiều ngữ nghĩa hiện có; binding chỉ điều chỉnh cách kiểm phiên bản, không xóa nghĩa vụ authority/record/gate.

Khai dependency tại nơi sử dụng, tới phạm vi thực sự tiêu thụ bằng ID/anchor ổn định. Không khai lại chiều ngược chỉ để tra cứu. Metadata có thể bỏ pin live để tránh nhiễu; khi đó lint chỉ kiểm cấu trúc và không chứng minh dependency đã được đánh giá. Khi nguồn đổi, crm-assess-change phải so delta và tìm consumer theo graph; không dựa việc không có cảnh báo để tuyên bố không ảnh hưởng.

Cha sửa câu chữ hoặc con bổ sung chi tiết trong phạm vi không mặc định yêu cầu sửa phía kia. Đổi phạm vi/control chung phải đánh giá các consumer liên quan. Con phát hiện cần đổi outcome/ranh giới phải chuyển câu hỏi về nơi sở hữu, không tự mở rộng nghiệp vụ.

Review/test/approval giữ input phiên bản chính xác một lần trong hồ sơ đánh giá. Hash toàn file không phải semantic hash và không giúp khôi phục nội dung. Khi cần tái hiện bản đã commit, dẫn commit thật; working tree cần snapshot bất biến có thể truy xuất. Validator hiện chỉ so file trong checkout, chưa resolve lịch sử Git: evidence cũ khác checkout được báo stale, không có nghĩa lần đánh giá lịch sử chưa từng hợp lệ. Không tạo thêm baseline package bắt buộc và không sao chép pin này vào mọi CAP/Epic.

Migration là công việc riêng: phân loại từng liên kết, bỏ pin cấu trúc trùng lặp, giữ pin evidence, chỉ chuyển policy `applies-to` thành dependency khi đã xác định consumer; không sửa hash hàng loạt để làm sạch lint.
