# Bắt đầu với CRM Workflow Kit 4.9.5

Hãy nói mục tiêu bằng ngôn ngữ quen thuộc. AI tự chọn bước tiếp theo. Bạn có thể bắt đầu từ một câu, file, mockup hoặc chức năng đang chạy.

| Thử giao việc | Kết quả mong đợi |
|---|---|
| Tôi muốn import Pipeline từ Excel | Flow đầu tiên, quy tắc kế thừa, lựa chọn đối với dòng lỗi và tác động lên WO |
| Chuẩn hóa Revenue theo đề xuất đã thống nhất | Sửa nơi sở hữu và các consumer trong phạm vi, giữ ngoại lệ, kiểm chứng trước và sau |
| Hai dev hiểu retry khác nhau, test thế nào? | Hai kết quả đối lập, nguồn phân xử, ca kiểm thử và điểm cần chốt |
| Rà giúp tôi | Findings trong chat và cách xử lý |
| Rà và sửa giúp tôi | Tự chuyển sang chỉnh sửa phần đủ căn cứ và kiểm lại |

Đọc [cách làm việc](references/engineer-guide.md), [nâng cấp 4.1](UPGRADE-4.1.md) hoặc [cài đặt](BOOTSTRAP.md). Bảng dưới dành cho người muốn gọi cụ thể.

## Chọn việc cần làm

| Function | Purpose |
|---|---|
| [crm-setup-project](workflows/crm-setup-project.md) | Set Up Project |
| [crm-define-capability](workflows/crm-define-capability.md) | Define Capability |
| [crm-specify-epic](workflows/crm-specify-epic.md) | Specify Epic |
| [crm-design-solution](workflows/crm-design-solution.md) | Design Solution |
| [crm-review-specification](workflows/crm-review-specification.md) | Review Specification |
| [crm-check-readiness](workflows/crm-check-readiness.md) | Check Readiness |
| [crm-check-handoff](workflows/crm-check-handoff.md) | Check Handoff |
| [crm-check-completion](workflows/crm-check-completion.md) | Check Completion |
| [crm-assess-change](workflows/crm-assess-change.md) | Assess Change |

Status và next step dùng [hướng dẫn chung](references/conversational-status-and-next-step.md); không thêm workflow. [BA guide](references/ba-getting-started.md) giúp phân rã scope. [Commit policy](references/commit-message-policy.md) chỉ áp dụng khi được giao commit.

Đi từ nhu cầu tới Capability, phân rã mục tiêu thành Epic rồi làm rõ hành vi, solution, prototype, kiểm chứng và bàn giao. [Thử với một đầu vào](assets/examples/capability-to-epic/01-business-input.md).

Nâng từ 2.x: đọc [migration](references/artifact-layout-and-migration.md); update kit không xóa/migrate hồ sơ dự án hoặc bật hook/CI.

## Hồ sơ tri thức, CAP/Epic và chỉnh lý

Đọc [knowledge records](references/knowledge-records-and-evidence.md) cho DEC chỉ giữ kết luận/lý do/phạm vi/căn cứ, và ASM đóng về đúng nơi sở hữu, không bắt tạo DEC. [Capability](references/capability-specification-catalog.md#nội-dung-hiện-hành-và-nơi-sở-hữu) giữ outcome/shared controls/allocation; [Epic](references/epic-specification-catalog.md#nội-dung-hiện-hành-và-hấp-thụ-hồ-sơ-tri-thức) cụ thể hóa hành vi và AC. [Review chủ đề](references/requirements-review-process-and-verdicts.md#review-chỉnh-lý-theo-chủ-đề) phân bổ từng mệnh đề và tách duyệt tổ chức khỏi xác nhận nghiệp vụ. Cài kit mới không tự sửa hồ sơ dự án.

## Kiểm tra nội dung lặp

Xem [lệnh overlap và nâng cấp](UPGRADE-4.2.md), [quy tắc review](references/content-ownership.md) và [ví dụ Pipeline](assets/examples/capability-to-epic/08-overlap.md).

## Domain Knowledge 4.5

Xem [quy ước Domain](references/domain-knowledge.md) và [hướng dẫn nâng cấp](UPGRADE-4.5.md).

Khi giao “review toàn bộ Domain”, yêu cầu kết quả ở ba cấp gồm từng khái niệm, trong miền và xuyên miền. Khi phát hành cho nhóm, xem [kiểm chứng gói](INSTALL.md). Chọn từng công cụ khi chạy doctor. Tùy chọn both dành cho Antigravity và Claude.

## Context Engine và Decision Review 4.6

Xem [chuẩn tự chủ và đa góc nhìn review](references/decision-driven-review.md) cùng [hướng dẫn nâng cấp](UPGRADE-4.6.md).

## Review và thiết kế kiểm thử tùy chọn

Khi người dùng yêu cầu đánh giá khả năng kiểm chứng, Test Model, Test Case, coverage hoặc kết quả chạy, chọn đúng workflow dưới đây. Xem [cách dùng](UPGRADE-4.7.md). Giữ luồng soạn đặc tả độc lập.

- [crm-review-testability](workflows/crm-review-testability.md) — Rà từng tiêu chí, tình huống biên và quyết định thiếu.
- [crm-design-test-model](workflows/crm-design-test-model.md) — Dựng biến, giả định, nhánh và đối chứng.
- [crm-design-test-case](workflows/crm-design-test-case.md) — Thiết kế ca từ nhánh và liên kết kỳ vọng với nguồn.
- [crm-review-test-design](workflows/crm-review-test-design.md) — Phản biện độc lập phạm vi và tính đúng đắn của phép kiểm.
- [crm-assess-test-results](workflows/crm-assess-test-results.md) — Đối chiếu bằng chứng, lịch sử và tác động khi thay đổi.
