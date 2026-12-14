# Mẫu Assumption không state

ID: TPL-ASSUMPTION · CRM Workflow Kit 3.1.0 · 12/12/2026

Hướng dẫn tác giả: đọc [quy trình đóng ASM](../../references/knowledge-records-and-evidence.md#đóng-assumption-theo-nơi-sở-hữu-kết-luận). Kết quả có thể được hấp thụ trực tiếp vào CAP/Epic/shared model/contract hoặc DEC hiện có; không bắt tạo DEC mới. Xác minh một phần thì giữ phần chưa kiểm và dependency tương ứng. Chỉ xóa sau khi đích, evidence và mọi consumer được xử lý; không giữ ASM làm archive hoặc đổi kind mà giữ mã ASM. Không sao chép hướng dẫn này thành nội dung nghiệp vụ.

# ASM-CRM-001 — Tên giả định

## 1. Giả định và phạm vi

Điều đang tạm tin nhưng chưa xác nhận; phạm vi sử dụng cụ thể.

## 2. Căn cứ và cách kiểm

Căn cứ tạm tin, phương pháp xác minh, người phụ trách và thời hạn nếu được giao. Nguồn thật có locator/revision/hash; chưa biết người phụ trách thì null, không bịa.

## 3. Nếu sai và nơi sử dụng

Tác động lên thiết kế, dữ liệu, quyền, trạng thái và consumer. Phương án xử lý chưa được phê duyệt phải ghi rõ là đề xuất; chấp nhận rủi ro chưa chứng minh giả định đúng.

## Metadata

```crm-spec-kit
{
  "schema_version": 3,
  "artifact_id": "ASM-CRM-001",
  "kind": "Assumption",
  "revision": "r1",
  "references": [],
  "record": {
    "revision": "r1",
    "scope": "Phạm vi áp dụng",
    "statement": "Điều chưa được xác nhận",
    "owner": null,
    "evidence": [],
    "trace_links": [],
    "basis": "Căn cứ hiện có, chưa chứng minh đúng",
    "validation_method": "Cách xác minh thực tế trong phạm vi áp dụng",
    "if_false": "Tác động và phương án cần xác nhận nếu giả định sai"
  }
}
```
