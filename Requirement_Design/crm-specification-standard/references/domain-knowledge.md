# Domain Knowledge · Kiến thức nghiệp vụ dùng chung

ID: CRM-DOMAIN · CRM Workflow Kit 4.5.1 · 20/12/2026

## Chọn nơi sở hữu trước khi viết

Phân loại từng phát biểu, kể cả khi một yêu cầu chứa nhiều loại thay đổi. Hỏi điều gì thay đổi nếu giữ nguyên ý nghĩa nghiệp vụ và chỉ đổi cách thực hiện chức năng.

| Nơi sở hữu | Nội dung | Ví dụ |
|---|---|---|
| Domain | Định nghĩa, bí danh, định danh, thuộc tính có nghĩa, quan hệ, trạng thái, vòng đời, bất biến, nguồn và hiệu lực | Active mô tả điều gì về khách hàng? |
| Capability | Mục tiêu, phạm vi và chính sách áp dụng xuyên chức năng | Những nghiệp vụ nào yêu cầu khách hàng Active? |
| Epic | Luồng, quyền, lúc kiểm, validation, ngoại lệ, phản hồi và nghiệm thu của một mục tiêu | Nếu trạng thái đổi trước khi lưu thì người dùng nhận kết quả gì? |
| Solution | Lựa chọn thực hiện như giao dịch, API, lưu trữ và cơ chế gửi lại | Làm sao tránh ghi trùng khi mất phản hồi? |

Một bất biến phải đúng với mọi trường hợp trong phạm vi đã định và có căn cứ. Phép tính tạo nghĩa cho một đại lượng có thể ở Domain. Tham số vận hành, ngoại lệ theo vai trò và cách làm tròn riêng của chức năng ở đặc tả tương ứng. Chỉ dùng mã, ví dụ hoặc nguồn ngoài khi giúp phân biệt nghĩa. Tên trường, màn hình hay hành vi của một Epic riêng lẻ chưa đủ để suy ra bất biến.

**Khi refine**, nếu chỉ thay cách thực hiện, giữ nguyên Domain. Nếu thay nghĩa, vòng đời, quan hệ hoặc chủ dữ liệu, xác minh nguồn và tra tác động trước khi sửa. Với yêu cầu hỗn hợp, tách từng phần về nơi sở hữu, giữ nguyên điều kiện và ngoại lệ khi di chuyển. Khi chỉ được giao review hoặc phát hiện nội dung cần sửa ngoài phạm vi, nêu vị trí và đề xuất trong kết quả review. Không xóa quy tắc duy nhất để làm ngắn Domain. Giữ điểm chưa xác nhận ở đúng nơi và không tự chốt.

## Chọn một trong năm mẫu theo mục đích

- [Domain Map](../assets/templates/domain-map.md) cho ranh giới, chủ quyết định và quan hệ cung cấp thông tin.
- [Domain Concept](../assets/templates/domain-object.md) cho đối tượng hoặc quan hệ có nghĩa độc lập. Trạng thái nằm trong đối tượng.
- [Domain Policy](../assets/templates/domain-policy.md) cho nguyên tắc ổn định có ngôn ngữ riêng. Chính sách áp dụng cho nhiều chức năng thuộc Capability.
- [Shared Concept](../assets/templates/shared-concept.md) cho thuật ngữ cùng nghĩa xuyên miền. Không ép vòng đời.
- [Shared Data](../assets/templates/shared-data.md) cho nguồn, trách nhiệm quản lý, bên sử dụng và hiệu lực.

Mẫu gợi ý câu hỏi và độ sâu. Chỉ giữ mục có ích, tránh tạo file theo số lượng mẫu.

## Tìm đúng phạm vi

Dưới spec_root, dùng thư mục project trong artifact_paths rồi đến `01-domain/`. Nếu đã có, đọc bản đồ và các locator trong project.domain.references phù hợp mục tiêu. Khi tạo mới theo yêu cầu, kiểm nguồn, khác biệt ngữ nghĩa, giả định và bên có quyền xác nhận. Việc cài kit không tạo nội dung dự án. Không ép mọi dự án có cùng danh sách miền.

