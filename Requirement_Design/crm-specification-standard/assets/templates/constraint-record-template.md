# Mẫu Constraint không state

ID: TPL-CONSTRAINT · CRM Workflow Kit 3.1.0 · 12/12/2026

Hướng dẫn tác giả: đọc [chuẩn knowledge records](../../references/knowledge-records-and-evidence.md). Phân biệt nghĩa vụ áp đặt với lựa chọn giải pháp đáp ứng; không đưa lựa chọn vào CST khi không có nguồn áp đặt đúng phạm vi. Không sao chép hướng dẫn quản trị vào hồ sơ.

# CST-CRM-001 — Tên ràng buộc

## 1. Ràng buộc và phạm vi

Giới hạn/nghĩa vụ đang áp dụng, điều kiện và ngoại lệ có căn cứ.

## 2. Nguồn và thẩm quyền áp đặt

Nguồn và locator/revision/SHA-256, hiệu lực và thẩm quyền thật. Thiếu nguồn phải giữ gap rõ, không coi là nghĩa vụ được chứng thực.

## 3. Cách kiểm và nơi sử dụng

Phương pháp đối soát tuân thủ và consumer thực sự. Không trộn lịch sử hoặc phương án thiết kế chưa được chọn.

## Metadata

```crm-spec-kit
{
  "schema_version": 3,
  "artifact_id": "CST-CRM-001",
  "kind": "Constraint",
  "revision": "r1",
  "references": [],
  "record": {
    "revision": "r1",
    "scope": "Phạm vi áp dụng",
    "statement": "Ràng buộc đang áp dụng",
    "owner": null,
    "evidence": [],
    "trace_links": [],
    "verification_method": "Cách đối soát nếu cần"
  }
}
```
