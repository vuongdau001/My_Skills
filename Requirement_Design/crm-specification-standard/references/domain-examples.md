# Từ yêu cầu tới tài liệu và nơi dùng · CRM-DOMAIN-EXAMPLES

Ví dụ minh họa, không dùng làm chính sách mặc định. Xem [quy trình](domain-knowledge.md).

## Khởi tạo khi chưa có Domain

Đầu vào “Chỉ tạo cơ hội khi khách hàng hoạt động, kể cả khi người phụ trách vừa thay đổi”. Xác định Customer và Pipeline có vòng đời riêng, tra quyền thay AM, kiểm xem điều kiện Active được đánh giá lúc chọn hay lúc ghi. Nếu chưa có căn cứ, ghi điểm cần xác nhận tại nơi ra quyết định.

- Domain Map ghi Customer Relationship cung cấp trạng thái, Sales Opportunity quyết định tiếp nhận cơ hội. Mũi tên thể hiện thông tin cung cấp, không chỉ định hạ tầng.
- customer.md định nghĩa Customer, ý nghĩa Active, phân biệt xác minh pháp lý. pipeline.md định nghĩa cơ hội và liên kết Customer.
- Shared Data ghi hàng “Trạng thái khách hàng | Customer Relationship | Theo trạng thái hồ sơ | Chưa xác nhận cách xử lý dữ liệu đổi đồng thời”.
- Tại CAP C05, dẫn mục vòng đời Customer và ghi chính sách áp dụng cho cả tạo và nhập cơ hội nếu nguồn bao phủ cả hai. Không chép lại mọi trạng thái.
- Tại Epic E03/E05, dẫn trực tiếp cùng mục. Khi nguồn quy định kiểm lúc ghi, ghi rõ tình huống đã chọn Customer Active nhưng Customer đổi sang Inactive trước khi lưu. E14 cần kết quả kiểm được, ví dụ không tạo cơ hội và không sinh lệnh công việc khi bị từ chối.

## Đổi nội dung

Nếu chỉ đổi nhãn nút, cập nhật hồ sơ hành vi. Nếu thêm trạng thái Customer, tra nghĩa và nguồn trước, rà nơi đọc, xác định trường hợp cần sửa và trường hợp vẫn đúng. Dùng lại anchor cũ nếu nghĩa không đổi. So hành vi sau sửa cho người có quyền, người bị từ chối, dữ liệu cũ và thao tác đang dở.

## Kiểm phát hiện sai

- “Có email là xác định được Contact” không đúng khi cho phép địa chỉ trùng. Chưa xác nhận multi-match thì treo riêng việc tự liên kết.
- “Người phụ trách mới đương nhiên hưởng tỷ lệ cũ” trộn trách nhiệm và quyền lợi. Tách lịch sử phân công khỏi hiệu lực phân bổ.
- “Domain liệt kê toàn bộ màn hình đang dùng Active” tạo nghĩa vụ bảo trì ngược. Bỏ danh sách, giữ link tại đúng nơi tiêu thụ.

## Đối chiếu độ sâu trên cùng khái niệm

| Mức | Đoạn minh họa | Nhận xét |
|---|---|---|
| Quá nông | Data Scope là phạm vi dữ liệu. | Chỉ dịch tên, chưa nói phạm vi của ai và cho hành động nào. |
| Phù hợp | Data Scope là tập hồ sơ mà một chủ thể được phép thực hiện một hành động cụ thể. Thấy tên khách hàng có thể chưa đủ quyền mở chi tiết. | Giải thích nghĩa và giới hạn bằng một ví dụ. |
| Quá sâu | Khi mở màn hình, kiểm mã quyền rồi lọc theo đơn vị của người dùng. | Đưa điều kiện và kết quả vào Epic, cách truy vấn vào Solution. |

## Tình huống hồi quy cho người review

Đọc cột yêu cầu trước. Tự chọn tầng, so với kết quả mong đợi và thử phản ví dụ. Giả định đây là các thay đổi đã được giao, chưa phải quyết định nghiệp vụ thực tế.

| Yêu cầu | Sửa Domain? | Nơi xem xét và lý do |
|---|---|---|
| Đổi dung lượng tệp hoặc quyền xuất của một chức năng | Không | Epic giữ giới hạn và ma trận riêng. |
| Đổi giờ chạy tác vụ hoặc cách gửi Webhook | Không | Solution hoặc đặc tả vận hành nếu nghĩa và thẩm quyền giữ nguyên. |
| Thay điều kiện chung để nhiều chức năng tiếp nhận cơ hội | Không | Capability sở hữu chính sách xuyên chức năng. |
| Thêm trạng thái khách hàng, loại quan hệ hoặc đổi nghĩa AM Host | Có | Domain Concept thay đổi. Rà điều kiện tại các bên sử dụng. |
| Chuyển chủ hợp đồng từ hệ thống ngoài sang CRM | Có | Rà Domain Map, Shared Data và khái niệm bị ảnh hưởng. |
| Thêm trạng thái và thay thông báo từ chối | Một phần | Domain giải thích trạng thái. Epic giữ thông báo. Kiểm chính sách chung nếu có. |
| Hai nguồn khác nhau về quyền quản lý danh mục | Chưa chốt | Nêu hai căn cứ, giữ mở phần quyền chưa rõ. Không suy quyền mới từ ví dụ. |

## Ví dụ review xuyên miền

| Tình huống | Cách phân xử |
|---|---|
| Resource dùng trong theo dõi tương tác, bàn giao AM và lệnh công việc | Xác định đang nói tới tập hồ sơ tính tương tác, tập hồ sơ chuyển trách nhiệm hay nguồn lực triển khai. Hai tập hồ sơ có thể khác nhau. |
| Active, Group, Project, Email, Owner và Sale xuất hiện ở nhiều nơi | Hỏi trạng thái của ai, nhóm nào, dự án dự kiến hay đã đăng ký, địa chỉ hay thư, trách nhiệm gì, nhân sự hay loại lệnh. Chỉ gộp nghĩa khi có căn cứ. |
| Biên bản viết Datbot, nguồn khác ghi Dashboard | Trong ví dụ CRM này, chủ nghiệp vụ xác nhận cùng một hệ thống. Dùng Dashboard. Ở dự án khác cần kiểm lại, tránh thay tên hàng loạt từ suy đoán. |
| Customer gợi ý Project Name khi lập Pipeline | Xác minh ai đặt tên, ai được đổi, báo cáo dùng tên nào sau khi nguồn đổi. Chưa đủ căn cứ để suy ra Customer quản lý tên suốt vòng đời. |
| SWO có tỷ giá nhưng Shared Data mới ghi nhận Pipeline | Bổ sung bên dùng khi có bằng chứng. Giữ mở nguồn tỷ giá và kỳ áp dụng nếu chưa chốt. |
| Hai khách hàng cùng Inactive | So sánh nguyên nhân thủ công với F2. Last Interaction là mốc, đủ điều kiện tiếp nhận là điều kiện, Takeover thành công là sự kiện và trở về New là kết quả trong ví dụ này. Không suy ra Contact tự hoạt động lại. |

Khi bàn giao một khách hàng, thử riêng quyền xem thư cũ, phần doanh thu kỳ trước và trách nhiệm hiện hành. Mỗi câu hỏi có thể thuộc một miền khác nhau. Nêu vị trí nguồn và mức chắc chắn cho từng kết luận.
