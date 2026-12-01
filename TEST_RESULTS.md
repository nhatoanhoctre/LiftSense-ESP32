# Kết quả kiểm tra trên ESP32 thật

## Xem bằng điện thoại cùng Wi-Fi — 10/11/2026

- Dashboard nhận HTTP trên các giao diện IPv4; Host phải là localhost/loopback hoặc đúng địa chỉ giao diện nhận kết nối. Chỉ chấp nhận máy khách loopback/mạng riêng RFC1918. POST vẫn cần token và Origin trùng Host; Host tùy ý, Origin khác và token sai bị từ chối.
- 19 test Python đạt, gồm 3 test mới cho truy cập LAN và kiểm tra Host/Origin/token. Bản firmware giữ 2.0.3, không nạp lại ESP32 trong lượt này.
- Khởi động lại web và mở `http://172.20.10.2:8765/` bằng Chromium mô phỏng điện thoại 390 px trên máy tính: HTTP/API thành công, camera cập nhật (vision_id=47), ESP32 ready=true qua Wi-Fi, không tràn ngang hay lỗi JavaScript. Tại thời điểm kiểm tra, DFPlayer volume=11, target_volume=11, volume_saved=true; không thay đổi mức người dùng đã chọn. Minh chứng `.local/mobile-access/verification.json`, `mobile-live.png`, `tests.log`.
- Tạo `CHO-PHEP-DIEN-THOAI.cmd` và `tools/allow-phone-access.ps1` để người dùng cho phép Windows Firewall một lần qua UAC: đúng chương trình Python, TCP 8765, giao diện Wi-Fi và LocalSubnet. Đã kiểm tra cú pháp PowerShell và tên tham số tường lửa. Chưa thực thi quy tắc vì phiên hiện tại không có quyền quản trị Windows; chưa kiểm chứng kết nối từ điện thoại thật.

## Nhãn người và lưu âm lượng — 09/11/2026

- ElevatorDemo 2.0.3 đã biên dịch và nạp qua COM4; esptool xác nhận hash flash. Chương trình 1.042.767 byte, RAM tĩnh 61.772 byte. Nhật ký `.local/audio-memory/upload.log`.
- Nhãn khung đổi thành **Người 1 · …%**, **Người 2 · …%** cho cả phát hiện trực tiếp và đối chiếu ảnh in. Phần trăm của khung tham chiếu là điểm YOLOX trên ảnh gốc, được giải thích dưới camera.
- Âm lượng đã áp dụng được lưu trong NVS của ESP32 và khôi phục một lần khi khởi động. Đổi ảnh, phát bài và cảnh báo không gửi lại lệnh đặt âm lượng. Nếu chưa có mức lưu, thiết bị đọc mức thực tế của DFPlayer thay vì ép về 10.
- Trên ESP32 thật, đặt 7/30 rồi thử lần lượt ba bài và các cảnh tự động COUNT 2/5/6: mức thực tế và mức lưu đều là 7, bộ đếm lệnh đặt âm lượng không tăng. Sau reset, thiết bị đọc lại mức 7 trong NVS và khôi phục đúng một lần. Kết thúc đã trả về mức người dùng chọn **30/30**, xác nhận actual=30, target=30, volume_saved=true. Minh chứng `.local/audio-memory/firmware-verification.json`.
- 16 test Python đạt; JavaScript qua kiểm tra cú pháp. Kiểm tra trình duyệt trực tiếp nhận firmware 2.0.3, camera và trạng thái âm lượng đã lưu. Giao diện không tràn từ 320 đến 1.600 px. Bộ dữ liệu mô phỏng riêng kiểm tra nhãn Người 1 · 89%, Người 2 · 72%, giữ mức đang chỉnh và đồng bộ sau xác nhận; không gửi lệnh phần cứng trong kiểm tra giao diện. Kết quả `.local/web-refresh/review/verification.json`.
- Dashboard đã khởi động lại và kết nối ESP32 qua USB với phiên bản 2.0.3. Lượt đọc API bổ sung cuối không được thực hiện do hệ thống duyệt tự động hết hạn mức; không ảnh hưởng các kết quả nạp, UART và trình duyệt đã ghi nhận bên trên.

