# LiftSense — Demo nhận diện người trong thang máy


**Cải tiến ảnh in:** camera VGA 640×480; thêm SIFT/RANSAC đối chiếu 7 ảnh đã nhớ. Web ghi rõ ảnh nào đã khớp và số AI trực tiếp tìm được, có công tắc tắt hỗ trợ ảnh mẫu. Xem phần cải tiến trong [ELEVATOR.md](ELEVATOR.md).
Bản đang dùng: **ElevatorDemo 2.0.3**. Chỉ dùng camera, một LED, một quạt và DFPlayer Mini.

- LED **5 V** qua kênh 1 của module relay: **GPIO20**, kích LOW (LOW bật, HIGH tắt). Quạt **5 V** qua kênh 2 cùng module: **GPIO19**, kích LOW.
- DFPlayer RX → **GPIO1**, TX → **GPIO2**, UART 9600. Loa nối SPK1/SPK2.
- Camera giữ nguyên sơ đồ ESP32-S3 EYE/Freenove qua cáp FPC. Dùng USB-UART; GPIO19/20 đang nối tải.

## Quy tắc

| Tình huống | Điều khiển |
|---|---|
| Không có người, xác nhận 3 khung hình | Tắt LED và quạt |
| Có người, xác nhận 2 khung hình | Bật LED và quạt |
| Dưới 5 người, ít nhất 2 người ở vùng cửa, phía sau còn chỗ | Phát 0002 |
| Đúng 5 người | Phát 0001 |
| Trên 5 người | Phát 0003, ưu tiên cao nhất |

Hai vùng được chia bằng đường trên ảnh camera đã xoay. Vị trí người được xét theo tâm khung nhận diện. Trong demo, phía sau còn chỗ khi tổng dưới 5 và vùng phía sau dưới 3 người. Đây là số người, không đo khối lượng.

## Chạy

```powershell
.\start-dashboard.ps1
```

Mở **http://localhost:8765/**. Web có camera trực tiếp với khung người, số người đã xác nhận, vùng cửa/phía sau, trạng thái LED/quạt/loa, âm lượng và ba bài nghe thử. Mở **Cài đặt hệ thống** để hiệu chỉnh camera hoặc kết nối thiết bị. Khu vực xem thử 7 ảnh đã được bỏ khỏi giao diện; các ảnh gốc vẫn được dùng cho bộ nhớ tham chiếu.

Để xem trên điện thoại: cho điện thoại và máy tính cùng Wi-Fi, giữ chương trình trên máy tính chạy, rồi mở `http://<IP-Wi-Fi-máy-tính>:8765/` bằng Chrome/Safari. Địa chỉ được in ở dòng **Dien thoai cung Wi-Fi** khi khởi chạy. Ngày 10/11/2026 máy tính có IP `172.20.10.2`, nên đường dẫn là **http://172.20.10.2:8765/**; IP có thể đổi khi chuyển mạng. Chạy **CHO-PHEP-DIEN-THOAI.cmd** một lần và chọn **Yes** khi Windows hỏi quyền quản trị để cho phép Python nhận TCP 8765 từ cùng mạng qua giao diện Wi-Fi. Script không tắt tường lửa. Có thể dùng `start-dashboard.ps1 -HttpHost 127.0.0.1` để chỉ mở trên máy tính.

Nút **Bật đèn/Tắt đèn** và **Bật quạt/Tắt quạt** điều khiển riêng từng tải. Bấm một nút sẽ chuyển sang thủ công, giữ nguyên tải còn lại và dừng cảnh báo tự động. Chọn **Bật tự động** để trở lại điều khiển theo camera. Máy chạy web gửi tín hiệu duy trì mỗi 2 giây; mất liên lạc quá 15 giây thì ESP32 tắt các tải thủ công.

Nhãn khung dùng **Người 1 · …%**, **Người 2 · …%**. Trong chế độ đối chiếu ảnh in, phần trăm là điểm YOLOX trên ảnh tham chiếu; dòng phương pháp dưới camera vẫn ghi rõ nguồn kết quả. Âm lượng bấm **Áp dụng** được lưu trên ESP32, giữ khi đổi ảnh/bài và khởi động lại. Phát cảnh báo không gửi lại lệnh đặt âm lượng.

