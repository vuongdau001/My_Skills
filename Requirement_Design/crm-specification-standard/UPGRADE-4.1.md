# Nâng cấp lên 4.1

Dùng Python 3.11+ và chạy từ source 4.1 tách khỏi bản cài. Xác nhận nguồn, snapshot và thư mục dự án. Giữ bản gốc của config, chỉ dẫn dự án, spec và bộ cài cũ ở ngoài đường dẫn khám phá skill. Kiểm tra thay đổi chưa commit. Ghi lại verdict và pin hiện tại trước khi nâng cấp.

```sh
python3 scripts/upgrade_41.py --repo "$REPO"
python3 scripts/upgrade_41.py --repo "$REPO" --apply
python3 scripts/kit.py update --repo "$REPO" --source .
python3 scripts/kit.py update --repo "$REPO" --source . --apply
python3 scripts/kit.py doctor --repo "$REPO" --agent antigravity
python3 scripts/kit.py lint --repo "$REPO" --workstream p3 --gate draft
```

Đặt REPO trỏ tới thư mục dự án và thay workstream, agent, đường dẫn cài theo môi trường. Xem kết quả từng lệnh trước khi dùng --apply. Chạy bản xem trước trên bản sao trước. Nếu config cũ có delivery_mode, nâng config trước khi chạy CLI 4.1. Khi cài cá nhân, dùng gói đã kiểm chứng và giữ backup ngoài skills. Tải lại phiên để nhận chỉ dẫn mới.

Công cụ quét các workstream. Thư mục stories, tasks, 03-stories và 04-tasks có nội dung khác marker chuẩn hoặc hồ sơ, ID và liên kết cũ được nhận diện trong spec sẽ chặn ghi. Rà cả nguồn ngoài spec, đường dẫn tùy chỉnh và pin trong hệ thống khác. Chuyển yêu cầu, AC, BR và evidence cần giữ sang Epic hoặc solution theo thẩm quyền. Không xóa lịch sử để vượt kiểm tra. Xử lý từng blocker trước khi chạy lại. Công cụ chỉ bỏ cấu hình cũ và thư mục rỗng hoặc có marker chuẩn. Cập nhật README, router và văn bản hiện hành riêng theo phạm vi đã giao.

E15 mô tả phạm vi từng đợt. Khi giao một lần, có thể bỏ heading. Trong assessment đầy đủ, N/A vẫn cần lý do và xác nhận. Tạo lại assessment bằng chính sách crm-definition-v3 và kiểm chứng lại bằng chứng. Không đổi nhãn assessment cũ để kế thừa điểm. Giữ nguyên ID, đường dẫn prototype, nguồn và lịch sử quyết định. Các liên kết tới Story/Task thật cần chuyển đổi có kiểm soát.

## Khôi phục

Dừng sử dụng phiên đã nạp bản mới. So sánh các thay đổi phát sinh sau khi nâng cấp. Khôi phục bản cài cùng receipt từ backup được lệnh update trả về, khôi phục config, marker và chỉ dẫn từ bản lưu trước khi nâng cấp. Giữ các thay đổi của người dùng phát sinh sau đó. Chạy lại doctor, context và lint bằng phiên bản cũ. Không reset cả kho.