## Điều khiển đèn và quạt thủ công — 09/11/2026

- ElevatorDemo 2.0.2 đã biên dịch và nạp qua COM4; esptool xác nhận hash. Chương trình 1.041.467 byte, RAM tĩnh 61.764 byte. Nhật ký `.local/manual-control/upload.log`.
- 16 test Python đạt. Thêm kiểm tra lệnh đèn/quạt đúng kiểu boolean, chuyển khỏi tự động, giữ nguyên tải còn lại, lưu cấu hình, trở lại tự động và keepalive không phụ thuộc camera.
- Qua UART trên ESP32 thật, đã lần lượt xác nhận LED ON, FAN ON, LED OFF, FAN OFF. Mỗi lệnh chỉ đổi đầu ra tương ứng. COUNT 0 không ghi đè đèn đang bật thủ công. Không gửi keepalive thì tải tắt sau thời gian hết hạn; AUTO ON cùng số đếm thử 1 rồi 0 vẫn bật/tắt cả hai tải. Đây là kiểm tra logic/GPIO theo telemetry, không đo dòng tải hoặc tốc độ quạt.
- Qua API web thật, đã thử bật/tắt riêng hai tải, giữ đèn bật và quạt tắt hơn 15 giây với keepalive từ máy chủ; ID ảnh AI vẫn tăng. Sau thử đã xác nhận chế độ tự động được khôi phục, manual_active=false và camera tiếp tục chạy.
- Giao diện có hai nút bật/tắt dưới thẻ đèn/quạt, báo chế độ thủ công và cho phép bật lại tự động. Đã kiểm tra trình duyệt từ 320 đến 1.600 px, các nút và trạng thái mất kết nối; điều khiển trong bộ kiểm tra giao diện được mô phỏng để không gửi lệnh thật lần nữa.
- Minh chứng: `.local/manual-control/firmware-verification.json`, `api-verification.json`, `final-verification.json` và `.local/web-refresh/review/verification.json`.

Đây là nhật ký lịch sử của dự án. Sau khi dọn DeviceCheck và SystemCheck, giữ 13 test cho hệ thống thang máy hiện tại; các mốc 33–47 test bên dưới là kết quả ở thời điểm còn bộ kiểm tra cũ. Minh chứng được dẫn trong báo cáo Word vẫn ở `.build/`; mã cũ và nhật ký bổ sung đã lưu trong `.local/archives/` trước khi dọn.

## Kiểm tra sau khi dọn dự án — 08/11/2026

- 13 test hiện tại đạt, gồm ảnh gốc, đối chiếu ảnh in và giao thức TCP; không có test bị bỏ qua.
- Giao diện HTML/CSS/JS, API trạng thái và ảnh demo trả HTTP 200 trong lượt kiểm tra nội bộ không kết nối phần cứng; JavaScript qua kiểm tra cú pháp.
- Mô hình YOLOX-s giữ đúng SHA256. 50 file cần bảo vệ, gồm firmware, cấu hình mạng, mô hình, ảnh và báo cáo Word, giữ nguyên checksum.
- Firmware biên dịch thành công: chương trình 1.040.663 byte trên phân vùng 6.291.456 byte; RAM tĩnh 61.756 byte. Không nạp lại ESP32 trong lượt dọn này.
- Xóa bộ cài Arduino cũ trong `.tools`, giữ bộ biên dịch đang dùng theo `arduino-cli.yaml` và thư viện chạy web `.tools/python`. Các file đã dọn có danh sách và bản sao mã cũ trong `.local/archives`.


## LiftSense / ElevatorDemo 2.0.0 — 07/11/2026

