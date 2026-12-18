# Domain Concept — Đối tượng hoặc quan hệ · TPL-DOMAIN-OBJECT

Dùng [chuẩn Domain](../../references/domain-knowledge.md). Thay phần trong ngoặc nhọn, bỏ mục rỗng và ghi chú biên soạn.

```markdown
# <Tên tiếng Anh> — <Tên nghiệp vụ tiếng Việt>

> Bounded Context: <Tên miền>

**<Tên chuẩn>** là <bên, vật hoặc quan hệ nào>, dùng để <mục đích kinh doanh>. <Phân biệt với khái niệm dễ nhầm bằng một tình huống cụ thể.>

## 1. Định danh

<Mã hoặc cách nhận biết, phạm vi duy nhất, ví dụ nếu đã biết định dạng.>

## 2. Thuộc tính nghiệp vụ

| Thuật ngữ | Tên tiếng Việt | Ý nghĩa |
|---|---|---|
| <Tên chuẩn> | <Tên gọi> | <Nghĩa riêng tại miền. Dẫn định nghĩa chung nếu có.> |

<a id="concept-lifecycle"></a>

## 3. Vòng đời

| Trạng thái | Tên tiếng Việt | Ý nghĩa nghiệp vụ |
|---|---|---|
| <Mã> | <Tên> | <Hồ sơ ở tình trạng nào, điều gì luôn đúng?> |

## 4. <Chiều nghiệp vụ độc lập>

<Phân loại hoặc xác minh. Minh họa một tổ hợp hợp lệ dễ hiểu sai.>

## 5. Quan hệ và bất biến nghiệp vụ

<Quan hệ với đối tượng nào, số lượng nếu đã xác nhận, vai trò mỗi bên. Nêu điều luôn đúng trong phạm vi đã xác nhận. Giữ điều kiện thao tác tại đặc tả hành vi.>
```

Ví dụ, Contact giữ trạng thái cá nhân. Quan hệ công tác giữ CURRENT/FORMER và Primary. Không chuyển chức danh tại một công ty thành thuộc tính chung của người đó. Đổi anchor mẫu sang tên theo nghĩa trước khi dùng.

Khi review, kiểm tra tên đồng nghĩa, từ đa nghĩa và hai nguyên nhân có thể dẫn đến cùng trạng thái. Chỉ tách file nếu cần tra cứu độc lập. Xem [ví dụ xuyên miền](../../references/domain-examples.md).
