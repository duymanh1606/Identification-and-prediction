"""
train.py — Huấn luyện mô hình LSTM

Luồng hoạt động:
  1. Khởi tạo LSTMMultiClassifier từ model.py
  2. Cấu hình callbacks:
     - EarlyStopping: dừng nếu val_loss không giảm sau 10 epoch
     - ReduceLROnPlateau: giảm learning rate nếu val_loss stagnate 5 epoch
  3. Huấn luyện model.fit() với validation data
  4. Trả về model đã train và history để vẽ biểu đồ

Input shapes:
  X_train: [samples, 6 timesteps, 6 features]
  y_train: [samples] — nhãn integer (0, 1, 2)
"""

import os
import numpy as np
import tensorflow as tf
from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau, ModelCheckpoint

from model import LSTMMultiClassifier
from config import EPOCHS, BATCH_SIZE, SAVE_MODELS_DIR


def train_lstm(
    train_dataset: tf.data.Dataset,
    val_dataset: tf.data.Dataset,
    epochs: int = EPOCHS,
) -> tuple:
    """
    Huấn luyện LSTM sử dụng tf.data.Dataset (chống tràn RAM) và trả về (model, history).
    """
    # Lấy 1 batch để xác định input_shape: (batch_size, timesteps, features)
    for batch_x, _ in train_dataset.take(1):
        input_shape = (batch_x.shape[1], batch_x.shape[2])
        break

    lstm_model = LSTMMultiClassifier(input_shape=input_shape)

    os.makedirs(SAVE_MODELS_DIR, exist_ok=True)
    checkpoint_path = os.path.join(SAVE_MODELS_DIR, "hybrid_prophet_lstm.keras")

    callbacks = [
        EarlyStopping(
            monitor="val_loss",
            patience=10,
            restore_best_weights=True,
            verbose=1,
        ),
        ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.5,
            patience=5,
            min_lr=1e-6,
            verbose=1,
        ),
        ModelCheckpoint(
            filepath=checkpoint_path,
            monitor="val_loss",
            save_best_only=True,
            verbose=1,
        )
    ]

    print(f"\n{'=' * 60}")
    print(f"[LSTM] Bắt đầu huấn luyện...")
    print(f"[LSTM] Input shape  : {input_shape}")
    print(f"[LSTM] Epochs       : {epochs}")
    print(f"{'=' * 60}\n")

    history = lstm_model.model.fit(
        train_dataset,
        validation_data=val_dataset,
        epochs=epochs,
        callbacks=callbacks,
        verbose=1,
    )

    lstm_model.history = history
    return lstm_model, history

