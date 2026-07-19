"""
model.py — Kiến trúc LSTM Multi-class cho phân loại giao thông 3 lớp

Luồng xử lý (Input: Tensor 3D [batch_size, 6 timesteps, 6 features]):
  1. LSTM Layer 1 (128 units, return_sequences=True):
     → Xử lý toàn bộ chuỗi thời gian, xuất hidden state cho mỗi timestep.
     → Output shape: [batch_size, 6, 128]
  2. Dropout 1 (0.3): Chống overfitting.
  3. LSTM Layer 2 (64 units, return_sequences=False):
     → Tổng hợp thông tin, xuất hidden state tại timestep cuối.
     → Output shape: [batch_size, 64]
  4. Dropout 2 (0.3) → BatchNormalization: Chuẩn hóa phân phối.
  5. Dense Hidden (32 units, ReLU) → Dropout 3: Trích xuất đặc trưng phi tuyến.
  6. Dense Output (3 units, Softmax): Xác suất cho 3 lớp (0: Vắng, 1: BT, 2: Tắc).
"""

import os
import numpy as np
from typing import Tuple

import tensorflow as tf
from tensorflow.keras.models import Sequential, load_model
from tensorflow.keras.layers import LSTM, Dense, Dropout, BatchNormalization
from tensorflow.keras.optimizers import Adam

from config import (
    NUM_CLASSES, LSTM_UNITS_1, LSTM_UNITS_2,
    DROPOUT_RATE, LEARNING_RATE, SAVE_MODELS_DIR,
)

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"


class LSTMMultiClassifier:
    """
    Mạng LSTM phân loại trạng thái giao thông thành 3 lớp.

    Input shape : (timesteps=6, num_features=6)
    Output shape: (3,) — xác suất softmax cho 3 nhãn [0, 1, 2]
    """

    def __init__(
        self,
        input_shape: Tuple[int, int],
        num_classes: int = NUM_CLASSES,
        lstm_units_1: int = LSTM_UNITS_1,
        lstm_units_2: int = LSTM_UNITS_2,
        dropout_rate: float = DROPOUT_RATE,
        learning_rate: float = LEARNING_RATE,
    ):
        # input_shape = (timesteps, num_features) = (6, 6)
        self.input_shape = input_shape
        self.num_classes = num_classes
        self.model = self._build_model(
            lstm_units_1, lstm_units_2, dropout_rate, learning_rate
        )
        self.history = None

    def _build_model(
        self,
        lstm_units_1: int,
        lstm_units_2: int,
        dropout_rate: float,
        learning_rate: float,
    ) -> Sequential:
        """
        Xây dựng kiến trúc mạng LSTM 2 lớp.

        Kiến trúc:
          Input [batch, 6, 6]
            → LSTM(128, return_seq=True)  → [batch, 6, 128]
            → Dropout(0.3)
            → LSTM(64, return_seq=False)  → [batch, 64]
            → Dropout(0.3)
            → BatchNorm
            → Dense(32, ReLU) → Dropout(0.2)
            → Dense(3, Softmax) → [batch, 3]
        """
        model = Sequential([
            # LSTM lớp 1: return_sequences=True để truyền output cho LSTM lớp 2
            LSTM(
                units=lstm_units_1,
                return_sequences=True,
                input_shape=self.input_shape,
                name="lstm_layer_1",
            ),
            Dropout(dropout_rate, name="dropout_1"),

            # LSTM lớp 2: return_sequences=False → chỉ lấy output tại timestep cuối
            LSTM(
                units=lstm_units_2,
                return_sequences=False,
                name="lstm_layer_2",
            ),
            Dropout(dropout_rate, name="dropout_2"),

            # Batch Normalization: ổn định gradient, tăng tốc hội tụ
            BatchNormalization(name="batch_norm"),

            # Dense ẩn: trích xuất đặc trưng phi tuyến
            Dense(32, activation="relu", name="dense_hidden"),
            Dropout(dropout_rate * 0.66, name="dropout_3"),

            # Output: Softmax cho multi-class 3 lớp
            # Xuất ra vector xác suất [p_vắng, p_bình_thường, p_tắc_đường]
            Dense(
                self.num_classes,
                activation="softmax",
                name="output_softmax",
            ),
        ])

        # Loss function: sparse_categorical_crossentropy cho nhãn integer (0, 1, 2)
        # Không cần one-hot encode nhãn y
        model.compile(
            optimizer=Adam(learning_rate=learning_rate),
            loss="sparse_categorical_crossentropy",
            metrics=["accuracy"],
        )

        model.summary()
        return model



    def predict_single(self, X_single: np.ndarray) -> Tuple[int, np.ndarray]:
        """
        Dự đoán cho 1 sample duy nhất (dùng trong autoregressive predict_future).

        Args:
            X_single: shape [6, 6] — 1 cửa sổ duy nhất (chưa expand_dims)

        Returns:
            predicted_label: int — nhãn dự đoán (0, 1, 2)
            probabilities:   shape [3] — xác suất softmax
        """
        # LSTM yêu cầu input 3D: [batch_size, timesteps, features]
        # expand_dims thêm chiều batch: [6, 6] → [1, 6, 6]
        X_batch = np.expand_dims(X_single, axis=0)  # shape: [1, 6, 6]
        y_prob = self.model.predict(X_batch, verbose=0)  # shape: [1, 3]
        predicted_label = int(np.argmax(y_prob[0]))       # scalar int
        return predicted_label, y_prob[0]

    def save_model(self, filepath: str = None):
        """Lưu model dạng .keras (TensorFlow SavedModel)."""
        if filepath is None:
            os.makedirs(SAVE_MODELS_DIR, exist_ok=True)
            filepath = os.path.join(SAVE_MODELS_DIR, "hybrid_prophet_lstm.keras")
        self.model.save(filepath)
        print(f"[LSTM] Đã lưu mô hình → {filepath}")

    @staticmethod
    def load_from_file(filepath: str) -> "LSTMMultiClassifier":
        """
        Load model đã lưu từ file .keras.

        Returns:
            LSTMMultiClassifier với model đã được khôi phục
        """
        loaded_keras_model = load_model(filepath)
        # Lấy input_shape từ model đã load: (timesteps, features)
        input_shape = loaded_keras_model.input_shape[1:]  # bỏ batch_size
        instance = LSTMMultiClassifier.__new__(LSTMMultiClassifier)
        instance.input_shape = input_shape
        instance.num_classes = loaded_keras_model.output_shape[-1]
        instance.model = loaded_keras_model
        instance.history = None
        print(f"[LSTM] Đã load mô hình từ {filepath}")
        print(f"[LSTM] Input shape: {input_shape}, Output classes: {instance.num_classes}")
        return instance
