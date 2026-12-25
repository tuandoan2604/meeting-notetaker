# Nhật ký thay đổi

Các thay đổi đáng chú ý của Meeting Notetaker. Định dạng theo [Keep a Changelog](https://keepachangelog.com/vi/1.1.0/), số phiên bản theo [Semantic Versioning](https://semver.org/lang/vi/).

## [0.3.2] - 2026-12-25

### Thêm

- Hộp thoại thông báo bản mới tự mở một lần mỗi phiên làm việc, hiển thị số phiên bản, ngày phát hành, danh sách "Có gì mới", liên kết ghi chú phát hành đầy đủ trên GitHub và ba lựa chọn: "Tải về", "Nhắc tôi sau" và "Bỏ qua bản này" (chỉ ẩn phiên bản đó, bản mới hơn vẫn được thông báo).
- Thông báo hệ thống macOS hiện một lần cho mỗi bản phát hành khi ứng dụng chạy nền hoặc đã đóng cửa sổ (macOS hỏi quyền thông báo ở lần đầu có bản mới; nhấn vào thông báo để mở hộp thoại), kèm mục "Đã có bản x.y.z…" ("Version x.y.z Available…") trong trình đơn biểu tượng trên thanh menu.
- Hiển thị cố định số phiên bản hiện tại ở cuối thanh bên (ví dụ `v0.3.2`, kèm chấm báo khi có bản mới) và dạng huy hiệu trong mục Cài đặt › Giới thiệu.
- Biểu mẫu báo lỗi và đề xuất tính năng trên kho GitHub; liên kết "Report a bug" trong ứng dụng mở thẳng biểu mẫu báo lỗi.

### Thay đổi

- Ứng dụng tự kiểm tra bản mới mỗi giờ khi đang mở (máy chủ vẫn chỉ tải tệp phiên bản tĩnh nhỏ tối đa 6 giờ một lần, không gửi thông tin nào về bạn hay ghi chú và có thể tắt trong Cài đặt › Giới thiệu); kiểm tra thủ công trong Cài đặt › Giới thiệu luôn hiện kết quả, và ứng dụng vẫn không tự cài đặt: chọn "Tải về" mở tệp `.dmg` trên trình duyệt để bạn kéo vào Applications và chọn Replace (ghi chú và cài đặt được giữ nguyên).
- Mục Cài đặt › Giới thiệu đổi sang lưới liên kết tiếng Anh có biểu tượng gồm: GitHub repository, Report a bug, Request a feature, Release notes, MIT License và Third-party notices.

## [0.3.1] - 2026-12-25

### Thay đổi

- Đổi mô hình chép lời sang `assemblyai-stt-3-7` → `universal-2`: bản ghi tiếng Việt nay dùng `assemblyai-stt-3-7` thay cho `universal-2`, ngôn ngữ chưa được hỗ trợ vẫn tự chuyển sang `universal-2`, và mỗi bản chép lời lưu lại tên mô hình đã dùng.
- Danh sách "Từ vựng riêng" trong Cài đặt nay có tác dụng với bản ghi tiếng Việt (trước đây không áp dụng khi dùng `universal-2`); ứng dụng vẫn lọc bỏ từ đệm (ờ, à, ừm) như trước.
- Tự động chuyển sang `assemblyai-stt-3-7` nếu tệp cài đặt vẫn ghi `universal-3-pro` hoặc `universal-3-5-pro` (AssemblyAI ngừng cung cấp hai mô hình này lần lượt vào 01/02/2027 và 01/03/2027).
- Giá niêm yết của AssemblyAI: `assemblyai-stt-3-7` là 0,21 USD/giờ âm thanh, so với 0,15 USD/giờ của `universal-2`.

## [0.3.0] - 2026-12-25

### Thêm

- Sửa từng câu trực tiếp trong bản chép lời (Enter để lưu, Esc để hủy) trong lúc âm thanh vẫn phát.
- Thay thế từ bị nghe nhầm trên cả buổi bằng "Thay tất cả", cập nhật bản chép lời, tóm tắt, mục "Việc cần làm", tệp `.md` và tìm kiếm mà không gọi lại AI.
- Đổi tên người nói ngay tại chỗ trong bản chép lời hoặc mục "Người nói", đồng bộ sang tóm tắt và người phụ trách trong "Việc cần làm".
- Mục "Từ vựng riêng" trong Cài đặt (tối đa 120 mục, mỗi mục tối đa 6 từ) để gửi kèm ở các lần chép lời sau; từ sửa bằng "Thay tất cả" được thêm tự động.
- Tùy chọn "Gộp thành một buổi" khi nhập từ 2 tệp âm thanh hoặc video trở lên, hỗ trợ sắp xếp thứ tự, đặt tên buổi và chép lời chung một lần (chỉ lấy âm thanh).
- Thông báo phiên bản mới ở thanh bên ("Đã có bản x.y.z"), kiểm tra thủ công tại Cài đặt › Giới thiệu › "Kiểm tra bản mới" hoặc trình đơn ứng dụng ("Kiểm tra bản cập nhật…"), kèm công tắc "Tự kiểm tra bản mới".
- Phát hành mã nguồn mở theo giấy phép MIT và thêm mục Cài đặt › Giới thiệu với số phiên bản, liên kết mã nguồn, giấy phép, phần mềm bên thứ ba và báo lỗi.

### Sửa

- Lỗi phát sinh khi rời khỏi ghi chú trong lúc âm thanh đang phát.

## [0.2.0] - 2026-12-23

### Thêm

- Nhập PDF và ảnh chụp: kéo thả PDF (tối đa 300 trang) hoặc ảnh JPG, PNG, HEIC, WebP, TIFF. Nhiều ảnh thả cùng lúc thành một ghi chú.
- AI đọc được biểu đồ, hình vẽ trong slide, không chỉ phần chữ.
- Chụp slide khi họp online: công tắc mới ở trang Ghi cuộc họp, mặc định tắt.
- Tag và bộ lọc theo loại nội dung trong Thư viện, thêm loại Seminar và Tài liệu.

### Sửa

- Tóm tắt dùng slide của cả buổi; trước đây buổi nhiều slide chỉ lấy phần đầu.
- Vẫn bắt được slide khi giảng viên đi lại phía trước.

[0.3.2]: https://github.com/tuandoan2604/meeting-notetaker/releases/tag/v0.3.2
[0.3.1]: https://github.com/tuandoan2604/meeting-notetaker/releases/tag/v0.3.1
[0.3.0]: https://github.com/tuandoan2604/meeting-notetaker/releases/tag/v0.3.0
[0.2.0]: https://github.com/tuandoan2604/meeting-notetaker/releases/tag/v0.2.0
