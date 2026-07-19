"""
pipeline.py — Điều phối luồng huấn luyện và dự đoán tương lai

Gồm 2 công đoạn chính:
1. run_pipeline(): Huấn luyện mô hình Hybrid Prophet + LSTM từ dữ liệu CSV.
2. predict_future_24h(): Dự đoán tự động 24h tương lai bằng cơ chế cuốn chiếu.
"""

import numpy as np
import pandas as pd
import sys
from datetime import timedelta
from typing import Dict, Any
import os
import argparse
import pickle
from sklearn.metrics import classification_report, accuracy_score

from config import (
    LOOKBACK_STEPS, TRAIN_RATIO, EPOCHS, BATCH_SIZE,
    NUM_CLASSES, DATA_DIR, FEATURE_COLUMNS, SAVE_MODELS_DIR
)
from processing import load_tranffic_data, load_and_split_tranffic_data, ProphetTrendExtractor, DataPreprocessor
from train import train_lstm
from visualize import generate_all_figures, plot_future_24h_congestion
from model import LSTMMultiClassifier

TRAFFIC_DATASET = os.path.join(DATA_DIR, "tranffic_dataset")
SAMPLE = os.path.join(DATA_DIR, "sample.csv")

# ======================================================================
# CÔNG ĐOẠN 1: run_pipeline() — LUỒNG TỰ ĐỘNG TỪ ĐẦU ĐẾN CUỐI
# ======================================================================

def run_pipeline(
    train_csv_path: str = None,
    test_csv_path: str = None,
    lookback_steps: int = LOOKBACK_STEPS,
    epochs: int = EPOCHS,
    batch_size: int = BATCH_SIZE,
    save_model: bool = True,
    plot_results: bool = True,
) -> Dict[str, Any]:
    """
    Chạy luồng huấn luyện: Đọc dữ liệu Train/Test → Xử lý → Train → Đánh giá.
    Tách biệt Train và Test để tránh tràn RAM.
    """
    import gc
    print("=" * 60)
    print("  HYBRID PROPHET + LSTM PIPELINE")
    print("=" * 60)

    if train_csv_path is None:
        train_csv_path = os.path.join(DATA_DIR, "tranffic_dataset")

    # 1. Đọc và chia dữ liệu Train/Test
    print(f"[1/7] Đọc dữ liệu từ: {train_csv_path} và chia train/test...")
    df_train, df_test = load_and_split_tranffic_data(train_csv_path, train_ratio=TRAIN_RATIO)

    # 2. Dự báo xu hướng bằng Prophet trên tập Train
    print(f"[2/7] Trích xuất xu hướng bằng Prophet trên tập Train...")
    prophet_extractor = ProphetTrendExtractor()
    y_hat_prophet_train = prophet_extractor.fit_predict_train(df_train)

    # 3. Tiền xử lý các đặc trưng cho Train
    print(f"[3/7] Tiền xử lý đặc trưng Train...")
    preprocessor = DataPreprocessor(lookback_steps=lookback_steps)
    df_train_processed = preprocessor.prepare_features(df_train, y_hat_prophet_train, is_train=True)

    # Tiền xử lý (Scale) dữ liệu Train
    X_train_scaled, y_train_raw = preprocessor.fit_scale(df_train_processed)

    # Giải phóng bộ nhớ
    del df_train
    del df_train_processed
    del y_hat_prophet_train
    gc.collect()

    print(f"[4/7] Tạo Generator (tf.data.Dataset) cho Train...")
    train_dataset = preprocessor.create_tf_dataset(X_train_scaled, y_train_raw, batch_size=batch_size, shuffle=True)
    del X_train_scaled
    del y_train_raw
    gc.collect()

    # Xử lý tập Test (đã được đọc và chia ở Bước 1)
    print(f"[*] Đang xử lý tập Test...")

    print(f"[*] Trích xuất xu hướng bằng Prophet trên tập Test...")
    y_hat_prophet_test = prophet_extractor.predict_for_future(df_test["date_time"])

    print(f"[*] Tiền xử lý đặc trưng Test...")
    df_test_processed = preprocessor.prepare_features(df_test, y_hat_prophet_test, is_train=False)

    df_test_for_plot = df_test.copy()
    y_hat_prophet_test_for_plot = y_hat_prophet_test.copy()

    X_test_scaled, y_test_raw = preprocessor.transform_scale(df_test_processed)

    del df_test
    del df_test_processed
    del y_hat_prophet_test
    gc.collect()

    print(f"[*] Tạo Generator (tf.data.Dataset) cho Test...")
    test_dataset = preprocessor.create_tf_dataset(X_test_scaled, y_test_raw, batch_size=batch_size, shuffle=False)
    y_test_true = y_test_raw[lookback_steps:]
    
    del X_test_scaled
    del y_test_raw
    gc.collect()

    # 5. Huấn luyện mô hình LSTM
    print(f"[5/7] Huấn luyện mô hình LSTM gốc...")
    lstm_model, history = train_lstm(
        train_dataset=train_dataset,
        val_dataset=test_dataset,
        epochs=epochs,
    )



    # 6. Đánh giá mô hình
    print(f"[6/7] Đánh giá trên tập Test...")
    y_prob = lstm_model.model.predict(test_dataset)
    y_pred = np.argmax(y_prob, axis=1)
    
    accuracy = accuracy_score(y_test_true, y_pred)
    
    print(f"\nACCURACY: {accuracy:.4f}")
    target_names = ["0: Vắng", "1: Bình thường", "2: Tắc đường"]
    print(classification_report(y_test_true, y_pred, labels=[0, 1, 2], target_names=target_names, zero_division=0))

    # 7. Trực quan hóa và lưu mô hình
    if plot_results:
        print(f"[7/7] Đang vẽ biểu đồ kết quả...")
        generate_all_figures(
            history, y_test_true, y_pred,
            df_test_for_plot.iloc[lookback_steps:],
            y_hat_prophet_test_for_plot[lookback_steps:]
        )

    if save_model:
        lstm_model.save_model()
        state_path = os.path.join(SAVE_MODELS_DIR, "pipeline_state.pkl")
        with open(state_path, "wb") as f:
            pickle.dump({
                "prophet_extractor": prophet_extractor,
                "preprocessor": preprocessor,
            }, f)
        print(f"[PIPELINE] Đã lưu pipeline state → {state_path}")

    results = {
        "model": lstm_model,
        "prophet_extractor": prophet_extractor,
        "preprocessor": preprocessor,
        "history": history,
        "y_true": y_test_true,
        "y_pred": y_pred,
        "y_prob": y_prob,
        "accuracy": accuracy,
    }

    print("✓ PIPELINE HOÀN TẤT!")
    return results


