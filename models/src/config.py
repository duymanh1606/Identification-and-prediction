"""
Tập trung toàn bộ tham số cấu hình (hyperparameters) và đường dẫn thư mục
để dễ dàng thay đổi mà không cần sửa từng file riêng lẻ.
"""

import os

# ======================== ĐƯỜNG DẪN ========================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FIGURES_DIR = os.path.join(BASE_DIR, "..", "figures")          # Lưu biểu đồ
SAVE_MODELS_DIR = os.path.join(BASE_DIR, "..", "save_models")  # Lưu model .keras
DATA_DIR = os.path.join(BASE_DIR, "..", "..", "data")          # Dữ liệu gốc

# =================== HYPERPARAMETERS =======================
LOOKBACK_STEPS = 14       # Số giờ nhìn lại (sliding window)
TRAIN_RATIO = 0.8         # Tỉ lệ train / test
BATCH_SIZE = 32
EPOCHS = 1               # Epoch tối đa (có Early Stopping)
LSTM_UNITS_1 = 128        # Số neuron LSTM lớp 1
LSTM_UNITS_2 = 64         # Số neuron LSTM lớp 2
DROPOUT_RATE = 0.3
LEARNING_RATE = 1e-3
NUM_CLASSES = 3            # 0=Vắng, 1=Bình thường, 2=Tắc đường

# =============== DANH SÁCH FEATURE CHO LSTM ================
# 6 cột đặc trưng tại mỗi bước thời gian:
#   - traffic_status : nhãn trạng thái giao thông (0/1/2)
#   - holiday        : ngày lễ (0/1)
#   - day_of_week    : thứ trong tuần (0-6)
#   - hour           : giờ trong ngày (0-23)
#   - weather_encoded: thời tiết đã mã hóa (LabelEncoder)
#   - y_hat_prophet  : dự báo xu hướng từ Prophet
FEATURE_COLUMNS = [
    "traffic_status",    # Nhãn trạng thái giao thông (cũng là feature lịch sử)
    "holiday",           # Ngày lễ (0/1)
    "day_of_week",       # Thứ trong tuần (0-6)
    "hour", # Giờ trong ngày (0-23)
    "weather",
    "y_hat_prophet",     # Dự báo xu hướng từ Prophet (feature lai)
]
