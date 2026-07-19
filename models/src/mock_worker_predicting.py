"""
AI Worker 2 - Prediction.

This worker is the handoff target after the counting model finishes. The
counting model should publish a message to traffic_prediction_queue with:
{
    "task_id": "...",
    "storage_path": "...",
    "time_series": [{"time_block": "00:00 - 01:00", "total_vehicles": 42}]
}
"""
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pika
from sqlalchemy import create_engine, text

DB_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://traffic_user:secretpassword@localhost:5432/traffic_system_db",
)
RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "localhost")
MODEL_PATH = os.getenv("MODEL_PATH")
PREDICTION_QUEUE_NAME = "traffic_prediction_queue"

BACKEND_PATH = Path(__file__).resolve().parents[2] / "Backend"
if str(BACKEND_PATH) not in sys.path:
    sys.path.insert(0, str(BACKEND_PATH))

try:
    from Backend.src.services.model_service import get_prediction_service
except ImportError as exc:
    print(f"Could not import prediction model service: {exc}")
    get_prediction_service = None

engine = create_engine(DB_URL)
prediction_service = get_prediction_service(MODEL_PATH) if get_prediction_service else None


def generate_mock_predictions(time_series=None):
    """Return stable fallback data while the real prediction model is unavailable."""
    base = _last_vehicle_count(time_series) or 120
    return [
        {"time": "Next minute 1", "predicted_vehicles": int(base * 1.05), "trend": "normal", "confidence": 0.72},
        {"time": "Next minute 2", "predicted_vehicles": int(base * 1.15), "trend": "increasing", "confidence": 0.68},
        {"time": "Next minute 3", "predicted_vehicles": int(base * 1.30), "trend": "congested", "confidence": 0.81},
    ]


def _vehicle_count(item):
    for key in ("total_vehicles", "count", "vehicles", "vehicle_count"):
        if key in item and item[key] is not None:
            return float(item[key])
    return 0.0


def _last_vehicle_count(time_series):
    if not time_series:
        return 0.0
    return _vehicle_count(time_series[-1])


def _normalize(values):
    values = np.asarray(values, dtype=np.float32)
    if values.size == 0:
        return values
    minimum = float(values.min())
    maximum = float(values.max())
    if maximum == minimum:
        return np.zeros_like(values, dtype=np.float32)
    return (values - minimum) / (maximum - minimum)


# Mã hoá weather_main giống thứ tự sklearn.LabelEncoder sẽ tạo ra khi fit trên cột
# weather_main của data/tranffic_dataset (sklearn sắp các nhãn duy nhất theo alphabet
# rồi đánh số 0..n-1). Nếu sau này train lại model và LabelEncoder cho ra thứ tự khác,
# cần đồng bộ lại bảng này (lý tưởng là load thẳng từ pipeline_state.pkl đã lưu).
WEATHER_ENCODING = {
    "Clear": 0, "Clouds": 1, "Drizzle": 2, "Fog": 3, "Haze": 4,
    "Mist": 5, "Rain": 6, "Smoke": 7, "Snow": 8, "Squall": 9, "Thunderstorm": 10,
}
_MAX_WEATHER_CODE = max(WEATHER_ENCODING.values())


def _weather_encoded(item):
    """Lấy nhãn weather (do recognition_model gửi qua) và chuẩn hoá về [0, 1]."""
    code = WEATHER_ENCODING.get(item.get("weather"), WEATHER_ENCODING["Clear"])
    return code / _MAX_WEATHER_CODE


# Ngày lễ VN dùng để tính feature "holiday" - khớp với danh sách trong pipeline.py
# (ProphetTrendExtractor._build_holidays_df).
VN_HOLIDAYS_MONTH_DAY = {(1, 1), (4, 30), (5, 1), (9, 2)}


def _is_holiday(date) -> float:
    return 1.0 if (date.month, date.day) in VN_HOLIDAYS_MONTH_DAY else 0.0


# Nhãn mật độ thật từ get_label() (recognition_model) -> mức traffic_status mà
# MinMaxScaler lúc train tạo ra (0=Vắng, 0.5=Bình thường, 1=Tắc đường).
LABEL_TO_TRAFFIC_STATUS = {"empty": 0.0, "normal": 0.5, "crowded": 1.0}


def _traffic_status_level(item, normalized_count: float) -> float:
    """Ưu tiên dùng label thật từ get_label(). Nếu thiếu (dữ liệu cũ chưa có label)
    thì rơi về heuristic chuẩn hoá số xe trong window."""
    label = item.get("label")
    if label in LABEL_TO_TRAFFIC_STATUS:
        return LABEL_TO_TRAFFIC_STATUS[label]
    if normalized_count >= 0.66:
        return 1.0
    if normalized_count >= 0.33:
        return 0.5
    return 0.0


def build_prediction_features(time_series):
    """Convert counted traffic data into the feature shape expected by the model."""
    if not prediction_service:
        return None

    lookback_steps, feature_count = prediction_service.input_shape
    rows = list(time_series or [])[-lookback_steps:]
    if not rows:
        return None

    counts = [_vehicle_count(item) for item in rows]
    normalized_counts = _normalize(counts)

    now = datetime.utcnow()
    current_hour = now.hour / 23.0
    current_day_of_week = now.weekday() / 6.0  # Monday=0..Sunday=6, khớp pandas dt.day_of_week
    current_holiday = _is_holiday(now)

    features = []
    for index, normalized_count in enumerate(normalized_counts):
        row = np.zeros(feature_count, dtype=np.float32)
        if feature_count > 0:
            row[0] = _traffic_status_level(rows[index], normalized_count)
        if feature_count > 1:
            row[1] = current_holiday
        if feature_count > 2:
            row[2] = current_day_of_week
        if feature_count > 3:
            row[3] = current_hour
        if feature_count > 4:
            row[4] = _weather_encoded(rows[index])
        features.append(row)

    return np.asarray(features, dtype=np.float32)