- README.md là mục lục. domain-map.md nêu trách nhiệm, ranh giới và luồng trao đổi theo hướng cung cấp thông tin. Tách đề xuất khỏi hiện trạng.
- Mỗi Bounded Context có thư mục riêng. Glossary nằm ngay trong từng file khái niệm độc lập. Thuộc tính, vai trò, enum và trạng thái nằm dưới đối tượng mang chúng. Tách file khi có trách nhiệm hoặc vòng đời riêng.
- 00-shared/ giữ nghĩa chung và shared-data.md về định danh, nguồn, người được ghi, hiệu lực, dữ liệu hiện hành hoặc lịch sử. Phân biệt danh mục chung, danh mục thuộc miền và nguồn ngoài. Dùng cùng dạng mã không đủ để hợp nhất.

## Viết và rà

Tiêu đề Anh — Việt, dòng Bounded Context, định nghĩa trực tiếp và ví dụ phân biệt khi hữu ích. Viết tiếng Việt tự nhiên, giữ mã chính thức. Đối tượng có thể có định danh, thuộc tính nhóm theo nghĩa, vòng đời, chiều đặc thù và quan hệ. Chính sách trình bày khái niệm, phạm vi, nguyên tắc và kết quả. Không bắt đủ mục. Chỉ vẽ chuyển trạng thái có căn cứ. Khi cần, dùng anchor tường minh dạng `<a id="customer-lifecycle"></a>` độc lập với số mục.

Domain giữ nghĩa ổn định. Đặt nguyên tắc dùng chung ở đúng nơi sở hữu, CAP C05 hoặc quyết định hiện hành. Epic giữ luồng, tham số thay đổi, kiểm tra khi ghi, ngoại lệ, quyền, tích hợp và ca nghiệm thu. Khi chưa rõ, bảo toàn giới hạn và câu hỏi ở C08/E16 hoặc hồ sơ quản lý phù hợp. Không chuyển giả định thành quy tắc hay duy trì backlog thứ hai.

## Liên kết và bảo trì

CAP/Epic liên kết Markdown tương đối trực tiếp tới file hoặc anchor cần dùng bên cạnh nội dung liên quan. Ví dụ từ thư mục Epic dùng `../00-project/01-domain/01-customer-relationship/customer.md#customer-lifecycle`. Domain dẫn tới khái niệm liên quan hoặc căn cứ quyết định, giả định và ràng buộc khi cần. Không giữ mã, đường dẫn, danh sách nơi dùng hay pin CAP/Epic. Không tạo thêm ID hoặc thay thế trace và pin bằng chứng đã có.

Khi đổi nghĩa, tra ngược theo tên file không có .md hoặc đường dẫn trong Domain với context --purpose impact --focus. Kiểm thêm từ đồng nghĩa và nơi chưa có link. Đối chiếu quyền, vòng đời, dữ liệu, hành vi và ví dụ trước khi sửa. Giữ anchor khi đổi tên mục. Sau sửa chạy lint và kiểm target thực tế. Thêm consumer không đòi cập nhật Domain nếu định nghĩa không đổi.

## Quy trình thực hiện

1. **Khám phá.** Khi được giao tạo hoặc chuẩn hóa, dùng crm-setup-project cho phạm vi Project rồi chọn workflow cho consumer được giao. Kiểm spec_root, layout, nguồn và quyền ghi. Nếu chưa có inventory, bắt đầu từ mục tiêu, thuật ngữ trong nguồn, CAP và Epic hiện có. Không nạp toàn bộ Domain khi chỉ cần một concept.
2. **Vẽ ranh giới.** Lập danh sách tác nhân, lệnh, kết quả, quy tắc và ngoại lệ. Gom theo người quyết định, ngôn ngữ, vòng đời, yêu cầu nhất quán và khả năng thay đổi độc lập. Thử một phản ví dụ cho mỗi giao điểm. Không suy một Capability thành một service. Ghi quan hệ giữa các miền, hệ thống ngoài và điều chưa xác nhận.
3. **Chọn nơi viết.** Khái niệm trùng nghĩa thì dùng lại. Trùng tên nhưng khác nghĩa thì định nghĩa theo ngữ cảnh. Thuộc tính hoặc enum riêng ở trong đối tượng. Nguồn dùng chung vào Shared Data. Điều kiện hành động giữ tại quy tắc sở hữu. Chọn [mẫu đối tượng](../assets/templates/domain-object.md) hoặc [mẫu chính sách](../assets/templates/domain-policy.md) khi cần file mới.
4. **Soạn từ nguồn.** Đặt tên file kebab-case theo thuật ngữ chuẩn. README dẫn file có thật. Chọn riêng mẫu Domain Map và Shared Data khi cần. Bản đồ ghi miền, mục tiêu, trách nhiệm và thông tin trao đổi. Shared Data dùng các cột dữ liệu, nguồn chuẩn, quyền ghi, thời điểm và phạm vi hiệu lực. Tách danh mục khỏi giá trị trên hồ sơ. Chỉ rõ trường hợp lấy mới hay giữ lịch sử nếu có căn cứ.
5. **Sử dụng.** Đọc định nghĩa trước khi viết CAP C04/C05 hoặc Epic E03–E09. Dẫn bằng thuật ngữ tự nhiên ngay tại đoạn dùng. Quy tắc riêng vẫn nêu thời điểm, actor, dữ liệu cần giữ, hành vi từ chối và kết quả. E14 giữ ví dụ phân biệt đúng sai. Khi viết mới chưa có link, tra inventory và alias. Khi chỉ được giao sửa Epic, nêu nhu cầu sửa ngoài phạm vi thay vì tự di chuyển hàng loạt.
6. **Rà và bàn giao.** Kiểm trong file, giữa các concept, giữa Domain và từng hành vi chịu ảnh hưởng. Kiểm cả giao điểm thất bại, thay đổi đồng thời, lịch sử và ngoại lệ. Khi có mâu thuẫn, nêu hai locator và người cần phân xử. Chỉ ghi một lần tại nơi sở hữu câu hỏi. Tách kiểm cấu trúc, review nghiệp vụ và phê duyệt.