# ======================================================================
# CÔNG ĐOẠN 2: predict_future_24h() — DỰ ĐOÁN 24 GIỜ TỰ ĐỘNG
# ======================================================================

def predict_future(
    results: Dict[str, Any],
    lookback_steps: int = LOOKBACK_STEPS,
    n_future: int = 24,
    video_data: list = None,
) -> pd.DataFrame:
    """
    Dự đoán tương lai bằng cơ chế cuốn chiếu, tự sinh mốc thời gian từ dữ liệu cũ
    hoặc từ kết quả của process_video.py.
    """
    LABEL_NAMES = {0: "Vắng", 1: "Bình thường", 2: "Tắc đường"}

    print("\n" + "=" * 60)
    print(f"  DỰ ĐOÁN {n_future} GIỜ TƯƠNG LAI (AUTOREGRESSIVE)")
    print("=" * 60)

    lstm_model = results["model"]
    preprocessor = results["preprocessor"]
    prophet_ext = results["prophet_extractor"]
    
    # 1. Lấy dữ liệu mồi
    if video_data is None or len(video_data) == 0:
        raise ValueError("Yêu cầu phải có dữ liệu video (video_data) để thực hiện dự đoán, hệ thống không dùng dữ liệu cũ.")

    print("[1/5] Khởi tạo dữ liệu mồi từ kết quả process_video.py...")
    from datetime import datetime
    from processing import encode_weather, encode_label
    now = datetime.now()
    
    # Đảm bảo đủ số lượng lookback_steps
    if len(video_data) < lookback_steps:
        pad_len = lookback_steps - len(video_data)
        video_data = [video_data[0]] * pad_len + video_data
    else:
        video_data = video_data[-lookback_steps:]

    seed_rows = []
    for pt in video_data:
        dt = now.replace(hour=pt.get('hour', 0), minute=pt.get('minute', 0), second=pt.get('second', 0), microsecond=0)
            
        seed_rows.append({
            "date_time": dt,
            "traffic_status": encode_label(pt.get('label', 0)),
            "holiday": int(pt.get('is_holiday', 0)),
            "day_of_week": dt.weekday(),
            "hour": pt.get('hour', 0),
            "weather": encode_weather(pt.get('weather', 0)),
            "y_hat_prophet": 0.0,
        })
        
    df_seed = pd.DataFrame(seed_rows)
    df_seed["y_hat_prophet"] = prophet_ext.predict_for_future(df_seed["date_time"])

    last_datetime = pd.to_datetime(df_seed["date_time"].iloc[-1])
    last_weather = df_seed["weather"].iloc[-1] if "weather" in df_seed.columns else 0

    # 2. Khởi tạo mốc thời gian tương lai
    print(f"[2/5] Sinh {n_future} mốc thời gian tương lai...")
    future_rows = []
    for h in range(1, n_future + 1):
        future_dt = last_datetime + timedelta(hours=h)
        future_rows.append({
            "date_time": future_dt,
            "holiday": 0,
            "day_of_week": future_dt.weekday(),
            "hour": future_dt.hour,
            "weather": last_weather,
            "traffic_status": 0,
            "y_hat_prophet": 0.0,
        })
    df_future = pd.DataFrame(future_rows)
    df_future["y_hat_prophet"] = prophet_ext.predict_for_future(df_future["date_time"])

    # 3. Ghép mồi và tương lai
    print("[3/5] Chuẩn bị ma trận đặc trưng...")
    seed_matrix = df_seed[FEATURE_COLUMNS].values.astype(np.float64)
    future_matrix = df_future[FEATURE_COLUMNS].values.astype(np.float64)
    feature_matrix = np.vstack([seed_matrix, future_matrix])
    n_total = len(feature_matrix)

    # 4. Dự đoán cuốn chiếu (Autoregressive loop)
    print(f"[4/5] Chạy dự đoán cuốn chiếu ({n_future} bước)...")
    pred_labels = []
    pred_probs_all = []

    for step in range(n_future):
        start_idx = step
        end_idx = step + lookback_steps
        
        window_raw = feature_matrix[start_idx:end_idx].copy()

        # ── Scale bằng MinMaxScaler đã fit từ pipeline ──
        # Scaler đã fit trên toàn bộ dữ liệu train, nên transform ở đây
        # sẽ chuẩn hóa window về cùng thang đo
        # window_scaled shape: [6, 6] (giá trị ≈ [0, 1])
        window_scaled = preprocessor.scale_single_window(window_raw)

        # ── Đưa vào LSTM dự đoán ──
        # predict_single() tự expand_dims: [6, 6] → [1, 6, 6]
        # LSTM xuất softmax [1, 3] → argmax → nhãn integer
        predicted_label, pred_probs = lstm_model.predict_single(window_scaled)

        # Lưu kết quả
        pred_labels.append(predicted_label)
        pred_probs_all.append(pred_probs.copy())

        # ── CẬP NHẬT CUỐN CHIẾU (bước then chốt) ──
        # Ghi nhãn vừa dự đoán vào feature_matrix tại vị trí end_idx
        # → traffic_status là CỘT ĐẦU TIÊN (index 0) trong FEATURE_COLUMNS
        # → Các cột còn lại (holiday, day_of_week, hour, prophet) ĐÃ CÓ SẴN
        #   vì đã được tự sinh ở Bước 2
        # → Ở bước tiếp theo, cửa sổ sẽ trượt sang phải 1 ô, bao gồm dòng này
        if end_idx < n_total:
            feature_matrix[end_idx, 0] = predicted_label

        # Log kết quả từng bước
        hour_val = int(feature_matrix[end_idx, 3])   # cột hour = index 3
        dow_val = int(feature_matrix[end_idx, 2])     # cột day_of_week = index 2
        dow_names = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]
        print(f"  {step + 1:>5} │ {hour_val:>5} │ {dow_names[dow_val]:>4} │ "
              f"{LABEL_NAMES[predicted_label]:>12} │ "
              f"{pred_probs[0]:>8.3f} │ {pred_probs[1]:>8.3f} │ {pred_probs[2]:>8.3f}")

    print(f"  {'─' * 66}")

    # ──────────────────────────────────────────────────────────
    # BƯỚC 5: Tổng hợp kết quả + vẽ biểu đồ
    # ──────────────────────────────────────────────────────────
    print(f"\n[BƯỚC 5/5] Tổng hợp kết quả & trực quan hóa...")

    # Chuyển list xác suất → mảng 2D
    probs_matrix = np.array(pred_probs_all)

    # Xây dựng DataFrame kết quả
    df_result = pd.DataFrame({
        "date_time": df_future["date_time"].values,
        "hour": df_future["hour"].values,
        "day_of_week": df_future["day_of_week"].values,
        "holiday": df_future["holiday"].values,
        "predicted_label": pred_labels,
        "predicted_name": [LABEL_NAMES[l] for l in pred_labels],
        "prob_vang": probs_matrix[:, 0],         # P(nhãn 0 = Vắng)
        "prob_binh_thuong": probs_matrix[:, 1],   # P(nhãn 1 = Bình thường)
        "prob_tac": probs_matrix[:, 2],           # P(nhãn 2 = Tắc đường)
        "confidence": np.max(probs_matrix, axis=1),
    })

    # ── Thống kê tổng hợp ──
    n_vang = sum(1 for l in pred_labels if l == 0)
    n_bt = sum(1 for l in pred_labels if l == 1)
    n_tac = sum(1 for l in pred_labels if l == 2)

    print(f"\n{'=' * 60}")
    print(f"  KẾT QUẢ DỰ ĐOÁN {n_future} GIỜ TƯƠNG LAI")
    print(f"  Từ: {df_result['date_time'].iloc[0]}")
    print(f"  Đến: {df_result['date_time'].iloc[-1]}")
    print(f"{'=' * 60}")
    print(f"  Vắng       (0): {n_vang:>3} giờ  ({n_vang / n_future * 100:.1f}%)")
    print(f"  Bình thường(1): {n_bt:>3} giờ  ({n_bt / n_future * 100:.1f}%)")
    print(f"  Tắc đường  (2): {n_tac:>3} giờ  ({n_tac / n_future * 100:.1f}%)")
    print(f"  Confidence TB : {df_result['confidence'].mean():.3f}")
    print(f"{'=' * 60}")

    print(f"\n  Chi tiết {n_future} giờ:")
    print(df_result[["date_time", "hour", "day_of_week", "predicted_name",
                     "prob_tac", "confidence"]].to_string(index=False))

    # ── Vẽ biểu đồ đường tỉ lệ tắc đường 24 giờ ──
    plot_future_24h_congestion(df_result)

    return df_result


