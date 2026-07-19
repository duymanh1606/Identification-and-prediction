"""
visualize.py — Trực quan hóa kết quả pipeline và dự đoán tương lai

Gồm 5 biểu đồ:
  1. Training History      : Loss và Accuracy qua các epoch
  2. Confusion Matrix      : Ma trận nhầm lẫn 3×3
  3. Prediction Timeline   : So sánh nhãn thực tế vs dự đoán (200 điểm đầu test)
  4. Prophet Trend          : Xu hướng Prophet vs giá trị thực + phần dư
  5. Future 24h Congestion  : Biểu đồ đường tỉ lệ tắc đường trong 24 giờ tương lai
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # Backend không cần GUI — lưu file ảnh trực tiếp
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import confusion_matrix

from config import FIGURES_DIR


CLASS_NAMES = ["0: Vắng", "1: Bình thường", "2: Tắc đường"]


def _ensure_dir():
    """Tạo thư mục figures nếu chưa tồn tại."""
    os.makedirs(FIGURES_DIR, exist_ok=True)


# ======================================================================
# 1. TRAINING HISTORY — Loss & Accuracy qua các epoch
# ======================================================================

def plot_training_history(history):
    """Vẽ đường cong Loss và Accuracy (train vs validation)."""
    _ensure_dir()
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    axes[0].plot(history.history["loss"], label="Train Loss", linewidth=2)
    axes[0].plot(history.history["val_loss"], label="Val Loss", linewidth=2)
    axes[0].set_title("Loss qua các Epoch", fontsize=14, fontweight="bold")
    axes[0].set_xlabel("Epoch")
    axes[0].set_ylabel("Loss")
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)

    axes[1].plot(history.history["accuracy"], label="Train Accuracy", linewidth=2)
    axes[1].plot(history.history["val_accuracy"], label="Val Accuracy", linewidth=2)
    axes[1].set_title("Accuracy qua các Epoch", fontsize=14, fontweight="bold")
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("Accuracy")
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)

    plt.tight_layout()
    path = os.path.join(FIGURES_DIR, "hybrid_training_history.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[VIS] Đã lưu training history → {path}")


# ======================================================================
# 2. CONFUSION MATRIX — Ma trận nhầm lẫn 3×3
# ======================================================================

def plot_confusion_matrix(y_true: np.ndarray, y_pred: np.ndarray):
    """Vẽ Confusion Matrix dạng heatmap."""
    _ensure_dir()
    cm = confusion_matrix(y_true, y_pred)
    fig, ax = plt.subplots(figsize=(8, 6))
    sns.heatmap(
        cm, annot=True, fmt="d", cmap="Blues",
        xticklabels=CLASS_NAMES,
        yticklabels=CLASS_NAMES,
        ax=ax,
    )
    ax.set_xlabel("Dự đoán", fontsize=12)
    ax.set_ylabel("Thực tế", fontsize=12)
    ax.set_title("Confusion Matrix - Hybrid Prophet + LSTM", fontsize=14, fontweight="bold")

    plt.tight_layout()
    path = os.path.join(FIGURES_DIR, "hybrid_confusion_matrix.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[VIS] Đã lưu confusion matrix → {path}")


# ======================================================================
# 3. PREDICTION TIMELINE — So sánh Ground truth vs Predicted (200 điểm)
# ======================================================================

def plot_prediction_timeline(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    n_points: int = 200,
):
    """
    Vẽ biểu đồ đường so sánh nhãn thực tế vs nhãn dự đoán.
    Mục đích: kiểm tra trực quan độ tin cậy của quy luật đã học
    trên 200 điểm đầu tiên của tập Test.
    """
    _ensure_dir()
    n = min(n_points, len(y_true))
    fig, ax = plt.subplots(figsize=(16, 4))

    ax.plot(range(n), y_true[:n], label="Thực tế (Ground truth)",
            alpha=0.8, linewidth=1.5, marker="o", markersize=3)
    ax.plot(range(n), y_pred[:n], label="Dự đoán (One-step-ahead)",
            alpha=0.8, linewidth=1.5, marker="x", markersize=3)
    ax.set_yticks([0, 1, 2])
    ax.set_yticklabels(CLASS_NAMES)
    ax.set_xlabel("Thời điểm (index)")
    ax.set_title(
        f"So sánh Ground Truth vs Dự Đoán ({n} điểm đầu tiên — tập Test)",
        fontsize=14, fontweight="bold",
    )
    ax.legend()
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    path = os.path.join(FIGURES_DIR, "hybrid_prediction_timeline.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[VIS] Đã lưu prediction timeline → {path}")


# ======================================================================
# 4. PROPHET TREND — Xu hướng Prophet vs giá trị thực
# ======================================================================

def plot_prophet_trend(df: pd.DataFrame, y_hat_prophet: np.ndarray):
    """Vẽ giá trị thực vs dự báo Prophet, và phần dư (residual)."""
    _ensure_dir()
    fig, axes = plt.subplots(2, 1, figsize=(16, 8), sharex=True)

    # Biểu đồ trên: thực tế vs Prophet
    axes[0].plot(df["date_time"], df["traffic_status"], label="Thực tế", alpha=0.7, linewidth=0.5)
    axes[0].plot(df["date_time"], y_hat_prophet, label="Prophet (ŷ)", alpha=0.8, linewidth=0.5, color="red")
    axes[0].set_ylabel("Traffic Status (0/1/2)")
    axes[0].set_title("Prophet: Giá trị thực vs Dự báo xu hướng")
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)

    # Biểu đồ dưới: phần dư
    residual = df["traffic_status"].values - y_hat_prophet
    axes[1].plot(df["date_time"], residual, alpha=0.6, linewidth=0.5, color="green")
    axes[1].axhline(y=0, color="black", linestyle="--", linewidth=0.8)
    axes[1].set_ylabel("Residual (Thực tế - ŷ)")
    axes[1].set_xlabel("Datetime")
    axes[1].set_title("Phần dư (Residual) sau Prophet")
    axes[1].grid(True, alpha=0.3)

    plt.tight_layout()
    path = os.path.join(FIGURES_DIR, "prophet_trend_vs_actual.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[VIS] Đã lưu biểu đồ Prophet → {path}")


# ======================================================================
# 5. FUTURE 24H CONGESTION — Biểu đồ tỉ lệ tắc đường 24 giờ tương lai
# ======================================================================

def plot_future_24h_congestion(df_result: pd.DataFrame):
    """
    Vẽ biểu đồ đường thể hiện xác suất tắc đường (P_tắc) và nhãn dự đoán
    cho 24 giờ tương lai.

    Biểu đồ gồm 2 phần:
      - Trên: Đường xác suất tắc đường (prob_tac) theo giờ,
              tô màu nền theo mức nguy hiểm.
      - Dưới: Nhãn dự đoán (0/1/2) theo giờ, dạng step plot.

    Args:
        df_result: DataFrame 24 dòng từ predict_future_24h().
                   Cần có cột: hour, prob_tac, prob_binh_thuong,
                   prob_vang, predicted_label, date_time.
    """
    _ensure_dir()

    hours = df_result["hour"].values
    prob_tac = df_result["prob_tac"].values
    prob_bt = df_result["prob_binh_thuong"].values
    prob_vang = df_result["prob_vang"].values
    pred_labels = df_result["predicted_label"].values

    # Tạo nhãn trục X: "HH:00"
    x_labels = [f"{int(h):02d}:00" for h in hours]
    x_pos = np.arange(len(hours))

    fig, axes = plt.subplots(2, 1, figsize=(16, 8), gridspec_kw={"height_ratios": [3, 1]})

    # ── Biểu đồ trên: 3 đường xác suất ──
    ax1 = axes[0]

    # Vẽ 3 đường xác suất cho từng nhãn
    ax1.plot(x_pos, prob_tac, color="#e74c3c", linewidth=2.5, marker="o",
             markersize=6, label="P(Tắc đường)", zorder=5)
    ax1.plot(x_pos, prob_bt, color="#f39c12", linewidth=2, marker="s",
             markersize=5, label="P(Bình thường)", alpha=0.8, zorder=4)
    ax1.plot(x_pos, prob_vang, color="#27ae60", linewidth=2, marker="^",
             markersize=5, label="P(Vắng)", alpha=0.8, zorder=4)

    # Tô nền theo mức nguy hiểm dựa trên P(Tắc)
    ax1.fill_between(x_pos, 0, prob_tac, alpha=0.15, color="#e74c3c")

    # Đường ngưỡng cảnh báo
    ax1.axhline(y=0.5, color="gray", linestyle="--", linewidth=1, alpha=0.6, label="Ngưỡng 50%")

    ax1.set_ylabel("Xác suất (%)", fontsize=12)
    ax1.set_title("Dự Đoán Xác Suất Giao Thông — 24 Giờ Tương Lai",
                   fontsize=14, fontweight="bold")
    ax1.set_ylim(-0.05, 1.05)
    ax1.set_xlim(-0.5, len(hours) - 0.5)
    ax1.set_xticks(x_pos)
    ax1.set_xticklabels(x_labels, rotation=45, ha="right", fontsize=9)
    ax1.legend(loc="upper right", fontsize=10)
    ax1.grid(True, alpha=0.3)

    # ── Biểu đồ dưới: Nhãn dự đoán dạng step + thanh màu ──
    ax2 = axes[1]

    # Tạo màu cho từng nhãn
    color_map = {0: "#27ae60", 1: "#f39c12", 2: "#e74c3c"}
    bar_colors = [color_map[l] for l in pred_labels]

    ax2.bar(x_pos, pred_labels + 0.3, color=bar_colors, alpha=0.7, width=0.8, edgecolor="white")

    ax2.set_yticks([0, 1, 2])
    ax2.set_yticklabels(["Vắng", "BT", "Tắc"], fontsize=10)
    ax2.set_ylabel("Nhãn", fontsize=11)
    ax2.set_xlabel("Giờ trong ngày", fontsize=12)
    ax2.set_xlim(-0.5, len(hours) - 0.5)
    ax2.set_xticks(x_pos)
    ax2.set_xticklabels(x_labels, rotation=45, ha="right", fontsize=9)
    ax2.grid(True, axis="y", alpha=0.3)

    plt.tight_layout()
    path = os.path.join(FIGURES_DIR, "future_24h_congestion.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()

    # ── Thống kê tỉ lệ tắc ──
    n_tac = int(np.sum(pred_labels == 2))
    pct_tac = n_tac / len(pred_labels) * 100

    print(f"[VIS] Đã lưu biểu đồ tỉ lệ tắc 24h → {path}")
    print(f"[VIS] Tỉ lệ tắc đường: {n_tac}/24 giờ ({pct_tac:.1f}%)")


# ======================================================================
# HELPER — Gọi tất cả biểu đồ pipeline
# ======================================================================

def generate_all_figures(history, y_true, y_pred, df, y_hat_prophet):
    """Gọi 4 hàm vẽ biểu đồ pipeline một lượt."""
    plot_training_history(history)
    plot_confusion_matrix(y_true, y_pred)
    plot_prediction_timeline(y_true, y_pred)
    plot_prophet_trend(df, y_hat_prophet)
