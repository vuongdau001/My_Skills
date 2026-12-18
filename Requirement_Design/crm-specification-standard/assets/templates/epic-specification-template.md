# Mẫu Epic theo mục tiêu

Tra [Domain Knowledge](../../references/domain-knowledge.md) và đặt liên kết một chiều tại nội dung sử dụng. Giữ điều kiện riêng và ngoại lệ. Không chép cả định nghĩa hoặc tạo mục truy vết ngược.

Flow giữ hành động và điểm rẽ, dẫn bảng điều kiện. OUT giữ trạng thái cuối. AC dùng dữ liệu cụ thể để kiểm BR. E10 bổ sung bằng chứng phục hồi. Rà [các cặp nội dung](../../references/content-ownership.md) trước khi bàn giao.

Giữ ID và revision, nguồn áp dụng, nhãn dễ hiểu và metadata. Dùng [catalog](../../references/epic-specification-catalog.md) để rà đủ. Chọn phần cần viết, gộp nội dung hoặc dẫn đúng điểm kế thừa. Giữ heading E03 đúng locator. Không sinh mục trống. Xem [hướng dẫn Engineer](../../references/engineer-guide.md).

## E01 Mục tiêu và phạm vi

Mở bằng một tình huống, dẫn kết quả C02 và phạm vi C06. Nêu điều gì phải đúng sau thao tác, kể cả dữ liệu cần giữ nguyên. Xem [ví dụ](../examples/capability-to-epic/05-epic-specification.md).

Ai muốn đạt kết quả gì, ranh giới đợt này, Capability cha và điều loại trừ. E02 chỉ bổ sung khái niệm/actor riêng.

## E03 Use Case

Trigger, precondition, FLOW, STP, B và OUT với tên dễ hiểu. Dẫn rule, mã điểm mở và kết quả từng nhánh, kể cả dữ liệu phải giữ khi lỗi. Dùng [sơ đồ](../../references/review-visualization-standard.md) nếu giúp review. E04 bổ sung lifecycle riêng khi cần.

## E05 Business Rules

Mỗi BR có điều kiện, kết quả, ngoại lệ và nguồn. Quy tắc chung có một owner. Tổ hợp phức tạp dùng bảng quyết định, chỉ ra overlap, ưu tiên và trường hợp chưa xác định.

## E06 Dữ liệu và validation

Chỉ ghi ý nghĩa, mapping, default, quyền sửa và giới hạn khác chuẩn hoặc cần quyết định. AI đối chiếu schema, rule chung, constraint và ngoại lệ trước khi hỏi.

## E07 Quyền và phạm vi

Actor × action × scope, kiểm server, field nhạy cảm, ca bị từ chối. Dẫn model quyền nếu đủ.

## E08 Tương tác

Tương tác đặc thù và tham chiếu Screen/Scenario. Tái dùng Design System. Giữ metadata prototype và evidence theo gate, kể cả scope N/A khi yêu cầu.

## E09 Tích hợp

Cam kết liên hệ thống, dữ liệu còn lại, side effect, hành vi lỗi và gửi lại. Sequence khi cần, không ngầm chốt thứ tự hay transaction. E10 dẫn nhánh lỗi E03. E11–E13 ghi NFR, migration và lựa chọn giải pháp có tác động lâu dài nếu áp dụng.

## E14 Nghiệm thu

Mỗi AC có điều kiện, thao tác, kết quả quan sát được và nguồn phân xử. Chọn ví dụ phân biệt các nhánh dễ nhầm.

## E15 Phạm vi theo đợt (nếu có)

Nếu chia đợt, dẫn bước E03, AC, dependency và phần hoãn. Nêu cách kiểm kết quả sau khi tích hợp. Bỏ heading khi giao toàn bộ.

## E16 Quyết định còn mở

Mỗi câu hỏi một ID, tình huống, căn cứ đã kiểm, lựa chọn và hệ quả, khuyến nghị, người chốt, nhánh bị chặn. Dẫn C08 nếu dùng chung. Khi chốt, cập nhật owner và consumer rồi bỏ phần đã giải quyết. Giữ phạm vi, revision áp dụng, nguồn quyết định và bằng chứng cần thiết.

<details>
<summary>Metadata mẫu, thay ID và revision bằng giá trị đã cấp</summary>

```crm-spec-kit
{
  "schema_version": 1,
  "kind": "Epic",
  "artifact_id": "<epic-id>",
  "revision": "<epic-revision>",
  "review_verdict": "Chưa kiểm",
  "epic_policy": "use-case-v1",
  "use_case": {"level": "user-goal", "locator": "#e03-use-case"}
}
```

</details>

Áp dụng [hồ sơ hiện hành](../../references/current-state-and-history.md): cập nhật vị trí canonical theo target/scope, không tạo file theo lần chạy hoặc timeline. Review/check không tự sửa target; evidence stale phải được đánh giá lại.