- Đã thay firmware chính sang `firmware/ElevatorDemo`, chỉ camera, LED20 HIGH, relay quạt19 LOW, DFPlayer RX1/TX2. Đã nạp và xác minh hash; bản cuối `.build/elevator-final-upload.log`.
- Đã đăng nhập đúng SSID `Công Nam ` có dấu cách cuối, IP quan sát 172.20.10.3. Dashboard dùng TCP Wi-Fi có xác thực, máy tính chạy YOLOX-s cục bộ. Không cần USB làm đường dữ liệu; chưa kiểm tra thao tác rút cáp và chất lượng nguồn ngoài thực tế.
- Wi-Fi từng đóng gói khi EAGAIN/bộ đệm bận. Đã sửa thành hàng đợi không chặn, tối đa 64 KiB, gộp gói TCP và điều tiết khung mới theo hàng đợi. Mạng không chặn vòng xử lý thiết bị; peer kẹt 20 giây sẽ đóng để nối lại. 15 mẫu Wi-Fi liên tiếp sẵn sàng; các lượt cuối vẫn nhận ảnh/telemetry qua Wi-Fi.
- Nhận diện thật trên 7 ảnh gốc trả 1,2,2,3,4,5,6; rule tương ứng 0,0,2,0,0,1,3. Không dùng số trong tên file làm số người. 43 test Python đạt; các tệp JS mới qua kiểm tra cú pháp.
- Phần cứng với dữ liệu kiểm thử đã qua: 0 tắt tải, 1 bật tải, 2 tại cửa chọn 0002, 4 với 1 tại cửa không cảnh báo, 5 chọn 0001, 6 chọn 0003. Watchdog 15 giây tắt tải, count=-1/chưa xác định. Log `.build/elevator-hardware-rules.json`. Đây là dữ liệu test đưa vào, không phải các cảnh camera 5/6 thật.
- Camera thực tế ban đầu đảo chiều, thiếu sáng và bị cắt vùng khi QVGA mặc định. Người dùng đã bổ sung ánh sáng; đã khôi phục toàn vùng cảm biến 1600x1200 -> 320x240 và xoay 180° trên máy tính. Bản cuối camera thật đếm 2 người tại cửa, 0 phía sau; ESP32 count=2, alert_track=2, led_on=true, fan_on=true qua Wi-Fi. Dữ liệu `.build/elevator-final-live-verified.json`. Đã thấy trạng thái phát trên UI; không có xác nhận nghe riêng ba bài trong tác vụ mới.
- Đã kiểm tra UI Tạm dừng: LED/quạt tắt, loa dừng nhưng AI vẫn xem; Bật lại: trở về số 2 và cảnh báo cửa. Giao diện tiếng Việt mới có camera/khung người, số đã xác nhận, các vùng, thiết bị, âm lượng, ba bài, bộ ảnh thật, hiệu chỉnh và kết nối. Ảnh `.build/liftsense-demo.png`.
- Có chống rung số đếm: tăng cần 2 khung; giảm khác 0 cần 4; trống cần 3. Khi chờ vẫn duy trì số đã xác nhận từ các ảnh mới hợp lệ. Ảnh quá tối không gửi số 0; watchdog xử lý nếu không nhận được dữ liệu hợp lệ. Cùng một cảnh báo có khoảng nhắc lại 20 giây.
- Chưa kiểm chứng camera trực tiếp với lần lượt ảnh in 5/6 người; các ảnh gốc này đã qua AI, quy tắc 5/6 đã qua phần cứng. Giữ ánh sáng tốt và hiệu chỉnh vùng nếu thay vị trí camera/ảnh.

## Cập nhật chân và thử MP3 — 07/11/2026