## Tám câu hỏi review Domain

1. Người đọc có hiểu đúng định nghĩa và miền sở hữu không?
2. Thuật ngữ chuẩn, bí danh và cách sử dụng có nhất quán không?
3. Trạng thái, thuộc tính và quan hệ có gắn với đúng đối tượng không?
4. Có nhiều nơi duy trì cùng một định nghĩa hay quy tắc không?
5. Có chính sách của Capability, hành vi Epic hoặc chi tiết Solution đặt sai tầng không?
6. Có căn cứ cho từng bất biến, công thức, quyền sở hữu và điểm còn mở không?
7. Nếu đổi cách thực hiện chức năng mà giữ nguyên nghĩa, tài liệu này có phải sửa không?
8. Có phát sinh nghĩa vụ duy trì danh sách CAP/Epic dùng khái niệm ở phía Domain không?

Khi phát hiện vấn đề, nêu vị trí, căn cứ, rủi ro và nơi nên giữ nội dung. Đối chiếu [ví dụ và tình huống hồi quy](domain-examples.md). Đây là đánh giá ngữ nghĩa của người review. Lint kiểm cấu trúc, liên kết và anchor. Không thêm gate theo từ khóa, thay đổi trạng thái kiểm hay tự phê duyệt.

## Rà soát ở ba cấp

Khi review tổng thể, thực hiện đủ ba cấp dưới đây. Với thay đổi hẹp, bắt đầu từ khái niệm được giao rồi lần theo các quan hệ chịu ảnh hưởng. Nêu rõ phần đã kiểm, phần chưa đủ bằng chứng và quyết định cần người có thẩm quyền xác nhận.

| Cấp | Cách kiểm | Kết quả cần báo |
|---|---|---|
| Khái niệm (Concept Review) | Đọc định nghĩa, ví dụ và phản ví dụ. Phân biệt định danh, thuộc tính, quan hệ, trạng thái và nguyên tắc ổn định. | Vị trí thiếu nghĩa, lẫn ngữ cảnh hoặc đi sâu vào hành vi chức năng. |
| Trong miền (Bounded Context Review) | Đối chiếu các khái niệm có chung đối tượng, vai trò hoặc mốc thời gian. Thử cùng một tình huống trên từng tài liệu. | Nghĩa mâu thuẫn, quy tắc bị lặp và nơi nên giữ định nghĩa chính. |
| Xuyên miền (Cross-context Review) | Theo từng chiều trên Domain Map, đối chiếu bên cung cấp, bên dùng và Shared Data. Làm chiều ngược từ concept tới bản đồ để phát hiện quan hệ còn thiếu. Đối chiếu căn cứ và hành vi đang dùng. | Hai vị trí liên quan, ảnh hưởng, mức ưu tiên và cách sửa hoặc điều cần xác nhận. |

### Thuật ngữ theo ngữ cảnh

