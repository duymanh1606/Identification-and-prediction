# Hướng Dẫn Sử Dụng Mô Hình Dự Đoán Giao Thông (Hybrid Prophet + LSTM)

Dự án này sử dụng mô hình lai giữa Prophet (bắt xu hướng dài hạn) và LSTM (học sự phụ thuộc ngắn hạn) để dự đoán mức độ tắc nghẽn giao thông trong 24 giờ tiếp theo.

Mô hình phân loại trạng thái thành 3 nhãn:
- `0`: Vắng
- `1`: Bình thường
- `2`: Tắc đường

---

## 1. Yêu cầu môi trường (Dependencies)

Bạn cần cài đặt các thư viện sau trước khi chạy:

```bash
pip install numpy pandas scikit-learn tensorflow prophet matplotlib seaborn
```

---

## 2. Cách chạy nhanh (Chạy toàn bộ luồng)

Tất cả code được gói gọn trong file `pipeline.py`. Bạn chỉ cần mở terminal, di chuyển vào thư mục `src` và chạy trực tiếp file này:

```bash
cd models/src
python pipeline.py
```

Khi chạy lệnh trên, hệ thống sẽ tự động thực hiện 2 công đoạn:

### Công đoạn 1: Huấn luyện (Training)
- Tự động đọc dữ liệu từ `data/tranffic_dataset`
- Xử lý đặc trưng, chia cửa sổ thời gian (Sliding Window = 6)
- Đào tạo mô hình LSTM kết hợp kết quả của Prophet
- In ra báo cáo độ chính xác (Accuracy, F1-Score)
- Tự động lưu mô hình đã train vào file `.pth` / `.keras`

### Công đoạn 2: Dự đoán 24h tương lai (Tự động hoàn toàn)
- Hệ thống tự lấy **6 dòng cuối cùng** của dữ liệu lịch sử làm bệ phóng (mồi).
- Tự động sinh ra 24 mốc thời gian tiếp theo, tính toán ngày lễ, thứ trong tuần.
- Tự động dùng cơ chế cuốn chiếu (Autoregressive) để dự đoán xác suất `Vắng / Bình thường / Tắc đường` cho 24 giờ tương lai.

---

## 3. Xem kết quả (Kết xuất hình ảnh)

Sau khi chạy xong, toàn bộ kết quả phân tích và biểu đồ trực quan sẽ được lưu vào thư mục `models/src/figures/`. Bạn mở thư mục này để xem:

1. `hybrid_training_history.png`: Biểu đồ biểu diễn quá trình học của AI.
2. `hybrid_confusion_matrix.png`: Ma trận nhầm lẫn (xem AI hay nhầm lẫn giữa Tắc đường và Bình thường như thế nào).
3. `hybrid_prediction_timeline.png`: Biểu đồ so sánh giữa dự đoán và thực tế trên tập Test.
4. `prophet_trend_vs_actual.png`: Đường xu hướng vĩ mô do Prophet vẽ ra.
5. **`future_24h_congestion.png`**: (Quan trọng nhất) Biểu đồ trực quan tỉ lệ tắc đường dự báo trong 24 giờ tới (Có vùng cảnh báo nguy hiểm).

---

## 4. Tích hợp vào Code Backend của bạn

Nếu bạn muốn nhúng mô hình này vào Backend (như FastAPI, Flask, hoặc Worker RabbitMQ), bạn có thể import các hàm từ `pipeline.py` như sau:

```python
import os
import sys

# Khai báo đường dẫn để python hiểu thư mục src
sys.path.append("/path/to/models/src")

from pipeline import run_pipeline, predict_future_24h

# 1. Chạy quá trình train một lần (khi backend khởi động hoặc theo lịch cron)
# Kết quả trả về là một dict chứa model, preprocessor, v.v.
pipeline_results = run_pipeline(
    csv_path="../../data/tranffic_dataset", 
    save_model=True, 
    plot_results=False # Tắt vẽ biểu đồ nếu chạy ngầm
)

# 2. Bất cứ khi nào cần dự báo 24 giờ tới
# Hàm này tự động dựa vào pipeline_results để đoán 24h tiếp theo
df_future_24h = predict_future_24h(results=pipeline_results)

# Chuyển kết quả sang JSON để trả về cho Frontend
json_result = df_future_24h.to_dict(orient="records")
```

---

## 5. Cấu trúc thư mục lõi

- `config.py`: Chứa các thông số tùy chỉnh (Window size = 6, Epochs = 80, Batch size = 32...). Sửa ở đây nếu muốn tinh chỉnh model.
- `processing.py`: Chứa logic tiền xử lý dữ liệu và cấu hình Prophet.
- `model.py`: Chứa kiến trúc Mạng Nơ-ron LSTM.
- `train.py`: Logic vòng lặp đào tạo model.
- `visualize.py`: Logic vẽ biểu đồ lưu ra file PNG.
- `pipeline.py`: Trái tim của hệ thống, kết nối tất cả các file trên lại với nhau.
