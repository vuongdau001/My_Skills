# Mẫu metadata artifact

ID: **TPL-ARTIFACT-METADATA** · CRM Workflow Kit 1.10.0 · 05/11/2026

Áp dụng [standard viết artifact](../../references/artifact-writing-standard.md). Đây là mẫu; thay hướng dẫn bằng dữ liệu thực, giữ gap khi thiếu input. Không suy approval từ việc điền đủ mục.

**Bố cục:** Chỉ áp dụng phân cấp cho phần giải thích Markdown; block metadata vẫn đúng schema, không thêm separator/bullet/markup vào JSON. Xem [phân cấp Markdown chung](../../references/artifact-writing-standard.md#13-phân-cấp-thị-giác-bằng-markdown-thuần).

Nội dung để người đọc nằm trước metadata: tiêu đề, ý chính, context, nội dung nghiệp vụ, gap và handoff. Thêm đúng một block cuối file; có thể thu gọn bằng details khi viewer hỗ trợ.

Mẫu dưới minh họa Capability schema 1. Chọn đúng kind/schema, ID/revision và vocabulary. Không gán work_status cho Capability. Knowledge records mới dùng các template schema 3 riêng.

artifact_id và defined_ids là definitions; references là links tương đối từ artifact. trace_links có ID/path/relation và binding theo [chính sách liên kết](../../references/revision-and-change-impact.md#liên-kết-cấu-trúc-dependency-và-bằng-chứng). `parent` không cần revision/hash; dependency live có thể dẫn locator và bỏ pin; evidence/verifies snapshot bắt buộc revision/hash đúng input đã đánh giá. Thay `<assigned-capability-id>` bằng ID được cấp theo quy ước của workstream trước khi dùng block này.


Với Epic, bổ sung epic_policy và use_case theo [mẫu Epic](epic-specification-template.md). Story dùng Epic ID, revision và path có anchor E03 trong trace `derived-from`. Ví dụ, đặt `id: EPIC-CRM-003`, `revision: r1` và `path: ../02-epics/EPIC-CRM-003.md#e03-step-02` nếu đây là file và anchor thật.

<details>
<summary>Metadata mẫu — thay bằng giá trị thật</summary>

```crm-spec-kit
{
  "schema_version": 1,
  "artifact_id": "<assigned-capability-id>",
  "kind": "Capability",
  "revision": "draft-r1",
  "defined_ids": [],
  "review_verdict": "Chưa kiểm",
  "references": []
}
```

</details>

Áp dụng [hồ sơ hiện hành](../../references/current-state-and-history.md): cập nhật vị trí canonical theo target/scope, không tạo file theo lần chạy hoặc timeline. Review/check không tự sửa target; evidence stale phải được đánh giá lại.

Ví dụ liên kết (thay ID/path bằng hồ sơ thật):

```json
{"id":"CAP-CRM-001","path":"../01-capabilities/CAP-CRM-001-customer-management.md","relation":"parent"}
```

```json
{"id":"CAP-CRM-001","path":"../01-capabilities/CAP-CRM-001-customer-management.md#c05--requirement-và-kiểm-soát-dùng-chung","relation":"depends-on","binding":"live"}
```

Không khai pin ngược từ CAP tới Epic chỉ để thể hiện cây. Review pin input chính xác trong hồ sơ review; không tự refresh khi input đổi.
