# Vận hành demo thang máy

## Bắt đầu

1. Cấp nguồn ESP32, cắm thẻ có ba bài 0001/0002/0003. Chân hiện tại: LED20 kích LOW (bản 2.0.3), relay quạt19 kích LOW, DFPlayer RX1/TX2; camera không đổi.
2. Máy tính cùng Wi-Fi `Công Nam ` (có một dấu cách ở cuối) hoặc nối USB-UART COM4.
3. Chạy `start-dashboard.ps1`, mở http://localhost:8765/. Giữ chương trình chạy: nhận diện YOLOX-s/ONNX Runtime thực hiện trên CPU máy tính, không trên ESP32.
4. Mặc định tự động bật. Hình camera xoay 180° vì đã quan sát camera đang đảo. Nếu thay camera/vị trí, chọn góc xoay rồi Lưu hiệu chỉnh.
5. Vùng khoang mặc định toàn ảnh. Chọn hai góc nếu cần giới hạn vùng đếm. Vùng cửa mặc định phần dưới từ 62% chiều cao khoang; có thể chỉnh thanh và lưu. Tâm khung người nằm trong vùng nào thì được tính cho vùng đó.

Xem trên điện thoại: điện thoại và máy tính cùng mạng Wi-Fi; mở địa chỉ **Dien thoai cung Wi-Fi** được in khi chạy chương trình. Dùng IP máy tính, không dùng `localhost` trên điện thoại. Ví dụ IP máy tính `172.20.10.2` thì mở **http://172.20.10.2:8765/**. Giữ máy tính thức và web đang chạy; điện thoại xem dữ liệu và điều khiển qua máy tính. Khi Windows Firewall chặn, cần cho phép TCP 8765 từ cùng mạng Wi-Fi.

## Cảnh báo

Thứ tự ưu tiên: trên 5 → 0003; đúng 5 → 0001; dưới 5, tại cửa >=2 và phía sau <3 → 0002. Có người bật LED/quạt, hết người tắt sau ba khung hợp lệ liên tiếp. Tăng số người cần hai khung liên tiếp; giảm số khác 0 cần bốn khung, khoang trống cần ba khung. Trong lúc chờ, giữ số đã xác nhận để tránh nhấp nháy đèn và phát trùng cảnh báo.

Âm thanh tự phát khi trạng thái ổn định thay đổi. Cùng một cảnh báo không nhắc lại dồn dập do số đếm dao động; khi vẫn còn điều kiện, nhắc lại sau 20 giây; mỗi lượt thử tối đa 15 giây hoặc đến khi file kết thúc. Thanh âm lượng 0–30 và ba nút nghe thử vẫn dùng khi camera chạy. Bấm Áp dụng để lưu âm lượng trong NVS của ESP32; mức này được khôi phục một lần sau khi khởi động, không đặt lại theo từng ảnh hoặc bài. Chưa có mức lưu thì đọc mức hiện có của DFPlayer thay vì ép về 10. Ba bài hiện phát theo thứ tự trên thẻ (index), tương ứng các bài đã chép lần lượt 0001,0002,0003.

Tạm dừng tự động sẽ tắt tải và dừng cảnh báo, nhưng AI vẫn hiển thị nhận diện. Kết quả kiểm thử ảnh gốc không tự tác động vào phần cứng.

## Điều khiển đèn và quạt thủ công

Nút trên mỗi thẻ thiết bị cho phép **Bật đèn/Tắt đèn** hoặc **Bật quạt/Tắt quạt**. Khi bấm, firmware chuyển sang thủ công và chỉ đổi tải được chọn; tải còn lại được giữ nguyên. Cảnh báo tự động dừng nhưng camera và AI tiếp tục hiển thị. Chọn **Bật tự động** để trở lại quy tắc theo số người.

Firmware 2.0.2 nhận `LED ON`, `LED OFF`, `FAN ON`, `FAN OFF` và `MANUAL_KEEPALIVE`. Máy chủ tự gửi keepalive mỗi 2 giây, không phụ thuộc ảnh camera có đủ sáng hay không. Nếu không nhận keepalive quá 15 giây, các tải thủ công tắt. Đổi vùng camera trong chế độ thủ công không tắt tải; thao tác tạm dừng hoặc kết nối lại thiết bị sẽ đưa tải về tắt.

## Ánh sáng và mất kết nối

Camera phải có ánh sáng để nhận diện, kể cả lúc LED mô hình đang tắt. Nên có ánh sáng phòng ổn định chiếu vào ảnh in. Không thể nhìn người trong ảnh gần như tối chỉ bằng thay đổi quy tắc số đếm. Web báo ảnh quá tối là chưa xác định, không gửi kết quả 0 giả.

Nếu ESP32 không nhận kết quả AI mới trong 15 giây, firmware tắt LED/quạt, dừng cảnh báo và báo số người=-1/chưa xác định. Mất hình hay lỗi AI không được coi là khoang trống. Khi rút cáp dữ liệu, cần nguồn ngoài phù hợp và kết nối Wi-Fi; máy tính vẫn chạy.

## Mô hình và các tệp