- Đã nạp firmware 1.5.3, hash flash đúng. Quạt/relay GPIO19 kích LOW; Đèn 1 GPIO20; vị trí Đèn 2 bỏ dùng (-1); đèn 3/4 GPIO21/47 giữ nguyên. Log `.build/audio-pin-update-upload.log`.
- DFPlayer: thẻ trả 2 file, âm lượng ban đầu 30. Cả truy vấn `/mp3/0001.mp3` và `/mp3/0002.mp3` báo lỗi 6. Phát theo thứ tự `DFPLAYER_INDEX 1/2` đều trả state=513 (SD + playing), volume=10, files=2, không mã lỗi. Lệnh dừng trả state=512 (SD + stopped). Chưa có xác nhận nghe loa từ người dùng. Không xác nhận được thứ tự file bằng tên qua UART.
- Gửi FAN ON/OFF và LAMP 1 ON/OFF trong 1,5 giây: telemetry phản hồi tương ứng; kết thúc mọi tải tắt. Không có quan sát vật lý quạt/đèn.
- Camera init thành công; hai cảm biến vẫn không đọc được trong lượt này. Chưa điều tra lại cảm biến.
- 34 test Python đạt, devices.js kiểm tra cú pháp đạt. Dữ liệu thật: `.build/audio-pin-check-2026-11-07.json`, `.build/audio-play-test-2026-11-07.json`. Dashboard có nút thử/dừng và mặc định phát theo thứ tự đã kiểm chứng. Chức năng tự dừng nhạc sau 15 giây có trong firmware; lượt thử thực tế dùng dừng thủ công sau 5–6 giây.

## DFPlayer Mini — 06/11/2026

- Đã biên dịch/nạp DeviceCheck 1.5.2, xác minh hash flash. Log: `.build/dfplayer-final-upload.log`.
- RX DFPlayer → GPIO1 (ESP TX), TX DFPlayer → GPIO2 (ESP RX), UART1 9600 8N1. Gửi `DFPLAYER_CHECK`, đọc liên tục 13 giây: 60 byte, 6 gói đúng checksum, 0 gói lỗi; state=0, volume=30, files=0, error=-1 (không nhận mã lỗi). Có phản hồi truy vấn UART; chưa có MP3, chưa kiểm tra âm thanh/loa. Dữ liệu: `.build/dfplayer-check-2026-11-06.json`.
- Camera khởi tạo thành công; SHT31/BH1750 hiện không đọc được trong lượt này. Không thực hiện chẩn đoán cảm biến trong tác vụ DFPlayer.
- 33 kiểm tra Python đạt; JS devices và i2c-diagnostics qua kiểm tra cú pháp. Firmware loại GPIO1/2 khỏi dò I2C vì đã dùng UART DFPlayer.
## Bổ sung Wi-Fi / nguồn ngoài — 03/11/2026

- **Bản cuối 1.5.1 đã nạp và xác minh hash**: 4.196.086 bytes chương trình, 67.308 bytes RAM tĩnh. Khởi tạo camera trước Wi-Fi theo thứ tự của ví dụ CameraWebServer. Sau lần nạp, COM4 không còn xuất hiện và máy tính mất kết nối Wi-Fi, nên chưa kiểm tra lại camera/số đo trên bản 1.5.1. Chưa được xem là đã khôi phục camera.
- Máy chủ đang chạy nền và tự tìm `iot-classroom.local` khi chưa biết IP. Việc xác minh không dây trên board vẫn chờ hotspot Thuan 2,4 GHz và nguồn/board sẵn sàng; không ghi nhận kết nối Wi-Fi thành công khi chưa có dữ liệu thật.

