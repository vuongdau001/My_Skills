# Từ nhu cầu đến hành vi sản phẩm

Capability giải thích vì sao một nhóm người cần năng lực này, họ muốn đạt kết quả gì và phạm vi trách nhiệm tới đâu. Epic mô tả một mục tiêu sử dụng trong phạm vi đó với hành vi đủ cụ thể để Dev và QA cùng hiểu. Hai tài liệu có thể nhắc cùng một sự việc nếu chúng trả lời hai câu hỏi khác nhau.

## Khi mới tiếp nhận

1. Đọc nhu cầu và căn cứ gốc. Xác định ai gặp khó khăn, họ cần quyết định gì, hậu quả nếu không giải quyết. Tìm CAP cùng phạm vi trước khi cấp ID. Khi chỉ có một màn hình hay API, tìm mục tiêu phía sau nó.
2. Viết ngắn C01–C04 theo điều đã biết. Giữ câu hỏi chưa rõ tại C08. Nếu giữ khung C05–C07, chỉ ghi phần có căn cứ hoặc trạng thái khám phá. Có thể chưa biết tên, số lượng hay ID Epic. Không suy KPI, quyền hoặc chính sách từ một mockup.
3. Mô tả một tình huống thực tế bằng lời của người dùng. Đi từ lúc phát sinh nhu cầu qua các bên phối hợp đến khi họ nhận kết quả. Dùng tình huống để thử lại phạm vi và nhận ra các nguyên tắc phải đúng trong nhiều thao tác.
4. Tại C06, xác định các điểm mà một người dùng hoặc bên nhận có thể dừng và kiểm chứng kết quả. Nêu lý do gộp, tách, mục tiêu C02, dependency và phần chưa giao. Một màn hình, nút bấm hay một dòng trong Function List chưa đủ căn cứ để tạo Epic.
5. Chọn mục tiêu đủ rõ để đặc tả. Các phần độc lập khác của CAP có thể tiếp tục khám phá. Rà C07 bằng hành trình thật, kể cả khi các Epic đều vượt qua kiểm thử riêng.

## Đặt thông tin ở đâu?

| Ý nghĩa | Capability | Epic |
|---|---|---|
| Nhu cầu | Ai gặp vấn đề gì, hệ quả, giá trị mong muốn | Một câu ngữ cảnh đủ hiểu lần thao tác |
| Kết quả | Qua nhiều thao tác, người dùng làm được gì | Điều gì đúng khi lần thao tác kết thúc |
| Luồng | Hành trình qua vai trò, thời điểm và hệ thống | Trigger, điều kiện trước, từng bước, nhánh, kết quả |
| Quy tắc | Nguyên tắc phải thống nhất hoặc dẫn nguồn sở hữu | Điều kiện, hành động, ngoại lệ riêng và điểm áp dụng quy tắc chung |
| Dữ liệu | Ý nghĩa và quan hệ chi phối nghiệp vụ | Field, mapping, validation, default, đơn vị, quyền đọc và sửa |
| Giao tiếp | Trách nhiệm mỗi bên và ranh giới dữ liệu | UI, contract, lỗi, retry, quyền và kết quả quan sát được |
| Kiểm chứng | C07 kiểm kết quả xuyên chức năng | E14 kiểm từng hành vi trên dữ liệu cụ thể |

## Khi viết Epic

Dùng C01, C02 và C06 để diễn đạt actor, trigger và kết quả ở E01. Đối chiếu C04–C05 và C08 trước khi chốt logic. Viết một đường đi chính rồi thử từng điểm từ chối, phụ thuộc và lỗi. Mỗi nhánh phải cho biết dữ liệu nào thay đổi hoặc được giữ nguyên. Ghi câu hỏi ở E16 nếu chưa đủ căn cứ để xác định kết quả. Dẫn về nguồn có thẩm quyền và hướng kiểm chứng.