def prediction_to_chart_data(prediction, time_series):
    """Map a class prediction into chart points expected by the frontend."""
    if not prediction:
        return generate_mock_predictions(time_series)

    base = _last_vehicle_count(time_series) or 100
    class_id = prediction["class_id"]
    confidence = round(float(prediction["confidence"]), 2)
    multipliers = {
        0: [0.85, 0.80, 0.75],
        1: [1.00, 1.05, 1.10],
        2: [1.15, 1.30, 1.45],
    }
    trends = {
        0: "low",
        1: "normal",
        2: "congested",
    }

    return [
        {
            "time": f"Next minute {index + 1}",
            "predicted_vehicles": int(round(base * multiplier)),
            "trend": trends.get(class_id, "normal"),
            "confidence": confidence,
            "class_id": class_id,
            "probabilities": prediction.get("probabilities", []),
        }
        for index, multiplier in enumerate(multipliers.get(class_id, multipliers[1]))
    ]


def load_counted_data(task_id):
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT counted_data FROM video_tasks WHERE task_id = :tid"),
            {"tid": task_id},
        ).first()
    return row[0] if row and row[0] else []


FEATURE_NAMES = ("traffic_status", "holiday", "day_of_week", "hour", "weather_encoded", "y_hat_prophet")


def _log_features(features, rows):
    """In ra terminal đúng vector feature (đã encode) đưa vào model, kèm nhãn weather gốc,
    để kiểm chứng các nhãn (weather, holiday, ...) có thực sự được model dùng hay không."""
    print("[Prediction Worker] Feature vector đưa vào model (mỗi dòng = 1 bước lookback):")
    for step, row in enumerate(features):
        named = {name: round(float(value), 3) for name, value in zip(FEATURE_NAMES, row)}
        weather_label = rows[step].get("weather", "N/A") if step < len(rows) else "N/A"
        density_label = rows[step].get("label", "N/A") if step < len(rows) else "N/A"
        print(
            f"  step {step}: {named}  "
            f"(weather gốc: {weather_label}, label gốc (get_label): {density_label})"
        )


def get_predictions(task_id, time_series=None):
    counted_series = time_series or load_counted_data(task_id)
    features = build_prediction_features(counted_series)

    if prediction_service and prediction_service.model_loaded and features is not None:
        lookback_steps, _ = prediction_service.input_shape
        matched_rows = list(counted_series or [])[-lookback_steps:]
        _log_features(features, matched_rows)

        prediction = prediction_service.predict_feature(features)
        print(f"[Prediction Worker] Model THẬT đã dự đoán: {prediction}")
        return prediction_to_chart_data(prediction, counted_series)

    print(
        "[Prediction Worker] Model chưa load được (chưa train .keras) hoặc thiếu dữ liệu đầu vào "
        "-> dùng fallback. Mọi nhãn (weather, holiday...) KHÔNG được dùng ở lần dự đoán này."
    )
    return generate_mock_predictions(counted_series)


def process_prediction_task(ch, method, properties, body):
    try:
        message = json.loads(body)
        task_id = message.get("task_id")
        storage_path = message.get("storage_path")
        time_series = message.get("time_series")

        if not task_id:
            print("Prediction message missing task_id. Acknowledging invalid message.")
            ch.basic_ack(delivery_tag=method.delivery_tag)
            return

        print(f"\n[Prediction Worker] Task: {task_id}")
        print(f"Storage path: {storage_path or 'N/A'}")

        with engine.connect() as conn:
            conn.execute(
                text("UPDATE video_tasks SET status = 'PREDICTING' WHERE task_id = :tid"),
                {"tid": task_id},
            )
            conn.commit()

        predictions = get_predictions(task_id, time_series)

        with engine.connect() as conn:
            conn.execute(
                text(
                    """
                    UPDATE video_tasks
                    SET status = 'COMPLETED',
                        predicted_data = CAST(:data AS JSON)
                    WHERE task_id = :tid
                    """
                ),
                {"data": json.dumps(predictions), "tid": task_id},
            )
            conn.commit()

        print(f"Saved {len(predictions)} prediction points.")
        ch.basic_ack(delivery_tag=method.delivery_tag)

    except json.JSONDecodeError as exc:
        print(f"Invalid prediction message JSON: {exc}")
        ch.basic_ack(delivery_tag=method.delivery_tag)
    except Exception as exc:
        print(f"Prediction task failed: {exc}")
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)


def main():
    print("\nAI Worker 2 - Prediction")
    print(f"Database: {DB_URL.split('@')[-1]}")
    print(f"RabbitMQ: {RABBITMQ_HOST}")
    if prediction_service:
        print(f"Model loaded: {prediction_service.model_loaded}")

    connection = pika.BlockingConnection(pika.ConnectionParameters(host=RABBITMQ_HOST))
    channel = connection.channel()
    channel.queue_declare(queue=PREDICTION_QUEUE_NAME, durable=True)
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue=PREDICTION_QUEUE_NAME, on_message_callback=process_prediction_task)

    print(f"Listening to queue: {PREDICTION_QUEUE_NAME}")
    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        print("Stopping prediction worker...")
        connection.close()


if __name__ == "__main__":
    main()
