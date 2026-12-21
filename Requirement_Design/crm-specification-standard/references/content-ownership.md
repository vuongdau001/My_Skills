# Phân cấp và kiểm tra nội dung lặp

Một quy định có một nơi định nghĩa trong phạm vi áp dụng. Giữ nguồn, ngoại lệ, tình trạng xác nhận và đơn vị ở đó. Nơi dùng có thể dẫn chiếu, mô tả tác động đối với người dùng hoặc kiểm chứng bằng dữ liệu cụ thể. Nếu hai quy định chỉ giống tên, hãy so actor, thời điểm, điều kiện, đơn vị, hiệu lực và ngoại lệ trước khi gộp.

## Ranh giới Domain

Theo [chuẩn phân tầng](domain-knowledge.md), Domain giải thích nghĩa, quan hệ, vòng đời, bất biến và nguồn dữ liệu. Capability giữ chính sách xuyên chức năng, Epic giữ hành vi cụ thể và Solution giữ cách triển khai. Dẫn định nghĩa từ nơi sử dụng, giữ ngoại lệ và căn cứ tại nơi sở hữu. Khi refine, thử đổi cách thực hiện trong khi giữ nguyên nghĩa. Nếu Domain vẫn đúng, giữ nguyên file. Khi review, tách phát hiện ngữ nghĩa khỏi kết quả lint.

## Viết theo trình tự công việc

1. Từ nguồn, viết C01–C04 và điểm mở C08. Xác định nguyên tắc chung C05 và hình dung tình huống thành công ở C07 trước khi phân rã C06. Che tên Epic và mọi liên kết xuống dưới. Người đọc vẫn phải hiểu ai gặp vấn đề gì, mục tiêu và điều kiện thành công. Chưa có Epic thì để ngỏ phân công.
2. Phân rã theo mục tiêu sử dụng. Viết luồng của từng Epic, bổ sung quy tắc và phép kiểm. Gắn liên kết phối hợp từ CAP sau khi có hồ sơ thật. Chỉ sửa mục tiêu CAP nếu có căn cứ nghiệp vụ.
3. Rà trong một hồ sơ, giữa CAP và Epic, rồi giữa các Epic cùng cha. Kiểm đủ phạm vi trong C06 và metadata. Chỉ chuyển phần thực sự dùng chung lên C05. Giữ trách nhiệm của từng bên ở điểm bàn giao.

## Các cặp cần đối chiếu

| Cặp | Nơi định nghĩa và cách sử dụng |
|---|---|
| C01 và C05 | C01 kể nhu cầu, hệ quả với người dùng. C05 quy định điều phải đúng xuyên nghiệp vụ. |
| C02 và C07 | C02 mô tả thành công và cách đánh giá. C07 chứng minh bằng hành trình liên quan nhiều bên. |
| C04, C06 và E01 | CAP xác định ranh giới và phân công. E01 nêu mục tiêu cụ thể cùng giới hạn của một lần sử dụng. |
| C05 và E04–E07 | Dẫn mô hình chung. Epic định nghĩa phần riêng về chuyển trạng thái, logic, dữ liệu và quyền. |
| C07 và E14 | CAP kiểm các bên cùng nhận đúng kết quả. Epic giữ mẫu dữ liệu, trường và kết quả có thể quan sát. |
| C08 và E16 | Quyết định chung ở C08. E16 chỉ ra ảnh hưởng tại Epic và phần còn phải chốt riêng. |
| Flow, BR và bảng quyết định | Flow giữ hành động, lúc kiểm, nhánh và đích. BR giữ điều kiện và hệ quả. Bảng quyết định giữ tổ hợp, ưu tiên và đích từng trường hợp. |
| Flow và E06–E09 | Flow cho biết lúc nhập, xem hay gửi. Dẫn ma trận trường, quyền, tương tác hoặc hợp đồng tại nơi cần dùng. |
| Flow, E10 và E14 | Nhánh chỉ điểm lỗi. E10 phân biệt ảnh hưởng và bằng chứng phục hồi. E14 mô phỏng lỗi và kiểm kết quả. |
| OUT và AC | OUT cho biết cuối cùng người dùng làm được gì và dữ liệu nào được bảo toàn. AC chỉ rõ cách chứng minh. |
| BR và AC | Giữ kết quả mong đợi trong AC khi cần để phân biệt đúng sai. Dẫn công thức gốc và dùng số liệu đối chứng độc lập. |
| E11–E13 và các Epic khác | Ghi ngưỡng, vận hành, giải pháp và trách nhiệm tại nơi phụ trách. Bên nhận dẫn đến giao điểm và kiểm đầu ra. |
| E15 và E16 | Khi chia đợt, E15 dẫn phạm vi hành vi từng đợt. E16 giữ quyết định và căn cứ áp dụng theo revision. |

## Review và bảo toàn

Dùng từng cặp liên quan kể cả khi máy không báo. Với mỗi phát hiện, nêu hai vị trí, phần giống hoặc mâu thuẫn, nguồn và nơi định nghĩa, quyết định giữ, dẫn chiếu, viết lại hay chờ xác nhận. Không tự coi AC là nguồn phê duyệt BR. Nếu dẫn qua lại, kiểm có nơi định nghĩa độc lập. Không buộc thêm nhãn hay bảng vào spec.

Thử đổi một quy định. Phân biệt các nơi phải sửa cùng định nghĩa với các nơi cần đổi hành vi hay phép kiểm vì hệ quả thay đổi. Khi có hai nguồn mâu thuẫn, báo cả hai và để người có thẩm quyền quyết định.

Trước khi sửa, lưu mốc so sánh gồm cả thay đổi chưa commit. Sau khi sửa, truy từng ý bị bỏ về đoạn thay thế. So lại nhu cầu, actor và quyền, điều kiện, ngoại lệ, nguồn, đơn vị và công thức, trạng thái trước/sau, lỗi và phục hồi, kết quả kiểm, câu hỏi mở, ID và liên kết. Mở đích dẫn chiếu để xác minh ý còn đủ. Nếu mất ý, khôi phục hoặc ghi rõ thay đổi được duyệt. Chạy lại context, lint và so ứng viên. Báo phạm vi đã rà và phần chưa kiểm. Số từ hay số cảnh báo giảm không chứng minh đạt.

## Domain Knowledge

Tra [quy ước Domain](domain-knowledge.md) trước khi định nghĩa hoặc dùng lại thuật ngữ. Mỗi concept có một nơi định nghĩa trong ngữ cảnh. Chỉ bên sử dụng dẫn đến concept.

## Tổng hợp đa góc nhìn

Mỗi quy định có một nơi sở hữu nhưng có thể được kết xuất thành góc nhìn `decision`, `spec`, `compiled` hoặc `change` theo [cơ chế đa góc nhìn](decision-driven-review.md#3-bốn-góc-nhìn-đọc-và-review-sinh-từ-một-nguồn-duy-nhất).