- Đã biên dịch và nạp **iot-classroom-1.5.0** qua COM4; esptool xác nhận hash flash. Ứng dụng **4.196.082 bytes**, RAM tĩnh **67.308 bytes**. Giữ SDA41/SCL40 và cấu hình đã lưu.
- Đã thêm Wi-Fi station Thuan, TCP 8766 có xác thực riêng, mDNS `iot-classroom.local`, tự nối lại Wi-Fi và đường truyền của web. Mật khẩu không được in trong telemetry/nhật ký; cấu hình riêng được loại khỏi quản lý phiên bản.
- **32 kiểm thử phần mềm đạt**, gồm kết nối TCP thật trên localhost, xác thực, dữ liệu sau bắt tay, phát hiện đóng socket, lệnh qua TCP, hủy chuyển mạng khi người dùng ngắt kết nối và các kiểm thử web trước đó.
- Khi thử trên board, Thuan được máy tính nhận ở **5 GHz, kênh 149**. ESP32 chưa vào Wi-Fi (`wifi_connected=false`, chưa có IP). Đã yêu cầu đổi hotspot sang 2,4 GHz; **chưa xác minh truyền không dây hay dùng nguồn ngoài trên phần cứng**.
- USB vẫn nhận dữ liệu SHT31/BH1750 hợp lệ. Camera sau nâng cấp/khởi động lại báo **0x106 / ESP_ERR_NOT_SUPPORTED** khi dò cảm biến camera; đã thử khởi tạo lại và reset MCU nhưng chưa khôi phục được. Chưa xác định nguyên nhân, cần kiểm tra lại sau khi mạng/nguồn ổn định; không ghi nhận ảnh camera thành công cho bản 1.5.0.
- Hướng dẫn: `WIFI.md`. Nhật ký: `.build/wifi-upload.log`, `.build/wifi-dashboard-out.log`, `.build/wifi-dashboard-error.log`.

## Tìm lại chân hai cảm biến — 03/11/2026

- Đã biên dịch/nạp **iot-classroom-1.4.1** qua COM4; hash flash khớp. Chương trình 3.582.711 bytes, RAM tĩnh 41.140 bytes. 28 kiểm thử Python đạt; JavaScript hợp lệ.
- Đã kiểm tra bảy GPIO được phép (1, 2, 38, 39, 40, 41, 42) bằng kéo nội yếu rồi quét I2C ở 50 kHz. Cặp **SDA40/SCL41 không có ACK**. Cặp đảo **SDA41/SCL40 có ACK 0x23 và 0x44**, đọc được SHT31 với CRC hợp lệ và BH1750 trả hai byte dữ liệu. Dừng tìm sau hai cặp vì đã đọc được cả hai cảm biến; không cần thử 40 cặp còn lại. Không chạm GPIO camera/tải/UART/PSRAM.
- Đã áp dụng/lưu SDA41/SCL40 và tốc độ 50 kHz trên ESP32. Web hiển thị đúng chân và giá trị thật. Bốn mẫu liên tiếp đều hợp lệ: khoảng **27,79–27,81°C**, **58,09–58,13% RH**, **28,33 lux**; số đo thay đổi theo điều kiện, không phải giá trị hiệu chuẩn.
- Đã bật lại camera; ảnh JPEG giải mã hợp lệ trong lúc hai cảm biến tiếp tục trả số đo.
- Đã đồng bộ chân của sketch Serial Monitor `SystemCheck` sang SDA41/SCL40; bản nhị phân SystemCheck cũ trong `.build/system-check/` chưa biên dịch lại. Firmware đang chạy là DeviceCheck 1.4.1 với chân đã lưu.
- Minh chứng: `.build/i2c-pin-diagnostic-2026-11-03.json`, `.build/i2c-recovered-live-2026-11-03.json`, `.build/i2c-diagnostics-upload.log`.

## Web kiểm tra toàn hệ thống — 30/10/2026

