# Domain Policy — Nguyên tắc nghiệp vụ ổn định · TPL-DOMAIN-POLICY

Dùng [chuẩn Domain](../../references/domain-knowledge.md). Chỉ tách file khi có ngôn ngữ và cách đánh giá riêng.

```markdown
# <Tên tiếng Anh> — <Tên nghiệp vụ tiếng Việt>

> Bounded Context: <Tên miền>

**<Tên>** giúp <người dùng> quyết định <việc gì> dựa trên <dữ kiện nào>.

## 1. Khái niệm thành phần

| Thuật ngữ | Tên tiếng Việt | Ý nghĩa |
|---|---|---|
| <Thuật ngữ> | <Tên> | <Đơn vị, thời điểm hoặc sự khác biệt có ý nghĩa> |

## 2. Phạm vi áp dụng

<Đối tượng được xét, nguồn, tập liên quan và trường hợp loại trừ ổn định.>

## 3. Nguyên tắc nghiệp vụ

<Điều cần bảo toàn. Phân biệt dữ kiện đầu vào, chính sách và kết quả.>

## 4. Kết quả nghiệp vụ

<Ý nghĩa của kết quả, điều không thể suy ra từ kết quả.>

## 5. Quan hệ với các khái niệm khác

<Khái niệm nào liên quan và miền nào sở hữu? Một ví dụ phản chứng nếu cần.>
```

Ví dụ, cảnh báo thiếu tương tác biểu thị mức ưu tiên chăm sóc. Cảnh báo không tự chuyển người phụ trách. Ngưỡng vận hành, cách chạy lại và quyền xác nhận đặt tại nơi sở hữu quy tắc.
