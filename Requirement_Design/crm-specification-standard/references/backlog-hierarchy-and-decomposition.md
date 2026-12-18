# Phân cấp và phân rã Capability, Epic

Mã tài liệu: **CRM-DECOMPOSITION** · Gói CRM 1.3.1 · 03/11/2026

**Mục đích:** Chọn đúng đơn vị yêu cầu và cách tổ chức công việc.

## Quyết định phân cấp

Bắt đầu bằng nhu cầu trong nguồn. Kiểm tra phạm vi đã có trước khi tạo hồ sơ. Xác định năng lực cần được duy trì qua nhiều tình huống, rồi tìm các mục tiêu có điểm kết thúc riêng. Xem [cách viết hai tầng](capability-and-epic-writing-guide.md).

| Câu hỏi | Nơi xử lý | Phép kiểm |
|---|---|---|
| Vì sao cần quản lý cơ hội và ai hưởng lợi? | Capability | Mô tả được nhu cầu, kết quả, ranh giới ngay cả khi chưa có Epic |
| AM muốn ghi nhận thêm cơ hội cho khách hàng? | Epic | Có tác nhân, điểm bắt đầu, kết quả và cách kiểm tra |
| Cách kiểm tra trùng, từ chối hoặc xử lý mất phản hồi? | Trong Epic | Mỗi nhánh có kết quả, điều kiện và AC |
| Có thể tách API, form và lưu dữ liệu? | Solution và kế hoạch triển khai | Các phần phối hợp để đạt cùng mục tiêu |

### Khi nào tách hoặc gộp?

1. Đi dọc hành trình nghiệp vụ. Đánh dấu thời điểm người dùng có thể dừng và nhận một kết quả hữu ích.
2. Viết một câu cho mỗi mục tiêu. Nêu actor, trigger, kết quả, ngoại lệ quan trọng, dependency và outcome của CAP.
3. Giữ các đường đi cùng mục tiêu trong một Use Case E03. Tách khi kết quả độc lập cần nghiệm thu riêng. Một màn hình có thể hỗ trợ nhiều mục tiêu.
4. Kiểm cả trường hợp thiếu và chồng phạm vi. Giao một nơi định nghĩa chính sách chung. Khi có nhiều đợt giao, giữ các điều kiện bảo vệ ở từng đợt.
5. Thử lại với nguồn đầu vào, kể cả chức năng tích hợp, vận hành và chuyển đổi. Ghi điều chưa chốt ở C08 hoặc E16.

<a id="workflow-3"></a>

## Phân loại và phân cấp requirement


<a id="workflow-3-1"></a>

### Phân loại theo bản chất nội dung

| Loại | Cần mô tả gì? | Ví dụ CRM |
|---|---|---|
| Business requirement | Kết quả tổ chức muốn đạt | Cải thiện độ tin cậy của dữ liệu khách hàng |
| Stakeholder requirement | Nhu cầu của bên liên quan nghiệp vụ | AM cần biết khách hàng đã tồn tại và người đang phụ trách |
| Functional requirement | Hành vi hệ thống phải thực hiện | Kiểm tra quyền, phát hiện trùng, lưu và phản hồi |
| Non-functional requirement — NFR | Chất lượng/ràng buộc có cách kiểm chứng | Hiệu năng, bảo mật, tính sẵn sàng hoặc khả năng phục hồi với điều kiện đo rõ |
| Transition requirement | Điều kiện chuyển sang giải pháp mới | Mapping, làm sạch, migration và đối soát dữ liệu |

Đây là các loại nội dung, không phải năm tầng ticket. Một NFR hoặc rule dùng chung có thể áp dụng cho nhiều Epic; các đối tượng đó tham chiếu cùng ID và phiên bản.


<a id="workflow-3-2"></a>

### Phân cấp theo phạm vi và công việc

| Cấp | Định nghĩa trong CRM | Nội dung cần quản lý | Nơi quản lý |
|---|---|---|---|
| Capability | Phạm vi chức năng nghiệp vụ tổng thể cần theo dõi xuyên suốt | Mục tiêu, scope, yêu cầu dùng chung, danh sách Epic, AC cấp Capability và tiêu chí nghiệm thu tổng thể | Tài liệu Git |
| Epic | Một kết quả thuộc Capability, kèm hành vi thực hiện và nghiệm thu | E01–E16 | Hồ sơ Epic |

Trước khi chọn cấp, dùng [nguồn phạm vi cấp dự án](source-scope-and-decomposition-checkpoint.md#project-placement) để xác định vai trò của cấp cha và các nhóm liền kề.

Ví dụ, quản lý quan hệ khách hàng bao gồm ghi nhận khách hàng và gắn người liên hệ. Một lần gắn có thể đồng thời kích hoạt Contact. Kiểm cả liên kết và trạng thái trong cùng kết quả.

## Nguồn nội dung bổ sung trước phân rã

Đọc [catalog CAP](capability-specification-catalog.md) để làm rõ phạm vi, sau đó dùng [catalog Epic](epic-specification-catalog.md) cho mục tiêu được chọn.


---

**Liên quan:** [Điểm vào gói](../SKILL.md) · [Review và verdict](requirements-review-process-and-verdicts.md) · [Nguồn và cách điều chỉnh](standards-and-crm-tailoring.md).
