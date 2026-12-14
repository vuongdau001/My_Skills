# Mẫu record review/check

Mã tài liệu: **TPL-REQUIREMENTS-REVIEW-RECORD-TEMPLATE** · Gói CRM 3.1.0 · 12/12/2026

Áp dụng [standard viết artifact](../../references/artifact-writing-standard.md). Đây là mẫu; thay hướng dẫn bằng dữ liệu thực, giữ gap khi thiếu input. Không suy approval từ việc điền đủ mục.

**Bố cục:** Mỗi finding dài là một item có ID/tên rõ; expected, observed, evidence và gap là các trường riêng. Tách phần chưa kiểm khỏi verdict; trace đặt cuối finding. Xem [phân cấp Markdown chung](../../references/artifact-writing-standard.md#13-phân-cấp-thị-giác-bằng-markdown-thuần).

Mở bằng target/scope/revision và mục tiêu review. Nêu full/focused, checks/catalog/model áp dụng, phần chưa xét, người kiểm và mode author self-check/specialist/independent đúng thực tế.

<a id="spec-3-13"></a>

## Input và phạm vi kiểm

Nguồn, actor nghiệp vụ liên quan, người có thẩm quyền với từng nội dung, revision và hash target, cùng policy áp dụng. Thiếu input/authority nêu rõ. Dùng C01–C08, E01–E16, S01–S12 hoặc T01–T08 đúng loại; full specification review xét Q01–Q07.

## Kết quả từng phép kiểm

Index ngắn: item/check → verdict → finding/evidence. Với từng check dài, trình bày:

- **Điều kiện/phạm vi:** target, inventory và applicability; N/A có reason/authority.
- **Cách kiểm đã làm:** thao tác, witness/counterexample và source locator.
- **Expected/observed:** phân biệt kết quả mong đợi với điều đã thấy trong tài liệu/thực thi.
- **Evidence và kết luận:** refs/revision, verdict scoped, reviewer.
- **Finding:** ID, tác động/gate, owner/due; severity theo policy nếu đã chốt.

Với Epic, pin policy, Epic ID, locator E03 và phạm vi đợt và revision. Dùng E01–E03 để kiểm mục tiêu, boundary và từng đường đi tới outcome. Dùng E14–E16 để kiểm trace, phần còn lại, nghiệm thu đã có và evidence đúng đợt. Dẫn locator của từng finding.

Nếu phát hiện lẫn vai trò hoặc phạm vi, ghi locator, vai trò đang bị gán, vai trò đúng theo evidence và ảnh hưởng tới Use Case, rule quyền hoặc gate bàn giao. [Quy ước vai trò](../../references/artifact-writing-standard.md#business-and-sdlc-roles).

## Chỉnh lý theo chủ đề khi áp dụng

Dùng [quy trình chủ đề](../../references/requirements-review-process-and-verdicts.md#review-chỉnh-lý-theo-chủ-đề). Bảng mệnh đề/locator → đích → giữ/tách/gộp/xóa → lý do → consumer/AC → căn cứ còn thiếu. Kèm câu chữ đích dự kiến, scope bị chặn và người cần xác nhận nếu biết. Ghi riêng kết quả duyệt tổ chức và xác nhận nghiệp vụ, không suy approval từ đồng ý gộp. Với ASM, chỉ rõ đích hấp thụ, evidence và dependency còn lại; không ép DEC. Không bắt thêm bảng cho sửa nhỏ không đổi nghĩa.

## Findings và closure

Mỗi finding một mục có counterexample, correction/decision ref, reviewer closure và revision kiểm lại. Giữ counts total/disposed/Unknown/missing verification theo inventory; không che unknown bằng N/A hoặc tỷ lệ trung bình.

## Kết luận và bàn giao

Ghi scope đã/chưa đủ điều kiện, thiếu approval nào và receiver/next action. Check/review không sửa target hoặc tự đóng ticket. [Review protocol](../../references/requirements-review-process-and-verdicts.md), [mapping](../../references/catalog-check-model-mapping.md) và [policy](../../references/project-policy-register.md) tiếp tục áp dụng.

Trước code, nhận xét spec/model khác runtime test Pass. Sau code, evidence cần đúng build/config/run. Metadata Review chỉ khai báo verdict, không chứng nhận authority.

Áp dụng [hồ sơ hiện hành](../../references/current-state-and-history.md): cập nhật vị trí canonical theo target/scope, không tạo file theo lần chạy hoặc timeline. Review/check không tự sửa target; evidence stale phải được đánh giá lại.