- Đã biên dịch và **nạp thành công `iot-classroom-1.4.0` qua COM4 / CH343**, esptool xác nhận hash flash khớp. Ứng dụng dùng 3.577.595 bytes / phân vùng 6 MB; RAM tĩnh 41.132 bytes.
- GPIO: đèn 19/20/21/47, relay quạt 48 (kích LOW), đèn đỏ 14, servo 46, SDA 40, SCL 41. USB CDC tắt; camera giữ nguyên cáp/profile EYE/Freenove.
- Web **http://localhost:8765** chạy nền, nhận telemetry thật và hiển thị sáu ô đèn/quạt, nút Thử lần lượt/Tắt tất cả, servo và luồng camera. Chức năng đếm người được gom vào mục mở rộng.
- Camera thật khởi tạo thành công; số khung liên tục tăng, JPEG nhận qua HTTP giải mã được. Đã xem và xác nhận ảnh hiện trong trình duyệt.
- Đã nhận lệnh bật đèn 1/2 từ web và trạng thái ngõ ra trả về. Lượt tự động bị hủy bởi lệnh `LAMP 1 ON` do người dùng bấm trong lúc thử, đúng hành vi chuyển sang điều khiển thủ công; **chưa xác minh đủ toàn bộ chuỗi trên phần cứng**. Trạng thái GPIO không chứng minh tải thật đã sáng/quay.
- **SHT31 và BH1750 chưa được tìm thấy** trên I2C SDA40/SCL41; web báo lỗi và để trống nhiệt độ/độ ẩm/lux, không dùng số liệu giả. Cần kiểm tra dây/nguồn 3V3/GND của cả hai module.
- 26 kiểm thử Python đạt, JavaScript của dashboard hợp lệ. Đã kiểm tra giao diện trực tiếp, nút điều khiển có thể hoạt động khi xem camera; lệnh tắt được phép trong lúc truyền JPEG.
- Nhật ký và minh chứng: `.build/web-devices-upload.log`, `.build/web-devices-live-state.json`, `.build/web-devices-camera.jpg`, `.build/web-devices-dashboard.jpg`. Xác minh cuối chỉ đọc dữ liệu, không thay đổi các lệnh người dùng đang bấm.

## Đếm người — 27/10/2026

- Đã biên dịch và nạp `iot-people-1.1.0` qua COM4, esptool xác nhận hash flash đúng. Bản cuối dùng 2998691 bytes chương trình (95% phân vùng ứng dụng 3 MB).
- ESP-DL/Pico chạy trực tiếp trên ESP32-S3. Ảnh mẫu chính thức: quét toàn ảnh phát hiện 3 người; quét toàn ảnh + 4 vùng phát hiện 4 người, thời gian 941 ms. Khung thêm nằm ở vùng người nhỏ phía xa. Đây là phép so sánh trên một ảnh mẫu, chưa phải đánh giá độ chính xác cho cả lớp học.
- Kiểm thử NMS trên ESP32 đạt: hai khung của cùng người được gộp; người đứng cạnh vẫn giữ riêng.
- Camera thật: đã nhận liên tiếp 3 ảnh trong chế độ tự động, mỗi ảnh báo 1 người, thời gian AI 900–907 ms. Ảnh và khung cùng mã, 640×480; hai cảm biến vẫn trả dữ liệu trong lúc truyền ảnh.
- 10 kiểm thử Python đạt và JavaScript hợp lệ. Bao gồm trường hợp số 0 khác chưa phân tích, thiếu/hỏng JPEG, sai mã ảnh, khung vượt biên và dữ liệu ảnh mẫu không thay số đếm camera.
- Sau các lượt thành công, USB bị gián đoạn và Windows không còn cổng COM. Dashboard xóa trạng thái số đếm hiện tại, hiện hướng dẫn kết nối lại.
- Nhật ký/chẩn đoán: `.build/people-final-upload.log`, `.build/people-model-test.json`, `.build/people-session-log.json`.

## Kiểm tra thành phần ban đầu — 20/10/2026

Đã biên dịch và nạp thành công qua **COM4 — USB-Enhanced-SERIAL CH343**. Esptool xác nhận hash dữ liệu sau nạp khớp. Mã nguồn trong dự án khớp bản sao được dùng để biên dịch/nạp.