```powershell
.\build.ps1 -Upload -Port COM4
```

Chi tiết vận hành và kiểm thử: [ELEVATOR.md](ELEVATOR.md).

## Wi-Fi và nguồn ngoài

Khi lấy dự án từ Git, sao chép `firmware/ElevatorDemo/wifi_config.example.h` thành `wifi_config.h` và điền SSID/mật khẩu của bạn. Tạo khóa riêng bằng `python -c "import secrets; print(secrets.token_hex(24))"`, dùng cùng khóa ở `IOT_DEVICE_TOKEN` trong header và `device_token` trong `.local/iot-network.json` (sao chép cấu trúc từ `iot-network.example.json`, điền IP ESP32). Tạo thư mục `.local` nếu chưa có. Hai file cấu hình thật được bỏ qua bởi Git. Mô hình YOLOX và thư viện được chuẩn bị khi chạy `start-dashboard.ps1`; cần Internet trong lần đầu. Đường dẫn trong `arduino-cli.yaml` cần chỉnh theo vị trí Arduino ESP32 trên máy khác.

SSID đã cấu hình đúng **`Công Nam `**, có **một dấu cách cuối**. Mật khẩu nằm trong `firmware/ElevatorDemo/wifi_config.h` và không đưa vào Git. ESP32 đã đăng nhập được mạng, IP quan sát `172.20.10.3` (DHCP có thể đổi).

**AI chạy trên máy tính**, ESP32 gửi hình và nhận lệnh qua USB hoặc Wi-Fi. Khi dùng nguồn ngoài cho ESP32, vẫn giữ máy tính và web chạy, cùng mạng với ESP32. Ảnh chỉ được xử lý cục bộ.

## Bộ ảnh

Dùng ảnh thật trong thư mục `Ảnh`. YOLOX-s đã đếm đúng 7/7 ảnh gốc: 1, 2, 2, 3, 4, 5, 6. Kết quả ảnh mẫu tách riêng và không điều khiển tải. Với ảnh in trước camera, cần ánh sáng đủ và căn vùng khoang/cửa. Ảnh quá tối là **chưa xác định**, không gán thành 0 người.

## Các file cần dùng

- `firmware/ElevatorDemo/ElevatorDemo.ino`: code nạp ESP32; giữ các tệp `.h`, `.cpp` và `partitions.csv` cùng thư mục.
- `dashboard/elevator_vision.py`: nhận diện người YOLOX.
- `dashboard/reference_memory.py`: đối chiếu ảnh in SIFT/RANSAC.
- `dashboard/elevator_server.py`: web, phân vùng và xác nhận số đếm.
- `dashboard/network_transport.py`: kết nối Wi-Fi, dùng chung với server.
- `dashboard/elevator.html`, `elevator.css`, `elevator.js`: giao diện hiện tại.
- `Ảnh/`: ảnh demo; `Báo cáo/`: báo cáo Word.
- `.local/`: mô hình AI, bộ nhớ tham chiếu và cấu hình; `.tools/python/`: thư viện chạy web. Hai phần này cần giữ để chạy được khi không có Internet.

## Kiểm tra phần mềm

```powershell
$env:PYTHONPATH = "$PWD/.tools/python"
python -B -m unittest discover -s dashboard -p 'test_*.py' -q
```

Bộ hiện tại có 19 kiểm tra liên quan hệ thống thang máy, điều khiển thủ công, kết nối TCP và truy cập web qua LAN. Số 47 trong báo cáo là kết quả lịch sử khi bộ kiểm tra còn bao gồm DeviceCheck.

Các bản DeviceCheck, SystemCheck, giao diện cũ và mô hình ESP-DL đã được dọn khỏi cây mã nguồn đang dùng. Có bản sao lưu trước khi dọn trong `.local/archives/`. Minh chứng được dẫn trong báo cáo và bản sao flash gốc vẫn giữ trong `.build/`.