- `firmware/ElevatorDemo/ElevatorDemo.ino`: camera, ba quy tắc, GPIO, watchdog.
- `firmware/ElevatorDemo/wifi_transport.cpp`: LAN TCP có xác thực; hàng đợi có giới hạn, không chặn các tải khi mạng bận.
- `dashboard/elevator_vision.py`: YOLOX-s, chỉ nhận diện lớp người, NMS.
- `dashboard/elevator_server.py`: USB/Wi-Fi, xoay ảnh, ROI, xác nhận nhiều khung, web API.
- `dashboard/elevator.html`, `elevator.css`, `elevator.js`: giao diện demo tiếng Việt.
- `requirements-elevator.txt`: các phiên bản thư viện đã kiểm tra.
- `tools/prepare_elevator.py`: tải ONNX chính thức và xác minh SHA256. Mô hình trong `.local/models`, không gửi ảnh ra dịch vụ ngoài.

Nguồn mô hình và quy trình ONNX chính thức: https://github.com/Megvii-BaseDetection/YOLOX/tree/main/demo/ONNXRuntime

## Kiểm chứng

Sau khi dọn các bài kiểm tra DeviceCheck cũ, bộ kiểm tra hiện có 16 test cho hệ thống thang máy và kết nối TCP. Đặt `PYTHONPATH` đến `.tools/python`, rồi chạy `python -B -m unittest discover -s dashboard -p 'test_*.py' -q`. Kết quả lịch sử trước khi dọn có 43 rồi 47 test, gồm cả tính năng thử nghiệm cũ. 7/7 ảnh gốc trả số người đúng; hai ảnh 2 người phân biệt bằng vùng cửa, không đọc tên ảnh để quyết định số đếm.

`.build/elevator-hardware-rules.json` ghi kiểm tra phần cứng với số đếm thử: 0 tắt tải, 1 bật tải, 2 ở cửa chọn 0002, 4 với một người ở cửa không cảnh báo, 5 chọn 0001, 6 chọn 0003; watchdog mất dữ liệu đạt. Đây là kiểm tra quy tắc bằng dữ liệu đưa vào, tách với nhận diện camera thật.

## Cải tiến nhận diện ảnh in (07/11)

Camera hiện xuất **VGA 640×480**, giữ trọn góc nhìn 4:3. Bộ truyền Wi-Fi điều tiết hàng đợi trong lúc gửi khung lớn; GPIO20 vẫn kích LOW.

Mở **Cài đặt hệ thống**, phần **Hiệu chỉnh camera** có công tắc **Đối chiếu ảnh in**. Khi bật, chương trình lưu đặc trưng của 7 ảnh trong `.local/reference-memory` theo SHA256 nội dung, cùng các khung người YOLOX tìm trên ảnh gốc. Khi tờ in xuất hiện trước camera, SIFT/RANSAC xác minh phép chiếu hình học; mỗi vùng người phải có ít nhất 3 điểm khớp, đủ điểm phông nền, khung vẫn nhìn thấy ít nhất 80%, và ảnh tốt nhất phải cách biệt ảnh thứ hai. Chỉ khớp phông thang máy không đủ để áp dụng số người của mẫu.

Nếu đủ điều kiện, khung xanh lá là vị trí người chiếu từ ảnh đã khớp. Tất cả khung đều ghi **Người 1 · …%**, **Người 2 · …%** theo thứ tự. Với khung tham chiếu, phần trăm là điểm YOLOX trên ảnh gốc; dòng dưới camera ghi rõ nguồn điểm, tên ảnh đã khớp và số AI trực tiếp tìm được. Người YOLOX tìm được bên ngoài tờ ảnh được cộng thêm. Khi không khớp đủ hoặc tắt công tắc, chỉ dùng YOLOX thông thường. Đây là ghi nhớ/đối chiếu ảnh để demo, không phải huấn luyện lại mạng YOLOX và không chứng minh cùng độ chính xác với cảnh người thật chưa có trong bộ ảnh.

Có thể thêm ảnh `.webp` vào thư mục Ảnh và khởi động lại để tạo bộ nhớ cho ảnh mới; số người được mô hình đọc từ ảnh, không suy ra từ tên file. Xóa/cập nhật nội dung tệp sẽ đổi SHA256 và tự tạo dữ liệu tham chiếu mới. Ánh sáng đủ vẫn cần thiết; không ép ảnh đen hoặc ảnh bị che thành 6 người.

47 test đạt: 7 cảnh biến dạng phối cảnh/làm mờ/nén JPEG khớp đúng mẫu; ảnh trống, nhiễu, chỉ còn nền hoặc ảnh 6 người bị cắt không bị ép thành đủ 6. Trên một khung camera 6 người trước nâng cấp, ảnh mẫu có 145 điểm khớp và được áp dụng 6 khung; sau khi người dùng đặt lại tờ 6, đã đo 15/15 khung mới cho 6 và ESP32 chọn 0003; đây là kết quả trong chế độ đối chiếu ảnh mẫu đã biết.

Nguồn thuật toán đối chiếu: https://docs.opencv.org/3.4.7/d1/de0/tutorial_py_feature_homography.html

Nếu không mở được localhost:8765 (kết nối bị từ chối), chạy lại chương trình web bằng cách nháy đúp `MO-WEB.cmd` trong thư mục dự án. Giữ cửa sổ chạy chương trình mở trong lúc sử dụng. Script tự nhận biết nếu web đã chạy để tránh mở thêm tiến trình tranh cổng.
