"""
processing.py — Tiền xử lý dữ liệu cho pipeline Hybrid Prophet + LSTM

Gồm 3 thành phần chính:
  1. load_tranffic_data()     : Đọc CSV thô, tách đặc trưng, gán nhãn traffic_status
  2. ProphetTrendExtractor    : Dùng Prophet trích xuất xu hướng vĩ mô (y_hat_prophet)
  3. DataPreprocessor         : Encode, scale, tạo sliding window 3D cho LSTM

Luồng dữ liệu (Data Shape):
  CSV thô → DataFrame [N, cols] → ghép y_hat_prophet → scale features
  → sliding window → Tensor 3D [samples, lookback timesteps, 6 features]

Vector đặc trưng tại mỗi bước thời gian (6 cột):
  ["traffic_status", "holiday", "day_of_week", "hour", "weather", "y_hat_prophet"]
"""

import os
import warnings
import numpy as np
import pandas as pd
from typing import Tuple
from sklearn.preprocessing import MinMaxScaler, LabelEncoder
from prophet import Prophet

from config import LOOKBACK_STEPS, TRAIN_RATIO, FEATURE_COLUMNS, DATA_DIR

warnings.filterwarnings("ignore", category=FutureWarning)

TRANFFIC_DATASET = os.path.join(DATA_DIR, "tranffic_dataset")

# Bảng ánh xạ weather chuẩn — dùng chung cho cả training và prediction
# Đầu vào là string (từ CSV hoặc từ process_video), đầu ra là int
WEATHER_MAP = {
    "clear": 0, "sunny": 0,
    "clouds": 1, "cloudy": 1, "overcast": 1,
    "rain": 2, "rainy": 2, "drizzle": 2, "thunderstorm": 2,
    "mist": 3, "fog": 3, "haze": 3, "smoke": 3,
    "snow": 4, "snowy": 4,
}

# Ánh xạ label string từ process_video.py sang int
LABEL_MAP = {
    "empty": 0,
    "normal": 1,
    "crowded": 2,
}


def encode_weather(value) -> int:
    """Chuyển giá trị weather (string hoặc số) thành int theo WEATHER_MAP."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return int(value)
    if isinstance(value, str):
        return WEATHER_MAP.get(value.strip().lower(), 0)
    return 0


def encode_label(value) -> int:
    """Chuyển giá trị label (string hoặc số) thành int theo LABEL_MAP."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return int(value)
    if isinstance(value, str):
        return LABEL_MAP.get(value.strip().lower(), 0)
    return 0


# ======================================================================
# 1. ĐỌC & TIỀN XỬ LÝ DỮ LIỆU THÔ
# ======================================================================

