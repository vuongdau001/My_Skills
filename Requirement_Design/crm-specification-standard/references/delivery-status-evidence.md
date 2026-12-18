# Status Jira và tiến độ phân tích, triển khai

Mã tài liệu: **CRM-TRACKING** · Gói CRM 1.3.1 · 03/11/2026

**Mục đích:** Tách trạng thái Jira khỏi readiness và kết quả nghiệm thu.

**Đọc khi:** Cập nhật công việc, xem blocker hoặc báo cáo tiến độ.


<a id="workflow-11"></a>

## Ý nghĩa từng status Jira và quy tắc chuyển


<a id="workflow-11-1"></a>

### Epic

| Status | Ý nghĩa | Điều kiện chính |
|---|---|---|
| `todo` | Đã được phép ghi nhận phạm vi, chưa bắt đầu làm rõ/thực hiện | Có Capability refs, scope sơ bộ và owner |
| `inprogress` | Đang phân tích, thiết kế, triển khai hoặc kiểm chứng | Nêu phạm vi và bước đang thực hiện |
| `done` | Đã nghiệm thu phạm vi revision áp dụng được định danh của Epic | Đạt DoD Epic tại mục [DoD để đóng Epic: `inprogress` → `done`](readiness-completion-and-approval-gates.md#workflow-8-4) |
| `cancel` | Không tiếp tục phạm vi Epic theo quyết định | Có authority/reason và đánh giá tác động tới Capability |

Giữ `inprogress` nếu bị chặn. Ghi blocker, người xử lý và thời hạn nếu đã biết.


<a id="workflow-15"></a>

## Theo dõi Requirement Backlog và Development Backlog


<a id="workflow-15-1"></a>

### Requirement Backlog

Quản lý bằng hồ sơ Capability và Jira Epic, với bảng readiness các hạng mục; không dùng số đầu việc phân tích đã đóng để đo độ rõ requirement. Khi được hỏi current status, đối chiếu:

- Capability/Epic nào đã có người làm rõ, ai quyết định nghiệp vụ.
- Requirement/AC đang làm rõ, chờ review hay đã được xác nhận; owner và hạn.
- Solution đang phân tích, chờ review hay đã được xác nhận; owner và hạn.
- QA đã xác nhận testability chưa.
- Câu hỏi/dependency chặn đang chờ ai và bao lâu.
- Phần scope nào đã có revision áp dụng yêu cầu + solution hợp lệ; phần nào còn mở.
- PM đã duyệt tạo những Epic nào và thực tế tạo được những ticket nào.

Không cần thêm S1/S2/S3 thành Jira status. Độ rõ requirement được xác định từ output, reviewer và revision áp dụng evidence, không từ cảm nhận rằng Epic “đã được 70%”.

| Hạng mục trên Epic | Owner | Tín hiệu tiến độ | Đầu ra / xác nhận | Hạn / blocker |
|---|---|---|---|---|
| Requirement và AC | BA | Chưa làm / Đang làm / Chờ review / Đã xác nhận | Spec, decision refs và Business/BA review | Người xử lý và hạn |
| Solution | Dev | Chưa làm / Đang làm / Chờ review / Đã xác nhận | Solution/contract refs và technical review | Người xử lý và hạn |
| Testability | QA | Chưa làm / Đang làm / Chờ review / Đã xác nhận | Coverage/matrix sơ bộ và QA review | Người xử lý và hạn |
| Phạm vi bàn giao | BA/PM theo policy dự án | Chưa đủ / Đang review / Đủ điều kiện | Spec/revision, review và evidence thật | Người xử lý và hạn |

Các tín hiệu trên là metadata/checklist readiness, không phải Jira status mới. Nếu không có custom field, dùng section thống nhất trong Epic. “Đã xác nhận” phải có người/revision/evidence; Epic vẫn `inprogress` cho đến nghiệm thu. Phần chuẩn đã chốt nằm trong Git; Jira giữ các tín hiệu tiến độ động.


<a id="workflow-15-2"></a>

### Development Backlog
Theo dõi từng Epic theo revision, phạm vi đã triển khai, build, AC đã kiểm và kết quả nghiệm thu. Tách lỗi chặn với phần đã được phép hoãn. Một Epic có nhiều đợt vẫn chỉ được đếm một lần.

## Quy tắc đo và mẫu báo cáo

[Đo tiến độ và tổng hợp lên Capability](progress-measurement-and-capability-rollup.md) định nghĩa scope units, review coverage, revision áp dụng coverage, delivery, aging và acceptance, gồm unknown/zero denominator/cancel/change scope. Dùng mẫu báo cáo. Bốn dòng readiness tổng hợp ở trên phải truy xuống từng E item có ID/tên/revision/evidence; không coi nó là toàn bộ dữ liệu review. Ngưỡng SLA/aging theo [policy register](project-policy-register.md), chưa chốt thì chỉ báo age, không tự gán vi phạm.


---

**Liên quan:** [Điểm vào gói](../SKILL.md) · [Review và verdict](requirements-review-process-and-verdicts.md) · [Nguồn và cách điều chỉnh](standards-and-crm-tailoring.md).

Status được suy ra từ nguồn hiện hành và trả trong chat; không tạo báo cáo theo đợt. Các status Jira trên là quy ước tham khảo cần đối chiếu cấu hình dự án, không là quyền sửa ticket hoặc state.