| Hạng mục | Kết quả |
|---|---|
| Chip | ESP32-S3, revision v0.2 |
| Flash | 16 MB |
| PSRAM | 8 MB, OPI |
| SHT31-D | Đọc thành công tại 0x44, kiểm tra CRC hợp lệ |
| Nhiệt độ / độ ẩm ghi nhận | Khoảng 29,1°C / 76,7–77,2% RH |
| BH1750 | Đọc thành công tại 0x23; số đo thay đổi theo ánh sáng |
| Camera OV2640 | Profile EYE/Freenove khởi tạo thành công; nhận 2 ảnh JPEG 320×240, 3315 và 2900 bytes |
| Camera + cảm biến cùng chạy | SHT31 và BH1750 vẫn trả dữ liệu hợp lệ khi camera bật |
| Servo | Board nhận lệnh 45°, 135°, 90° và xác nhận phát PWM; cần quan sát cơ khí để kết luận motor chuyển động đúng |
| Tự tắt PWM | Đã ghi nhận thông báo tắt sau 15 giây không có lệnh mới |
| Dashboard | Nhận telemetry thật mỗi giây qua USB, hiển thị ảnh và nhật ký; máy chủ tại localhost:8765 |

Số đo là mẫu tại thời điểm kiểm tra, không phải giá trị chuẩn hiệu chuẩn. Camera dùng ảnh chụp thủ công qua USB, không phải video trực tiếp. Không thử cảm biến CO₂ vì chưa lắp.

Firmware dùng 411235 bytes chương trình và 35636 bytes biến toàn cục. 5 test giao thức Python đã đạt; JavaScript qua kiểm tra cú pháp. Nhật ký chi tiết: `.build/compile.log`, `.build/upload.log`, `.build/hardware-state.json`.

Đã sao lưu flash gốc đủ **16777216 bytes** vào `.build/original-flash-COM4.bin` trước khi nạp. SHA-256: `7FF742BFE72C5707864C7D1746CBBBCA7C24F0DCBF2EA60BDF161ABA40CE006E`.

Xác nhận từ người dùng ngày 07/11/2026: **có nghe được tiếng từ loa** trong lượt thử DFPlayer với hai bài đã chép. Đã xác nhận thực tế chuỗi ESP32 → DFPlayer → loa phát âm thanh; không đo công suất hoặc chất lượng âm thanh.

Sửa nút nhạc ngày 07/11/2026: UI/backend trước đây khóa phát khi preview/nhận ảnh/test tải. Đã cho lệnh DFPlayer chạy độc lập, vẫn khóa phát khi dò I2C. 35 test Python đạt. Đã bấm trực tiếp Thử bài 1, Thử bài 2, Dừng nhạc trên web trong lúc camera preview hoạt động; nhật ký xác nhận ba lệnh và ACK. Kết thúc ở trạng thái dừng, 2 bài, âm lượng 10/30; camera vẫn xem. Ảnh: `.build/audio-buttons-fixed.png`; dữ liệu `.build/audio-buttons-check-2026-11-07.json`. Không cần nạp lại firmware.

Âm lượng 07/11/2026 — firmware 1.5.4 đã nạp và xác minh hash. Thêm thanh 0–30 và Áp dụng âm lượng, giữ mức chọn giữa các bài trong RAM. Đã thao tác UI đặt 8, gửi `DFPLAYER_VOLUME 8`, DFPlayer trả volume=8, target_volume=8. Sau phát bài 1 vẫn trả volume=8; camera đang xem. 36 test Python đạt, JS kiểm tra cú pháp đạt; có kiểm tra API giới hạn 0/30 và từ chối bool/ngoài khoảng/chuỗi. Không thử phát ở mức tối đa 30. Log `.build/volume-upload.log`, `.build/volume-check-2026-11-07.json`; ảnh `.build/volume-control.png`.

Bài 0003 — 07/11/2026: đã nạp firmware 1.5.5 và xác minh hash; thêm nút Thử bài 3 và lệnh `DFPLAYER_INDEX 3` / `DFPLAYER_PLAY 3`. 36 test Python đạt (mở rộng các trường hợp bài 3 và từ chối bài 4), devices.js qua kiểm tra cú pháp. DFPlayer trả files=3. Đã bấm nút bài 3 trên web, ESP32 ACK; camera được khôi phục và vẫn xem. Lượt lấy mẫu `.build/track3-check-2026-11-07.json` không bắt được trạng thái requested_track=3 đang phát; có thao tác phát/đổi/dừng của người dùng trong lúc kiểm tra. Chưa có xác nhận tiếng loa riêng cho bài 3. Ảnh `.build/track3-control.png`, log `.build/track3-upload.log`.