def load_tranffic_data(file_path: str, chunk_size: int = 100000) -> pd.DataFrame:
    """
    Đọc CSV thô bằng chunking, downcast dtypes và resample về dạng Hourly.
    Trả về DataFrame gồm: date_time, holiday, day_of_week, hour, weather, traffic_status
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Đường dẫn {file_path} không tồn tại!")
    try:
        # Check columns to detect dataset type
        first_row = pd.read_csv(file_path, nrows=1)
        cols = first_row.columns.tolist()
        
        is_nyc_taxi = "pickup_datetime" in cols
        
        if is_nyc_taxi:
            usecols = ["pickup_datetime"]
        else:
            # Lấy thêm weather_main từ CSV thô
            desired = ["date_time", "holiday", "traffic_volume", "weather_main", "traffic_status"]
            usecols = [c for c in desired if c in cols]
            
        resampled_chunks = []
        
        # Kiểm tra xem CSV đã có sẵn traffic_status chưa
        has_traffic_status = "traffic_status" in cols
        has_weather_main = "weather_main" in cols
        
        print(f"[PREPROCESS] Đang nạp dữ liệu từ {file_path} (chunksize={chunk_size})...")
        for chunk in pd.read_csv(file_path, usecols=usecols, chunksize=chunk_size):
            if is_nyc_taxi:
                chunk["date_time"] = pd.to_datetime(chunk["pickup_datetime"])
                chunk["traffic_volume"] = 1.0
                chunk["holiday"] = 0
                chunk["weather"] = 0
                
                chunk.set_index("date_time", inplace=True)
                resampled_chunk = chunk.resample("h").agg({
                    "holiday": "max",
                    "traffic_volume": "sum",
                    "weather": "first",
                })
            else:
                chunk["date_time"] = pd.to_datetime(chunk["date_time"])
                
                # Xử lý traffic_volume (dùng tạm để quy đổi traffic_status)
                if "traffic_volume" in chunk.columns:
                    chunk["traffic_volume"] = chunk["traffic_volume"].astype(np.float32)
                else:
                    chunk["traffic_volume"] = 1.0
                    
                if "holiday" in chunk.columns:
                    valid_holiday = chunk["holiday"].notna()
                    is_not_none_str = ~chunk["holiday"].astype(str).str.strip().str.lower().isin(["none", ""])
                    chunk["holiday"] = (valid_holiday & is_not_none_str).astype(np.int32)
                else:
                    chunk["holiday"] = 0
                
                # Encode weather_main (string) → weather (int)
                if has_weather_main:
                    chunk["weather"] = chunk["weather_main"].apply(encode_weather).astype(np.int32)
                else:
                    chunk["weather"] = 0
                
                # Nếu CSV đã có traffic_status sẵn, giữ nguyên
                if has_traffic_status:
                    chunk["traffic_status"] = chunk["traffic_status"].astype(np.int32)

                # Resample chunk
                agg_dict = {
                    "holiday": "max",
                    "traffic_volume": "mean",
                    "weather": lambda x: x.mode().iloc[0] if not x.mode().empty else 0,
                }
                if has_traffic_status:
                    agg_dict["traffic_status"] = lambda x: x.mode().iloc[0] if not x.mode().empty else 0
                    
                chunk.set_index("date_time", inplace=True)
                resampled_chunk = chunk.resample("h").agg(agg_dict)
            
            resampled_chunks.append(resampled_chunk)
            
        print("[PREPROCESS] Hợp nhất các phân đoạn và resample toàn cục...")
        df = pd.concat(resampled_chunks)
        
        agg_dict_global = {
            "holiday": "max",
            "traffic_volume": "sum" if is_nyc_taxi else "mean",
            "weather": lambda x: x.mode().iloc[0] if not x.mode().empty else 0,
        }
        if has_traffic_status:
            agg_dict_global["traffic_status"] = lambda x: x.mode().iloc[0] if not x.mode().empty else 0

        df = df.groupby(df.index).agg(agg_dict_global).reset_index()
        
        df["day_of_week"] = df["date_time"].dt.day_of_week.astype(np.int32)
        df["hour"] = df["date_time"].dt.hour.astype(np.int32)
        
        df["traffic_volume"] = df["traffic_volume"].fillna(0).astype(np.float32)
        df["holiday"] = df["holiday"].fillna(0).astype(np.int32)
        df["weather"] = df["weather"].fillna(0).astype(np.int32)
        
        # Quy đổi traffic_volume → traffic_status (nếu CSV chưa có sẵn)
        if not has_traffic_status:
            conditions = [
                df["traffic_volume"] > 3000,
                df["traffic_volume"] > 1000,
            ]
            choices = [2, 1]
            df["traffic_status"] = np.select(conditions, choices, default=0).astype(np.int32)
        else:
            df["traffic_status"] = df["traffic_status"].fillna(0).astype(np.int32)
        
        # Trả về 6 cột cần thiết (không lấy traffic_volume)
        cols_out = ["date_time", "holiday", "day_of_week", "hour", "weather", "traffic_status"]
        return df[cols_out]
        
    except Exception as e:
        raise RuntimeError(f"Lỗi đọc file {file_path}: {str(e)}")

def load_and_split_tranffic_data(file_path: str, train_ratio: float = TRAIN_RATIO, chunk_size: int = 100000) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Đọc dữ liệu thô và chia thành tập train/test theo thời gian (ví dụ 80% train, 20% test).
    """
    df = load_tranffic_data(file_path, chunk_size=chunk_size)
    
    split_idx = int(len(df) * train_ratio)
    df_train = df.iloc[:split_idx].copy().reset_index(drop=True)
    df_test = df.iloc[split_idx:].copy().reset_index(drop=True)
    
    print(f"[PREPROCESS] Đã chia tập dữ liệu ({train_ratio*100}%/{round(100 - train_ratio*100)}%): Train={len(df_train)} dòng, Test={len(df_test)} dòng.")
    return df_train, df_test