Cùng tên và cùng nghĩa thì dùng chung định nghĩa. Cùng tên nhưng khác nghĩa thì ghi rõ miền của từng nghĩa. Khác tên nhưng đã xác nhận cùng nghĩa thì chọn tên chuẩn và ghi tên tương đương tại nơi tra cứu nếu cần. Trạng thái và thuộc tính thường nằm trong khái niệm sở hữu. Khi gặp cách phiên âm bất thường, đối chiếu vai trò, chiều trao đổi và nguồn độc lập, hỏi lại khi chưa đủ căn cứ. Không tạo thêm miền hoặc hệ thống chỉ vì tên khác. README có thể dẫn đến từng nghĩa bằng câu hỏi phân biệt.

- **Kiểm chứng code và schema trước khi gộp định danh gần nghĩa:** Khi giao tiếp nghiệp vụ dùng chung một từ cho nhiều mã hoặc thực thể (chẳng hạn gọi chung là "mã dự án"), phải đối chiếu schema DB, trạng thái vòng đời và payload tích hợp trước khi gộp thành `A / B`. Nếu hai định danh khác thời điểm xuất hiện hoặc khác phạm vi hệ thống nhận (ví dụ hồ sơ `Project Code (PC)`, khóa nội bộ `Project Code Key` có từ `Draft` không gửi ERP, và mã `MVV` dùng đối soát vận hành/hạch toán), bắt buộc tách thành các mục định danh riêng.
- **Tập trung danh mục vai trò chuẩn:** Định nghĩa tập trung toàn bộ vai trò phân quyền hệ thống (`System Role`) và vị trí quan hệ trên từng hồ sơ (`Record Role`) tại một tài liệu dùng chung (`00-shared/identity-access.md#roles`). Các nhãn gọi gộp của quy trình cũ (như `TC-KT`) hoặc mã quyền kỹ thuật (`CRM_*`) chỉ ghi chú một lần để đối chiếu lịch sử/phân quyền, không dùng làm tên vai trò nghiệp vụ rải rác trong thân bài.

### Năm câu hỏi về dữ liệu

Với mỗi dữ liệu xuyên miền, xác định nguồn cung cấp, bên quyết định ý nghĩa và giá trị chuẩn, bên có quyền sửa trên từng hồ sơ, bên sử dụng và mốc hiệu lực. Nguồn gợi ý ban đầu có thể khác nơi quản lý giá trị sau đó. Phân biệt giá trị hiện hành (`Current Value`), giá trị chốt tại mốc sự kiện (`Snapshot`) và giá trị theo kỳ hiệu lực (`Effective-dated`). Thử đổi nguồn sau khi hồ sơ được tạo rồi đọc lại kỳ cũ. Ghi điều chưa rõ nếu nguồn chưa xác định cách xử lý. Không suy ra cách lưu trữ.

### Ảnh hưởng của vòng đời

Phân biệt trạng thái, nguyên nhân, sự kiện, điều kiện, mốc thời gian và kết quả. Với mỗi thay đổi, hỏi miền nào quyết định, miền nào nhận dữ kiện và hồ sơ nào có thể giữ nguyên. Thử hai nguyên nhân dẫn tới cùng trạng thái. Chỉ ghi ảnh hưởng đã có căn cứ. Giữ điều kiện thao tác, ma trận quyền và nhánh lỗi tại CAP hoặc Epic.

### Kiểm soát chi phí duy trì

Trước khi thêm file, hỏi **khái niệm có ý nghĩa độc lập và cần tra cứu riêng hay có thể giải thích đầy đủ trong concept hiện tại?** Chọn một nơi định nghĩa cho mỗi nghĩa và một nơi ghi đầy đủ cho mỗi câu hỏi. Các nơi khác chỉ nêu tác động tại chỗ và dẫn tới đó. README điều hướng, Domain Map nêu trách nhiệm và quan hệ, Shared Data nêu nguồn, quyền ghi và hiệu lực. Thêm nơi dùng mà nghĩa không đổi thì chỉ sửa tài liệu sử dụng. Không tạo thêm danh sách truy vết hoặc sổ câu hỏi song song.

### Đọc kết quả lint

Liên kết hỏng, anchor bị xóa hoặc không ổn định là lỗi. Cảnh báo gồm thiếu đường dẫn từ README, file không được tài liệu Domain khác dẫn tới, dấu mẫu chưa thay và tham chiếu ngược. Kiểm tra từng cảnh báo theo ngữ cảnh. Lint chỉ xét liên kết Markdown trực tiếp và một số dấu mẫu rõ ràng ngoài khối mã. Không suy ra đúng nghĩa, quyền sở hữu hay phê duyệt từ kết quả lint.
