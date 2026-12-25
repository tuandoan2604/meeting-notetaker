# Meeting Notetaker

[![CI](https://github.com/tuandoan2604/meeting-notetaker/actions/workflows/ci.yml/badge.svg)](https://github.com/tuandoan2604/meeting-notetaker/actions/workflows/ci.yml)

Trợ lý ghi chú cuộc họp chạy trên máy Mac, dùng **AssemblyAI** để chép lời và tóm tắt.

**English:** Meeting Notetaker is an open-source (MIT) macOS app that records meetings, transcribes and summarizes them with AssemblyAI using your own API key, and writes Markdown notes directly to your disk. Its interface runs as a local web page served on `127.0.0.1` inside the app. The documentation below is in Vietnamese.

Dự án mã nguồn mở · [Tải bản ứng dụng (DMG)](https://notetaker.trustsoft.stream/Meeting-Notetaker-0.3.3.dmg) · [Các bản phát hành](https://github.com/tuandoan2604/meeting-notetaker/releases) · [Giấy phép MIT](LICENSE) · [Nhật ký thay đổi](CHANGELOG.md)

- **Ghi cuộc họp** Google Meet, Microsoft Teams, Zoom hoặc họp trực tiếp ngay trên máy, không cần mời bot vào phòng.
- **Chép lời hàng loạt** video, tệp âm thanh, thư mục trên máy, Google Drive (công khai hoặc riêng tư) và YouTube (video, danh sách phát, kênh, buổi phát trực tiếp).
- **Trích ảnh slide và màn hình** trong video, đọc chữ trên ảnh bằng Apple Vision rồi chèn đúng vị trí trong bản chép lời.
- **Tạo kho kiến thức Markdown** có tóm tắt, quyết định, việc cần làm và trích dẫn, kèm tìm kiếm toàn văn và hỏi đáp có trích nguồn.

```
Nguồn ─► ffmpeg (tách và nén âm thanh) ─► AssemblyAI (chép lời, phân biệt người nói)
      ─► LLM Gateway (tóm tắt, việc cần làm, chủ đề, trích dẫn)
      ─► kb/<bộ-sưu-tập>/*.md + SQLite FTS5 ─► giao diện web: thư viện · tìm kiếm · hỏi đáp
```

## Yêu cầu (chạy từ mã nguồn)

- macOS 15 trở lên
- [`uv`](https://docs.astral.sh/uv/) và `ffmpeg` (`brew install uv ffmpeg`)
- Xcode Command Line Tools (`xcode-select --install`), dùng để biên dịch trình ghi âm và OCR
- Khóa API AssemblyAI ([lấy tại đây](https://www.assemblyai.com/app/api-keys))

## Cài đặt bản ứng dụng (DMG)

Dành cho người dùng, không cần Terminal, Homebrew, Python hay Xcode.

1. Mở tệp `Meeting-Notetaker-<phiên bản>.dmg`, kéo **Meeting Notetaker** vào thư mục **Applications**.
2. Mở ứng dụng từ Launchpad hoặc thư mục **Applications**. Các bản `.dmg` phát hành chính thức đều đã ký Developer ID và được Apple chứng thực (notarize), nên mở được bình thường; cách nhấp chuột phải › **Mở** (hoặc **Cài đặt hệ thống › Quyền riêng tư & Bảo mật › Vẫn mở**) chỉ cần khi bạn tự đóng gói từ mã nguồn mà không có chứng chỉ.
3. Vào **Cài đặt** trong ứng dụng, dán khóa API AssemblyAI ([lấy tại đây](https://www.assemblyai.com/app/api-keys)) rồi bấm **Lưu khóa**.
4. Lần đầu ghi cuộc họp, macOS sẽ hỏi quyền **Micro** và **Ghi màn hình & âm thanh hệ thống** cho Meeting Notetaker; hãy cho phép.

Dữ liệu (ghi chú, âm thanh, cơ sở dữ liệu, `config.env`) nằm trong `~/Library/Application Support/Meeting Notetaker`, nhật ký trong `~/Library/Logs/Meeting Notetaker`. Đóng cửa sổ thì ứng dụng vẫn chạy tiếp các mục đang xử lý; thoát hẳn bằng ⌘Q. Bản hiện tại chỉ chạy trên Mac Apple Silicon (M1 trở lên).

## Cập nhật ứng dụng

Khi có phiên bản mới, ứng dụng tự mở hộp thoại thông báo một lần mỗi phiên làm việc với danh sách thay đổi và ba lựa chọn **Tải về**, **Nhắc tôi sau** và **Bỏ qua bản này**. Nếu ứng dụng đang chạy nền hoặc đã đóng cửa sổ, macOS hiện một thông báo hệ thống (nhấn vào để mở hộp thoại), đồng thời trình đơn biểu tượng trên thanh menu thêm mục **Đã có bản x.y.z…** (**Version x.y.z Available…**). Số phiên bản hiện tại luôn hiển thị ở cuối thanh bên kèm chấm báo khi có bản mới. Bạn cũng có thể kiểm tra thủ công trong **Cài đặt › Giới thiệu › Kiểm tra bản mới**, hoặc từ trình đơn ứng dụng (**Kiểm tra bản cập nhật…**).

Để cập nhật: tải tệp `.dmg` mới, mở tệp, kéo **Meeting Notetaker** vào thư mục **Applications** và chọn **Replace**. Ứng dụng không tự cài đặt. Ghi chú, bản chép lời và cài đặt đều được giữ nguyên vì dữ liệu nằm tại `~/Library/Application Support/Meeting Notetaker`, bên ngoài bản ứng dụng.

Về quyền riêng tư: khi ứng dụng đang mở, việc kiểm tra chỉ tải một tệp tĩnh nhỏ (`https://notetaker.trustsoft.stream/latest.json`) tối đa 6 giờ một lần và không gửi dữ liệu nào về người dùng hay ghi chú. Có thể tắt trong **Cài đặt › Giới thiệu › Tự kiểm tra bản mới**. Khi chạy từ mã nguồn, biến môi trường `UPDATE_URL` đổi địa chỉ kiểm tra; để trống sẽ tắt việc kiểm tra.

## Cài đặt từ mã nguồn

Trước tiên, bạn tải mã nguồn về máy:

```bash
git clone https://github.com/tuandoan2604/meeting-notetaker.git
cd meeting-notetaker
./run.sh          # lần đầu: tạo môi trường, cài thư viện, tạo tệp .env
```

Mở tệp `.env`, điền `ASSEMBLYAI_API_KEY=...` (hoặc nhập khóa trong trang Cài đặt), rồi chạy lại `./run.sh`. Giao diện web sẽ mở tại http://127.0.0.1:8765. Bạn cũng có thể nhấp đúp vào tệp `AI Notetaker.command`.

## Ghi cuộc họp

1. Vào mục **Ghi cuộc họp**, chọn **Họp qua Meet / Teams / Zoom** hoặc **Họp gặp mặt tại phòng**, rồi nhấn **Bắt đầu ghi ngay**. Không cần điền gì thêm.
2. Họp như bình thường. Với họp trực tuyến, ứng dụng ghi riêng **âm thanh máy** (người khác) và **micro** (bạn), không cần cài BlackHole hay driver âm thanh ảo.
3. Nhấn **Dừng & tạo ghi chú** khi kết thúc. Vài phút sau sẽ có bản chép lời và tóm tắt.

Dùng dòng lệnh: `./run.sh record -t "Họp kinh doanh tuần 51"` (nhấn Ctrl+C để dừng).

> Lần đầu, macOS sẽ hỏi quyền **Ghi màn hình và âm thanh hệ thống** và **Micro** cho Terminal. Cấp quyền xong, hãy thoát hẳn Terminal rồi mở lại.
> Nên đeo tai nghe để tiếng từ loa không lọt vào micro.

> [!IMPORTANT]
> Hãy thông báo cho người tham gia trước khi ghi âm. Nhiều quốc gia và tổ chức yêu cầu sự đồng ý của mọi người trong cuộc họp.

### Chép lời trực tiếp

Khi đang ghi, phần **Chép lời trực tiếp** hiện chữ chạy theo lời nói (AssemblyAI Streaming, hỗ trợ tiếng Việt). Họp trực tuyến được chép riêng hai kênh, nên câu nào của bạn, câu nào của người khác là chắc chắn. Bản chép lời trực tiếp chỉ để theo dõi; ghi chú cuối dùng bản chép lời đầy đủ sau khi dừng ghi. Bật/tắt trong **Cài đặt**.

### Chụp slide khi họp trực tuyến

Bật **Chụp slide trên màn hình** trước khi ghi (mặc định tắt). Ứng dụng quay **toàn bộ màn hình chính** 1 khung/giây, sau buổi họp tách slide như với video rồi xóa bản quay. Hãy đóng cửa sổ riêng tư trước khi ghi, vì ảnh giữ lại sẽ được gửi cho AI đọc.

### Cài đặt tính năng AssemblyAI

Mục **Cài đặt** có công tắc cho: chép lời trực tiếp, gợi ý tên người nói (AssemblyAI Speaker Identification, chỉ làm gợi ý), nhận diện thực thể, che thông tin nhạy cảm (chọn loại cần che) và phân tích cảm xúc (AssemblyAI hiện chỉ hỗ trợ tiếng Anh). Trang này cũng ghi rõ mô hình đang dùng cho chép lời, tóm tắt và hỏi đáp.

### Tên người nói

- Với cuộc họp trực tuyến ghi trên máy, ứng dụng **tự nhận ra giọng của bạn** bằng cách so sánh âm lượng micro với âm thanh máy. Tên hiển thị lấy từ `MY_NAME` trong `.env`, hoặc tên tài khoản macOS nếu để trống.
- Những người còn lại hiển thị là "Người nói A, B…". AI chỉ **gợi ý** tên khi có căn cứ rõ ràng (ví dụ được gọi tên trực tiếp), và bạn cần xác nhận thì tên mới được áp dụng.
- Nhập danh sách **Người tham gia** trong mục **Đổi tên người nói** giúp AI sửa những tên bị nghe sai.

## Nhập video và âm thanh

Vào mục **Nhập video & âm thanh**, chọn nguồn, dán đường dẫn rồi nhấn **Quét**. Ứng dụng liệt kê mọi video và tệp âm thanh tìm được (kể cả trong thư mục con) để bạn chọn, sau đó nhấn **Xử lý**.

| Nguồn | Cách dùng |
|---|---|
| Thư mục trên máy | Nhấn **Thư mục trên máy** để chọn, hoặc dán đường dẫn như `~/Movies/khoa-hoc` |
| Google Drive | Dán liên kết thư mục hoặc tệp. Thư mục riêng tư: xem mục bên dưới |
| YouTube | Dán liên kết video, danh sách phát, kênh hoặc buổi phát trực tiếp |
| Tệp lẻ | Kéo thả vào vùng **Kéo thả tệp vào đây** |
| PDF, ảnh chụp | Kéo thả PDF (tối đa 300 trang) hoặc ảnh (JPG, PNG, HEIC, WebP, TIFF). Nhiều ảnh thả cùng lúc thành một ghi chú |

Dùng dòng lệnh:

```bash
./run.sh ingest ~/Movies/khoa-hoc -c "Khóa học ABC"                      # cả thư mục, gom vào một bộ sưu tập
./run.sh ingest "https://www.youtube.com/@tenkenh/streams" -c "Diễn giả X"  # toàn bộ buổi phát trực tiếp của một kênh
./run.sh ingest "https://youtu.be/..." "https://www.youtube.com/playlist?list=..."
./run.sh resume                                                           # tiếp tục các mục đang dở
```

Ứng dụng xử lý song song `WORKERS` mục (mặc định 4) và tự bỏ qua những mục đã xử lý xong.

### Google Drive riêng tư

Không cần tạo dự án Google Cloud. Khi quét một thư mục riêng tư, ứng dụng hiện biểu mẫu **Kết nối tài khoản Google**:

1. Chọn trình duyệt (Chrome, Safari, Edge, Brave, Firefox) và tài khoản Google có quyền xem thư mục. Với Chrome, Edge, Brave, mỗi hồ sơ trình duyệt hiện kèm email.
2. Nhấn **Kết nối**. Lần đầu, macOS hỏi quyền truy cập Chuỗi khóa (Keychain), ví dụ "Chrome Safe Storage". Hãy chọn **Luôn cho phép**.
3. Ứng dụng quét lại ngay. Bạn có thể **Đổi tài khoản** hoặc **Ngắt kết nối** bất cứ lúc nào trong mục Google Drive.

> [!NOTE]
> Ứng dụng chỉ đọc cookie của `google.com` từ hồ sơ trình duyệt bạn chọn, lưu cục bộ tại `data/google_cookies.txt` (quyền 600) và chỉ dùng để đọc Drive. Không có dữ liệu nào được gửi đi nơi khác. Ngắt kết nối sẽ xóa tệp này.

Video tải từ Drive hoặc YouTube được xóa sau khi xử lý xong (đặt `KEEP_SOURCE_VIDEO=1` nếu muốn giữ lại).

<details>
<summary>Tùy chọn nâng cao: Google Drive API chính thức (OAuth)</summary>

Chỉ cần khi muốn quét toàn bộ Drive bằng `gdrive:all`.

1. Tại https://console.cloud.google.com, tạo dự án mới và bật **Google Drive API**.
2. Cấu hình **OAuth consent screen**: loại **External**, thêm Gmail của bạn vào **Test users**.
3. Tạo **OAuth client ID** loại **Desktop app**, tải tệp JSON về, đổi tên thành `google_credentials.json` và đặt vào thư mục dự án.
4. Chạy:

```bash
./run.sh drive-login     # mở trình duyệt để đăng nhập và cấp quyền chỉ đọc
./run.sh drive-list      # xem trước số video, dung lượng, tổng thời lượng
./run.sh ingest gdrive:all
```

Google sẽ cảnh báo "Google hasn't verified this app" vì ứng dụng do chính bạn tạo; nhấn **Continue**. Ở chế độ Testing, token hết hạn sau 7 ngày; khi đó chạy lại `drive-login`.
</details>

## Ảnh slide và màn hình

Với mọi video, ứng dụng tự động:

1. Chụp ảnh mỗi khi màn hình đổi nội dung (slide mới, chuyển cửa sổ) và phần lớn khung hình đứng yên ít nhất 2 giây; người giảng đi lại phía trước vẫn chụp được.
2. Đọc chữ trên ảnh bằng Apple Vision (chạy trên máy, miễn phí, hỗ trợ tiếng Việt).
3. Bỏ ảnh trùng. Ảnh ít chữ (biểu đồ, hình vẽ) được giữ lại để AI nhìn rồi quyết định. Với slide hiện dần từng dòng, chỉ giữ bản đầy đủ nhất.
4. Dùng AI nhìn ảnh để đặt tiêu đề, mô tả biểu đồ/hình vẽ và sửa lỗi OCR cho từng ảnh; nội dung slide được đưa vào tóm tắt và chỉ mục tìm kiếm.
5. Chèn ảnh vào đúng vị trí trong bản chép lời của tệp Markdown. Ảnh lưu tại `kb/<bộ-sưu-tập>/assets/<tên-ghi-chú>/`.

Tùy chỉnh trong `.env`: `EXTRACT_IMAGES=0` để tắt, `LLM_VISION_MODEL=` (để trống) để chỉ dùng chữ OCR và không gửi ảnh đi, `MAX_FRAMES_PER_HOUR=120`, `YT_MAX_HEIGHT=1080`.

## Tìm kiếm và hỏi đáp

```bash
./run.sh ask "Diễn giả X khuyên gì về quảng cáo Facebook?" -c "Diễn giả X"
./run.sh search "chien luoc gia"     # gõ có dấu hay không dấu đều được
```

Trên giao diện web, mục **Hỏi đáp AI** trả lời kèm nguồn `[1] [2]`. Nhấn vào nguồn để mở bản ghi, hoặc mở YouTube đúng giây được trích.

## Dữ liệu được lưu ở đâu

Mọi dữ liệu đều nằm trên máy của bạn. Khi chạy từ mã nguồn, dữ liệu nằm trong thư mục dự án; còn với bản ứng dụng đã cài, cấu trúc tương tự được lưu trong `~/Library/Application Support/Meeting Notetaker`:

| Thư mục | Nội dung |
|---|---|
| `kb/` | Ghi chú Markdown (mở được bằng Obsidian) và ảnh trích từ video |
| `data/notetaker.sqlite` | SQLite: danh sách bản ghi, tóm tắt, chỉ mục tìm kiếm |
| `data/recordings/` | Âm thanh gốc của các cuộc họp ghi trên máy |
| `data/transcripts/` | Bản chép lời gốc theo từng lượt nói |
| `data/media/` | Âm thanh đã nén dùng để phát lại |

Tệp âm thanh được gửi lên AssemblyAI để chép lời; văn bản và ảnh slide/tài liệu được gửi lên AssemblyAI LLM Gateway để đọc và tóm tắt.

Ảnh trích từ video chỉ lưu một bản trong `kb/`. Video tải từ Drive/YouTube tự xóa sau khi xử lý xong.

### Lưu lên Google Drive cho nhẹ máy

1. Cài [Google Drive cho máy tính](https://www.google.com/drive/download/), chọn chế độ **Truyền trực tuyến tệp** (Stream files). Ở chế độ này tệp nằm trên đám mây, máy chỉ giữ bộ nhớ đệm nhỏ.
2. Chuyển kho kiến thức và âm thanh vào Drive (ứng dụng tự cập nhật đường dẫn và `.env`):

```bash
./run.sh move-storage "~/Library/CloudStorage/GoogleDrive-<email>/My Drive/Notetaker"
```

3. Khởi động lại ứng dụng. Từ đó mọi ghi chú, ảnh và âm thanh mới được lưu thẳng vào Drive.

## Bảo mật và quyền riêng tư

- **Máy chủ cục bộ:** Giao diện web chỉ chạy trên `127.0.0.1` và chỉ nhận yêu cầu gửi tới `127.0.0.1` hoặc `localhost` từ chính giao diện ứng dụng, chặn yêu cầu từ các trang web khác đang mở trên trình duyệt.
- **Dữ liệu rời khỏi máy:** Chỉ âm thanh được gửi lên AssemblyAI để chép lời, văn bản và ảnh slide được gửi lên AssemblyAI LLM Gateway để tóm tắt bằng khóa API của bạn, và ứng dụng tải một tệp phiên bản tĩnh nhỏ để kiểm tra cập nhật. Dự án không vận hành máy chủ riêng và không thu thập dữ liệu sử dụng (telemetry).
- **Khóa API:** Khóa AssemblyAI được lưu cục bộ trong `config.env` (bản ứng dụng) hoặc `.env` (chạy từ mã nguồn), chỉ tài khoản người dùng hiện tại trên máy mới đọc được.
- **Phiên Google Drive:** Cookie phiên Google chỉ lưu cục bộ trên máy với quyền truy cập hạn chế và chỉ dùng để đọc Drive.
- **Truy cập từ mạng nội bộ (tùy chọn nâng cao):** Nếu bạn chủ động chạy từ mã nguồn trên địa chỉ khác (`HOST=0.0.0.0`) và mở bằng IP mạng LAN hoặc tên miền riêng, hãy khai báo thêm biến `ALLOWED_HOSTS` (danh sách tên máy chủ cách nhau bằng dấu phẩy). Bản ứng dụng không cần thiết lập này.
- **Báo cáo lỗ hổng:** Nếu bạn phát hiện vấn đề bảo mật, vui lòng gửi báo cáo riêng theo hướng dẫn trong [`SECURITY.md`](SECURITY.md) thay vì mở issue công khai.

## Cấu hình (`.env`)

| Biến | Ý nghĩa |
|---|---|
| `ASSEMBLYAI_API_KEY` | Khóa API AssemblyAI (bắt buộc, nhập được trong trang Cài đặt) |
| `SPEECH_MODELS` | Mô hình chép lời theo thứ tự ưu tiên |
| `KEYTERMS` | Tên riêng, thuật ngữ hay gặp, giúp nhận dạng chính xác hơn |
| `LLM_MODEL`, `LLM_FAST_MODEL` | Mô hình tóm tắt trên LLM Gateway. Xem danh sách bằng `./run.sh models` |
| `LLM_VISION_MODEL` | Mô hình nhìn ảnh slide, biểu đồ (mặc định `gemini-3.8-flash`). Để trống = không gửi ảnh |
| `KB_DIR`, `AUDIO_DIR` | Nơi lưu kho kiến thức và âm thanh phát lại (đổi bằng `./run.sh move-storage`) |
| `MY_NAME` | Tên của bạn trong ghi chú cuộc họp ghi trên máy |
| `WORKERS` | Số mục xử lý song song |
| `NOTE_LANGUAGE` | Ngôn ngữ viết tóm tắt (mặc định Tiếng Việt) |
| `YTDLP_COOKIES_BROWSER` | Ví dụ `chrome`, để tải video YouTube cần đăng nhập |
| `HOST`, `PORT` | Địa chỉ và cổng của giao diện web khi chạy từ mã nguồn (mặc định `127.0.0.1:8765`) |
| `ALLOWED_HOSTS` | Tên máy chủ được phép ngoài `127.0.0.1` và `localhost`, cách nhau bằng dấu phẩy. Chỉ cần khi đặt `HOST=0.0.0.0` và mở bằng IP mạng LAN |

## Cấu trúc mã nguồn

| Tệp | Vai trò |
|---|---|
| `notetaker/aai.py` | AssemblyAI: tải lên, chép lời, LLM Gateway (tự chờ khi bị giới hạn, tự đổi mô hình dự phòng) |
| `notetaker/media.py` | ffmpeg, yt-dlp |
| `notetaker/pipeline.py` | Quét nguồn, hàng đợi xử lý song song, tiếp tục mục dở |
| `notetaker/recap.py` | Tóm tắt bằng LLM (chia nhỏ cho buổi dài), xuất Markdown |
| `notetaker/speakers.py` | Nhận ra giọng chủ máy, gợi ý tên người nói |
| `notetaker/frames.py` + `recorder/ocr.swift` | Trích ảnh khi đổi cảnh, OCR bằng Apple Vision |
| `notetaker/recorder.py` + `recorder/mtrec.swift` | Ghi âm thanh hệ thống và micro bằng ScreenCaptureKit |
| `notetaker/gdrive_public.py` | Google Drive công khai và riêng tư (qua phiên trình duyệt) |
| `notetaker/kb.py` + `db.py` | SQLite FTS5, hỏi đáp có trích nguồn |
| `notetaker/web.py` + `notetaker/static/` | API và giao diện web |

## Phát triển

```bash
uv pip install -p .venv/bin/python -r requirements-dev.txt   # thư viện chỉ dùng cho kiểm thử
uvx ruff check notetaker tests scripts     # kiểm tra mã nguồn
.venv/bin/python tests/test_offline.py     # kiểm thử không cần mạng
.venv/bin/python tests/test_scan.py        # kiểm thử quét nguồn
```

Mọi thay đổi vào nhánh chính (`master`) đều đi qua pull request. Các bước kiểm tra tự động (lint, kiểm tra JavaScript và kiểm thử) phải đạt trước khi chủ kho lưu trữ xem xét và gộp; bước kiểm tra Swift chạy trên macOS và không chặn việc gộp. Bạn có thể chạy trước các bước kiểm tra này trên máy bằng các lệnh đã liệt kê trong mục này.

## Đóng gói

`./scripts/build_app.sh` tạo `dist/Meeting Notetaker.app` và `dist/Meeting-Notetaker-<phiên bản>.dmg` (Apple Silicon, macOS 15+). Cần `.venv` (`./run.sh` tạo), Command Line Tools và mạng ở lần đầu để tải PyInstaller, ffmpeg/ffprobe tĩnh ([Martin Riedl](https://ffmpeg.martin-riedl.de), GPL) và deno (lưu đệm trong `build/vendor`).

| Thành phần | Vai trò |
|---|---|
| `macos/Launcher.swift` | Tệp chạy chính: chọn cổng trống, chạy máy chủ đi kèm, hiện giao diện trong WKWebView, tắt máy chủ khi thoát |
| `macos/notetaker.spec`, `macos/server_entry.py` | PyInstaller: Python + thư viện -> `Contents/MacOS/notetaker-server`, `Contents/Frameworks` |
| `macos/Info.plist`, `scripts/entitlements.plist` | Mã ứng dụng, lời xin quyền micro/ghi màn hình, quyền hardened runtime |
| `macos/make_icon.py` | Vẽ biểu tượng ứng dụng |

Trong bản ứng dụng (`NOTETAKER_BUNDLED=1`), dữ liệu mặc định ở `~/Library/Application Support/Meeting Notetaker`, tệp cấu hình là `config.env` trong đó; ffmpeg, ffprobe, mtrec, ocr, deno lấy trong `Contents/MacOS` thay vì Homebrew hay biên dịch Swift lúc chạy.

Mặc định ký ad-hoc. Khi có chứng chỉ Developer ID:

```bash
xcrun notarytool store-credentials notetaker --apple-id <email> --team-id <TEAMID>   # một lần
SIGN_IDENTITY="Developer ID Application: <Tên> (<TEAMID>)" NOTARY_PROFILE=notetaker ./scripts/build_app.sh
```

Biến khác: `VERSION` (mặc định lấy từ `pyproject.toml`), `INCLUDE_DENO=0` (bỏ deno, nhẹ hơn ~80 MB nhưng tải YouTube có thể lỗi), `SKIP_DMG=1`.

## Phát hành bản mới

1. Tăng `version` trong `pyproject.toml`, sửa liên kết tải ở đầu README và thêm mục mới vào `CHANGELOG.md`, sau đó commit.
2. Đóng gói, ký và notarize (tạo tệp `dist/Meeting-Notetaker-<phiên bản>.dmg`):

   ```bash
   SIGN_IDENTITY="Developer ID Application: <Tên> (<TEAMID>)" NOTARY_PROFILE=notetaker ./scripts/build_app.sh
   ```

3. Tạo tệp manifest `dist/latest.json` (gồm phiên bản, số bản dựng, đường dẫn tải, SHA-256, dung lượng và ghi chú phát hành; phiên bản được đọc từ bản ứng dụng bên trong DMG):

   ```bash
   scripts/make_manifest.py dist/Meeting-Notetaker-<phiên bản>.dmg --notes-vi "…" --notes-en "…"
   ```

4. Tải tệp DMG lên trước, sau đó tải `latest.json` lên bucket Cloudflare R2 `meeting-notetaker` (phục vụ tại `https://notetaker.trustsoft.stream`). Thứ tự tải rất quan trọng vì ứng dụng bắt đầu báo bản cập nhật ngay khi `latest.json` thay đổi.
5. Kiểm tra:

   ```bash
   curl https://notetaker.trustsoft.stream/latest.json
   ```

   Các bản ứng dụng đã cài sẽ hiện thông báo trong vòng 6 giờ, hoặc ngay lập tức khi chọn **Kiểm tra bản mới**.

Các tệp DMG cũ được giữ lại trong bucket để các liên kết trước đó vẫn hoạt động.

## Giấy phép

Mã nguồn phát hành theo giấy phép MIT, Copyright © 2026 Tuannodev; xem [`LICENSE`](LICENSE).

Bản ứng dụng đóng gói kèm FFmpeg/FFprobe (GPL-3.0-or-later, tệp thực thi riêng), Deno (MIT), Python và các thư viện; chi tiết trong [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

Việc chép lời và tóm tắt dùng AssemblyAI bằng khóa API của chính người dùng. Dự án không vận hành máy chủ riêng và không thu thập dữ liệu sử dụng.

Đóng góp và báo lỗi có thể gửi qua [GitHub Issues](https://github.com/tuandoan2604/meeting-notetaker/issues).