# ======================================================================
# 2. PROPHET — TRÍCH XUẤT XU HƯỚNG VĨ MÔ
# ======================================================================

class ProphetTrendExtractor:
    """
    Dùng Facebook Prophet để phân tích chuỗi thời gian traffic_status,
    tách ra thành phần trend + seasonality → trả về y_hat_prophet.

    Luồng hoạt động:
      1. Chuyển dữ liệu sang format Prophet: ds (datetime), y (traffic_status)
      2. Tạo bảng ngày lễ Việt Nam cho Prophet
      3. FIT chỉ trên tập Train (tránh data leakage)
      4. PREDICT trên toàn bộ dataset → lấy cột yhat làm feature mới
    """

    def __init__(self, holidays_df: pd.DataFrame = None):
        self.model = None
        self.holidays_df = holidays_df
        self.is_fitted = False

    def _build_holidays_df(self, years: list) -> pd.DataFrame:
        """Tạo bảng ngày lễ VN theo chuẩn Prophet."""
        vn_holidays = []
        for year in years:
            vn_holidays.extend([
                {"holiday": "Tet_Duong_Lich", "ds": f"{year}-01-01"},
                {"holiday": "Giai_Phong", "ds": f"{year}-04-30"},
                {"holiday": "Quoc_Te_Lao_Dong", "ds": f"{year}-05-01"},
                {"holiday": "Quoc_Khanh", "ds": f"{year}-09-02"},
            ])
        holidays_df = pd.DataFrame(vn_holidays)
        holidays_df["ds"] = pd.to_datetime(holidays_df["ds"])
        holidays_df["lower_window"] = 0   # Không ảnh hưởng trước ngày lễ
        holidays_df["upper_window"] = 1   # Ảnh hưởng kéo dài 1 ngày sau
        return holidays_df

    def fit_predict_train(self, df_train: pd.DataFrame) -> np.ndarray:
        """
        Fit Prophet trên train, predict trên train.
        """
        # Chuyển sang format Prophet: ds = datetime, y = traffic_status
        df_prophet = pd.DataFrame({
            "ds": pd.to_datetime(df_train["date_time"]),
            "y": df_train["traffic_status"].values.astype(float),
        })

        # Tự tạo holidays nếu chưa truyền vào
        if self.holidays_df is None:
            years = df_prophet["ds"].dt.year.unique().tolist()
            self.holidays_df = self._build_holidays_df(years)

        # Khởi tạo Prophet: bật cả 3 loại seasonality + holidays
        self.model = Prophet(
            yearly_seasonality=True,
            weekly_seasonality=True,
            daily_seasonality=True,
            holidays=self.holidays_df,
            seasonality_mode="multiplicative",
        )

        print("[PROPHET] Đang huấn luyện trên tập Train...")
        self.model.fit(df_prophet)
        self.is_fitted = True

        # Predict trên tập train
        df_future = pd.DataFrame({"ds": df_prophet["ds"]})
        forecast = self.model.predict(df_future)

        y_hat_prophet = forecast["yhat"].values
        print(f"[PROPHET] Hoàn tất. Shape y_hat_prophet_train = {y_hat_prophet.shape}")

        return y_hat_prophet

    def predict_for_future(self, future_datetimes: pd.Series) -> np.ndarray:
        """
        Dùng Prophet đã fit để dự đoán xu hướng cho các thời điểm tương lai.
        Được gọi bởi predict_future() khi file mẫu chưa có cột y_hat_prophet.

        Args:
            future_datetimes: Series datetime của các mốc thời gian tương lai

        Returns:
            np.ndarray: Giá trị yhat cho từng mốc thời gian
        """
        if not self.is_fitted:
            raise RuntimeError("[PROPHET] Model chưa được fit! Gọi fit_predict() trước.")

        df_future = pd.DataFrame({"ds": pd.to_datetime(future_datetimes)})
        forecast = self.model.predict(df_future)
        return forecast["yhat"].values


# ======================================================================
# 3. DATA PREPROCESSOR — ENCODE, SCALE, SLIDING WINDOW
# ======================================================================

