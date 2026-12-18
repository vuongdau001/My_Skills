# D10 — Solution, thiết kế và kiểm chứng

Mã tài liệu: **D10** · Gói CRM 1.3.1 · 03/11/2026

**Mục đích:** Xác định hồ sơ, inventory và cách kiểm đủ cho mô hình này.

**Đọc khi:** Model áp dụng cho scope hoặc cần review delta của model được kế thừa.


## Inventory, phép kiểm và điều kiện dừng

- **Inventory** gồm thành phần thay đổi, giao diện, giả định, ràng buộc, BR/AC và kế hoạch kiểm chứng.
- **Review** đối chiếu thiết kế với từng kết quả E03, quyền, lỗi, dữ liệu và giới hạn vận hành.
- **Đủ để bàn giao** khi đã giải quyết điểm chặn và xác định được cách kiểm từng kết quả.

**Đầu vào:** scope/revision, nguồn/authority, model hiện có và delta. **Evidence:** inventory có ID/disposition, witness/counterexample, output refs, findings và reviewer closure.

Nếu thiếu input ghi **Chưa kiểm**; có gap/mâu thuẫn ghi **Không đạt**; chỉ N/A khi không áp dụng có lý do và reviewer. Mọi gap chặn scope ngăn bàn giao.


<a id="spec-d10"></a>

### D10. Solution, decomposition và testability

**Nội dung** gồm hiện trạng, thay đổi, lựa chọn và lý do, hợp đồng dữ liệu, dependency, rủi ro, tác động, migration và rollback khi áp dụng.

**Review đủ:** Dev/TL đọc lại rule bằng solution cụ thể; BA xác nhận hiểu khớp; QA nêu cách setup/observe/assert. Không cần thiết kế mọi dòng code trước revision áp dụng. Nếu chưa chứng minh được điều kiện quan trọng, ghi câu hỏi/blocker hoặc thực hiện nghiên cứu có timebox; không dùng từ “solution checked” để che giả định.


---

**Liên quan:** [Điểm vào gói](../../SKILL.md) · [Review và verdict](../requirements-review-process-and-verdicts.md) · [Nguồn và cách điều chỉnh](../standards-and-crm-tailoring.md).
