# Theo dõi công việc bằng Markdown

- Mỗi tính năng có một thư mục `.scratch/<tinh-nang>/`. Tạo khi cần.
- Lưu đặc tả trong `spec.md`, mỗi đầu việc trong `issues/NN-<ten>.md`, đánh số từ `01`.
- Ghi `Status:` ở đầu tệp theo `triage-labels.md`. Ví dụ `Status: Cần phân loại`.
- Đọc đầu việc theo đường dẫn hoặc số trong thư mục tính năng. Ghi nối tiếp trao đổi dưới `## Comments`.

## Khi dùng Wayfinder

- Lưu bản đồ trong `.scratch/<chu-de>/map.md` và từng câu hỏi trong `issues/NN-<ten>.md`.
- Ghi `Type:` là `research`, `prototype`, `grilling` hoặc `task`. Ghi các việc phụ thuộc ở `Blocked by: NN, NN`.
- Chọn việc chưa ai nhận có số nhỏ nhất mà mọi việc phụ thuộc đã `resolved`. Lưu `Status: claimed` trước khi làm.
- Khi xong, thêm lời giải dưới `## Answer`, đặt `Status: resolved` và ghi tóm tắt kèm liên kết dưới `## Decisions so far` trong `map.md`.