# ======================================================================
# API INTEGRATION — HÀM DÀNH RIÊNG CHO FASTAPI
# ======================================================================

_cached_results = None

def get_future_predictions_api(hours: int = 24, video_data: list = None) -> list:
    global _cached_results
    
    if _cached_results is None:
        state_path = os.path.join(SAVE_MODELS_DIR, "pipeline_state.pkl")
        model_path = os.path.join(SAVE_MODELS_DIR, "hybrid_prophet_lstm.keras")
        
        if not os.path.exists(state_path) or not os.path.exists(model_path):
            raise FileNotFoundError("Chưa có model hoặc trạng thái đã lưu. Vui lòng chạy lệnh '--pipeline' trước.")
            
        with open(state_path, "rb") as f:
            _cached_results = pickle.load(f)
        
        _cached_results["model"] = LSTMMultiClassifier.load_from_file(model_path)
        
    df_future = predict_future(results=_cached_results, n_future=hours, video_data=video_data)
    df_future['date_time'] = df_future['date_time'].astype(str)
    return df_future.to_dict(orient="records")


# ======================================================================
# MAIN — CHẠY ĐỘC LẬP TỪ TERMINAL
# ======================================================================

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Traffic Classification Pipeline")
    parser.add_argument("--pipeline", action="store_true", help="Chạy pipeline: Xử lý dữ liệu, train model, trực quan kiểm thử")
    parser.add_argument("--predict", action="store_true", help="Dự đoán tương lai trên dữ liệu từ process_video")
    parser.add_argument("--hours", type=int, default=24, help="Số giờ tương lai muốn dự đoán (mặc định: 24)")
    parser.add_argument("--video", type=str, default=None, help="Tên file video để chạy process_video (ví dụ: '24_6_2024 00_00_00.mp4')")
    
    args = parser.parse_args()
    
    if not args.pipeline and not args.predict:
        print("Vui lòng chỉ định cờ --pipeline hoặc --predict (hoặc cả hai).")
        parser.print_help()
        exit(0)

    results = None
    if args.pipeline:
        # ── CÔNG ĐOẠN 1: Train pipeline end-to-end ──
        results = run_pipeline(
            train_csv_path=None,        # Dùng train.csv mặc định
            test_csv_path=None,         # Dùng test.csv mặc định
            lookback_steps=14,          # Cập nhật lookback
            epochs=80,
            batch_size=32,
            save_model=True,
            plot_results=True,
        )
        print(f"\nFinal Accuracy: {results['accuracy']:.4f}")

    if args.predict:
        # ── Chạy process_video để lấy dữ liệu đầu vào cho dự đoán ──
        video_data = None
        if args.video:
            # Import process_video từ models/src/recognition_model
            recognition_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "recognition_model"))
            if recognition_dir not in sys.path:
                sys.path.insert(0, recognition_dir)
            
            try:
                print(f"\n[PREDICT] Đang xử lý video bằng tiến trình con để tránh đụng độ thư viện: {args.video}")
                import subprocess
                import json
                import tempfile
                
                # Tạo script python nhỏ để chạy process_video độc lập
                # Lấy trực tiếp đường dẫn tuyệt đối của thư mục chứa file pipeline.py hiện tại
                current_src_dir = os.path.dirname(os.path.abspath(__file__))

                script_content = f"""
import sys
import json
import os

# Ưu tiên chèn đường dẫn tuyệt đối của thư mục models/src lên đầu danh sách tìm kiếm
src_dir = "{current_src_dir}"
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

# Vẫn giữ cấu hình cũ của bạn để dự phòng
recognition_dir = "{recognition_dir}"
if recognition_dir not in sys.path:
    sys.path.insert(0, recognition_dir)

try:
    from process_video import process_video
    data = process_video("{args.video}")
    print("===JSON_START===")
    print(json.dumps(data))
    print("===JSON_END===")
except Exception as e:
    import traceback
    print("Error:", e, file=sys.stderr)
    traceback.print_exc(file=sys.stderr) # In chi tiết stack trace để dễ debug nếu sập ngầm
    sys.exit(1)
"""
                with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                    f.write(script_content)
                    temp_script = f.name
                
                result = subprocess.run([sys.executable, temp_script], capture_output=True, text=True)
                os.remove(temp_script)
                
                if result.returncode != 0:
                    print(f"[PREDICT] Lỗi khi chạy process_video (tiến trình con):\n{result.stderr}")
                else:
                    output = result.stdout
                    start_idx = output.find("===JSON_START===") + len("===JSON_START===\n")
                    end_idx = output.find("===JSON_END===")
                    if start_idx != -1 and end_idx != -1:
                        json_data = output[start_idx:end_idx].strip()
                        video_data = json.loads(json_data)
                        print(f"[PREDICT] Đã nhận {len(video_data)} data points từ process_video.")
                    else:
                        print(f"[PREDICT] Không thể trích xuất dữ liệu JSON từ process_video.\nOutput:\n{output}")
                        
            except Exception as e:
                print(f"[PREDICT] Lỗi hệ thống khi gọi subprocess: {e}")
        else:
            print("[PREDICT] Không có --video, tiến trình sẽ báo lỗi do thiếu dữ liệu đầu vào.")
            
        # Nếu chưa chạy pipeline trong lần chạy này, load từ disk
        if results is None:
            state_path = os.path.join(SAVE_MODELS_DIR, "pipeline_state.pkl")
            model_path = os.path.join(SAVE_MODELS_DIR, "hybrid_prophet_lstm.keras")
            
            if not os.path.exists(state_path) or not os.path.exists(model_path):
                print("Không tìm thấy model hoặc trạng thái đã lưu. Vui lòng chạy --pipeline trước.")
                exit(1)
                
            with open(state_path, "rb") as f:
                results = pickle.load(f)
            
            results["model"] = LSTMMultiClassifier.load_from_file(model_path)
            
        # ── CÔNG ĐOẠN 2: Dự đoán tương lai ──
        df_future = predict_future(results=results, n_future=args.hours, video_data=video_data)