Ví dụ, Sales cần theo dõi độc lập hai nhu cầu A và B. CAP giữ nhu cầu đó dù đã có Epic tạo mới. Epic giải thích khi nào tạo B và khi nào chỉ đang gửi lại cùng lần tạo B.

- **Flow** đi từ gửi yêu cầu đến bước kiểm tra rồi chuyển sang nhánh tạo, nghi trùng hoặc gửi lại.
- **BR** phân biệt hai lần tạo độc lập với hai lần gửi của cùng một lần tạo. Không mặc định trùng tên là gửi lại.
- **Data** xác định ý nghĩa, nguồn và giới hạn trường. Chỉ định nghĩa công thức tại một nơi.
- **AC** cho trước A, tạo B rồi ngắt phản hồi và gửi lại. Kiểm số lượng hồ sơ, liên kết và dữ liệu của A. Nếu chính sách nhận diện chưa chốt, ghi giới hạn của phép kiểm.

## Khi refine hoặc review

Đọc CAP và nguồn gốc trước khi đối chiếu các Epic đã viết. Ghi nhận các ý phải giữ trong phạm vi review, kể cả lý do, lợi ích của từng vai trò và điều chưa được xác nhận. Phân biệt nhu cầu có căn cứ với đề xuất mới được suy ra từ Epic. Không nâng mặc định cục bộ lên thành chính sách chung.

| Phép thử | Cách xử lý khi thiếu |
|---|---|
| Che danh sách Epic. Có thể hiểu nhu cầu và đề xuất ranh giới chức năng từ CAP không? | Khôi phục lập luận từ nguồn, giữ phần chưa rõ ở C08 |
| Đi ngược từ một AC. Có thể giải thích lợi ích và phạm vi được giao không? | Xem lại kết quả E01, C06 và C02. Không tạo link giả cho đủ |
| Đổi một điều kiện. Có mấy nơi phải sửa định nghĩa và nơi nào chỉ cần kiểm lại? | Hợp nhất định nghĩa cạnh tranh. Giữ ví dụ kiểm chứng và ngữ cảnh cần thiết |
| So trước và sau. Mất chủ thể, thời điểm, ngoại lệ, giá trị hay giới hạn xác nhận nào? | Khôi phục ý có căn cứ, nêu rõ thay đổi nghĩa cần xác nhận |

Nếu thay đổi chỉ liên quan độ dài một trường của form, kiểm E06, E08 và E14. Nếu phát hiện thay đổi quan hệ Customer–Pipeline, kiểm nguồn, CAP, mọi Epic sử dụng và C07. Khi chỉ review, báo phát hiện và ảnh hưởng. Khi được giao sửa, cập nhật đúng nơi sở hữu rồi kiểm lại nơi dùng. Không tối ưu theo số chữ hay số lần nhắc một khái niệm.

[Thực hành từ đầu vào](../assets/examples/capability-to-epic/01-business-input.md) · [Phân rã](backlog-hierarchy-and-decomposition.md) · [Quyền và điều kiện bàn giao](readiness-completion-and-approval-gates.md)

## Kiểm tra nơi định nghĩa

Áp dụng [ma trận phân cấp và bảo toàn](content-ownership.md). Xem [ví dụ Pipeline](../assets/examples/capability-to-epic/08-overlap.md).

## Thin Epic và trình bày dễ đọc

Chỉ mô tả hành vi đặc thù tại Epic, dẫn chiếu quy định chung và bảo toàn đủ bảy thuộc tính ngữ nghĩa (gồm cả nhãn đề xuất/điểm mở) theo [chuẩn Thin Epic](decision-driven-review.md#2-nguyên-tắc-thin-epic-và-bảy-thuộc-tính-bảo-toàn-ngữ-nghĩa). Ưu tiên bảng trạng thái ngắn gọn, không dồn đoạn văn dài và không dùng số dòng làm chỉ tiêu.
