# Lab 4 — Distributed Leader Election

## Thông tin bài nộp

- Sinh viên: **Lê Hồng Thái**
- Mã sinh viên: **N23DCCN054**
- Email trường: **n23dccn054@student.ptithcm.edu.vn**
- Đơn vị: Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông – Phân viện TP. Hồ Chí Minh
- Môn học: **INT1405 – Hệ thống Phân tán**

Đề: `Lect04_processes_and_coordination.pdf, slide 32–33` trong Htpt.zip.

## Chạy

Từ thư mục chứa file chạy, dùng Python 3.10 trở lên. Trên Windows dùng `py -m venv .venv` và thay `.venv/bin/python` bằng `.venv\Scripts\python.exe`.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

Mở http://127.0.0.1:5104. Ctrl+C để dừng.

## Cách hoạt động và ví dụ

Năm tiến trình P1…P5 chạy TCP server riêng và một heartbeat thread. Mỗi node có ID ưu tiên; lựa chọn thuật toán **Bully** theo đề cho phép Bully hoặc Ring. Dashboard chỉ khởi động/kill và quan sát, không chọn leader hộ node.

Bấm lần lượt **Khởi động 5 node → Tắt leader → P5 quay lại**. Ban đầu leader P5; heartbeat phát hiện P5 mất, các node gửi ELECTION đến ID cao hơn, P4 không nhận OK từ P5 nên phát COORDINATOR. Tất cả node sống ghi nhận P4. Khi P5 trở lại, P5 bầu lại và giành quyền điều phối.

Để dễ thấy ELECTION và OK trong nhật ký, chọn P2 rồi bấm Bắt đầu election lúc cả 5 node còn hoạt động. Sau đó thử tắt leader. Có thể tự chọn một node để ngắt hoặc bật lại. Xem `leader`, `electing`, `priority` của từng node. Trace có ELECTION, RECV_ELECTION, OK, TIMEOUT, COORDINATOR và LEADER; tải trace JSON hoặc xem log trực tiếp trong terminal chạy `app.py`.

[Báo cáo kiến trúc hai trang (PDF)](REPORT.pdf) ([bản HTML](REPORT.html)) có bố cục A4 để in/xuất PDF từ trình duyệt. Mô hình thử trên localhost, lỗi bằng kill tiến trình; giả định crash-stop, kênh hoạt động trở lại và timeout hữu hạn, không xử lý Byzantine/network partition bằng đồng thuận.

## Cấu trúc

`app.py` phục vụ web và API Flask, `engine.py` chứa thuật toán của bài, `core.py` cung cấp tiện ích nền. Giao diện nằm trong `templates/` và `static/`. Có thể tải trace JSON trực tiếp từ trang web.

## Minh chứng

- [Ảnh chụp thực nghiệm](evidence/demo.png)
- [Trace bầu leader](evidence/election-trace.json)
- [Nhật ký console](evidence/console.txt)