class DataPreprocessor:
    """
    Tiền xử lý dữ liệu trước khi đưa vào LSTM.

    Luồng hoạt động:
      1. prepare_features(): Encode weather (LabelEncoder), ghép y_hat_prophet
      2. split_and_scale():  Chia train/test theo thời gian, scale bằng MinMaxScaler
                             (fit trên train, transform trên test → tránh data leakage)
      3. create_sliding_windows(): Cắt dữ liệu 2D thành tensor 3D cho LSTM

    Sliding Window hoạt động như sau (lookback=6):
      ┌──────────────────────────────────┐
      │ t=0  t=1  t=2  t=3  t=4  t=5     │ → nhãn tại t=6
      │ t=1  t=2  t=3  t=4  t=5  t=6     │ → nhãn tại t=7
      │ t=2  t=3  t=4  t=5  t=6  t=7     │ → nhãn tại t=8
      │ ...                              │
      └──────────────────────────────────┘
      → Output shape: [số_mẫu, 6 timesteps, 6 features]

    Nhãn y = cột traffic_status tại thời điểm t+lookback (bước tiếp theo cần dự đoán).
    """

    def __init__(self, lookback_steps: int = LOOKBACK_STEPS):
        self.lookback_steps = lookback_steps
        self.feature_scaler = MinMaxScaler(feature_range=(0, 1))
        self.feature_columns = FEATURE_COLUMNS

    def prepare_features(
        self,
        df: pd.DataFrame,
        y_hat_prophet: np.ndarray,
        is_train: bool = True
    ) -> pd.DataFrame:
        """
        Ghép y_hat_prophet vào DataFrame và xử lý cột thời tiết.
        """
        df_processed = df.copy()

        # Ghép kết quả Prophet
        df_processed["y_hat_prophet"] = y_hat_prophet

        # Khởi tạo mặc định cột weather nếu dữ liệu CSV gốc không có
        if "weather" not in df_processed.columns:
            df_processed["weather"] = 0

        print(f"[PREPROCESS] Feature columns: {self.feature_columns}")

        return df_processed

    def fit_scale(
        self,
        df_processed: pd.DataFrame,
    ) -> Tuple[np.ndarray, np.ndarray]:
        X_all = df_processed[self.feature_columns].values
        y_all = df_processed["traffic_status"].values

        X_scaled = self.feature_scaler.fit_transform(X_all)
        print(f"[PREPROCESS] Train size: {len(X_scaled)}")
        return X_scaled, y_all

    def transform_scale(
        self,
        df_processed: pd.DataFrame,
    ) -> Tuple[np.ndarray, np.ndarray]:
        X_all = df_processed[self.feature_columns].values
        y_all = df_processed["traffic_status"].values

        X_scaled = self.feature_scaler.transform(X_all)
        print(f"[PREPROCESS] Test size: {len(X_scaled)}")
        return X_scaled, y_all

    def create_tf_dataset(
        self,
        X_scaled: np.ndarray,
        y: np.ndarray,
        batch_size: int = 32,
        shuffle: bool = False
    ):
        """
        Tạo tf.data.Dataset sử dụng timeseries_dataset_from_array để tránh tràn RAM
        cho dữ liệu lớn thay vì cắt cửa sổ Numpy tĩnh.
        """
        import tensorflow as tf
        
        # data: bỏ phần tử cuối cùng để khớp với targets (được dịch đi lookback_steps)
        # targets: bắt đầu từ lookback_steps đến hết
        dataset = tf.keras.utils.timeseries_dataset_from_array(
            data=X_scaled[:-1],
            targets=y[self.lookback_steps:],
            sequence_length=self.lookback_steps,
            sequence_stride=1,
            shuffle=shuffle,
            batch_size=batch_size,
        )
        return dataset

    def scale_single_window(self, window_raw: np.ndarray) -> np.ndarray:
        """
        Scale một cửa sổ đơn lẻ bằng scaler đã fit sẵn.
        Dùng trong predict_future() để scale từng bước autoregressive.

        Args:
            window_raw: shape [lookback, 6 features] — chưa scale

        Returns:
            window_scaled: shape [lookback, 6 features] — đã scale
        """
        # feature_scaler.transform() yêu cầu input 2D [n_samples, n_features]
        # window_raw đã có shape [6, 6] nên transform trực tiếp được
        return self.feature_scaler.transform(window_raw)