Sửa cực tính LED theo phản hồi người dùng — 07/11/2026: firmware 2.0.1 dùng GPIO20 LOW bật / HIGH tắt, mặc định tắt lúc khởi động. Quạt GPIO19 vẫn kích LOW. Đã biên dịch/nạp, hash đúng; log `.build/led-polarity-upload.log`. Đã khôi phục web, chế độ tự động và mức âm lượng trước khi nạp; trạng thái `.build/led-polarity-after.json`. Cần quan sát thực tế để xác nhận trạng thái bóng đèn sau sửa.

## Cải tiến ảnh in — 07/11/2026

- Thêm ReferenceLibrary SIFT/RANSAC, cache `.local/reference-memory` theo SHA256 nội dung; khung người do YOLOX đọc từ ảnh gốc, không dùng số trong tên file. Mỗi vùng người cần >=3 điểm khớp, >=18 inlier toàn cảnh, >=4 điểm nền, tỷ lệ inlier >=0.5, đủ phân bố không gian, từng vùng người nhìn thấy >=80%; ảnh thắng cách biệt hạng hai >=1.4 lần.
- Hỗ trợ ảnh in bật mặc định, tắt được trong Hiệu chỉnh. Web hiển thị số ảnh đã nhớ (7), tên ảnh khớp, số AI trực tiếp và khung Mẫu. Không đủ điều kiện thì dùng YOLOX; ảnh tối vẫn là chưa xác định.
- Camera tăng từ 320x240 lên 640x480 toàn góc 4:3; có giới hạn tồn đọng trong khi gửi ảnh lớn. Đã nạp, hash đúng: `.build/recognition-improve/vga-upload.log`. LED20 vẫn kích LOW.
- 47 test đạt: bảy cảnh biến dạng phối cảnh/mờ/JPEG khớp đúng; trắng, nhiễu, chỉ còn nền không ép 6; cắt nửa ảnh 6 không chiếu đủ 6; đổi tên không có số vẫn học 5 từ pixels.
- Một khung camera 320x240 lưu đầu tác vụ khớp mẫu 6 với 145 inlier; mỗi vùng người có 19–35 điểm khớp. camera-0/1/2 tải liên tiếp từ cùng khung, không coi là ba mẫu độc lập. Kết quả `.build/recognition-improve/memory-camera-results.json`.
- Trước khi người dùng đặt lại ảnh, khung VGA tối gần như đen nên chưa đo được; sau đó đã kiểm chứng tờ 6 người trực tiếp như phần bổ sung dưới.
- Đây là bộ nhớ/đối chiếu ảnh demo, chưa huấn luyện lại YOLOX hay đánh giá tổng quát trên người thật chưa thấy.

Bổ sung kiểm chứng camera sau khi người dùng đặt lại tờ 6: 15/15 khung mới khác ID đều trả count=6, 15/15 mẫu ESP32 count=6 và alert_track=3. AI trực tiếp trên cùng đoạn trả 5 ở 14 khung, 7 ở 1 khung; đối chiếu mẫu trả 6 ở cả 15. Đây là kết quả trên tờ ảnh mẫu đã biết, không phải ước lượng độ chính xác chung. `.build/recognition-improve/six-stationary-verified.json`. Ảnh đối chiếu đủ 6: `.build/recognition-improve/verified-six-annotated.png`. Sau khi lấy tờ ảnh ra, đã quan sát camera khoang trống và số 0/LED/quạt tắt trên web; không giữ cố định số 6.

Khôi phục web không truy cập được: xác nhận không có listener 8765, đã chạy lại `elevator_server.py` trong phiên foreground được giữ. HTTP trang chủ=200, API ready=true, transport=wifi, đã nạp 7 ảnh. Thêm MO-WEB.cmd và kiểm tra start-dashboard.ps1 nhận biết web đang chạy, không mở trùng cổng.
