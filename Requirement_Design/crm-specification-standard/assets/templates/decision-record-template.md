# Mẫu Decision không state

ID: TPL-DECISION · CRM Workflow Kit 3.1.0 · 12/12/2026

Hướng dẫn tác giả: đọc [chuẩn knowledge records](../../references/knowledge-records-and-evidence.md). Thay nội dung mẫu bằng dữ liệu thật; không sao chép hướng dẫn quản trị vào hồ sơ. Kết luận thiếu xác nhận/rationale có căn cứ phải giữ finding/question rõ trong review, không tự điền để qua gate.

# DEC-CRM-001 — Tên quyết định

## 1. Quyết định

Kết luận hiện hành đã lựa chọn/xác nhận, đủ điều kiện và ngoại lệ. Không lặp cùng statement ở phần mở đầu.

## 2. Lý do

Lý do chọn có căn cứ. Không đưa phương án đã bỏ, timeline hoặc nhật ký BA–AI vào hồ sơ.

## 3. Phạm vi

Đối tượng/nghiệp vụ áp dụng và ngoại lệ phạm vi cần thiết; dẫn consumer thực sự.

## 4. Căn cứ

Nguồn và locator, revision, SHA-256; người xác nhận và phạm vi xác nhận theo evidence thật. Không dựng approval/timestamp. Metadata cuối file giữ schema 3, không state và statement cùng nghĩa với nội dung trên.

## Metadata

```crm-spec-kit
{
  "schema_version": 3,
  "artifact_id": "DEC-CRM-001",
  "kind": "Decision",
  "revision": "r1",
  "references": [],
  "record": {
    "revision": "r1",
    "scope": "Phạm vi áp dụng",
    "statement": "Nội dung được lựa chọn/xác nhận",
    "owner": null,
    "evidence": [],
    "trace_links": [],
    "authority": null
  }
}
```
