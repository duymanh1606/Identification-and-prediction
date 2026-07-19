import pika
import json
import os
import sys
import tempfile
import shutil
from pathlib import Path

from sqlalchemy import create_engine, text

# ---------------------------------------------------------------------------
# Kết nối sang code có sẵn: aggregator (Backend) và VehicleDetector (recognition_model)
# ---------------------------------------------------------------------------
BACKEND_DIR = Path(__file__).resolve().parents[2] / "Backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

RECOGNITION_MODEL_DIR = Path(__file__).resolve().parent / "recognition_model"
if str(RECOGNITION_MODEL_DIR) not in sys.path:
    sys.path.insert(0, str(RECOGNITION_MODEL_DIR))

from src.core.aggregator import aggregate_traffic_data
from src.services.minio_service import download_video_from_minio
from reg_model import VehicleDetector
from weather_reg_model import WeatherClassifier
from get_label import get_label
from process_video import process_video

RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "localhost")

DB_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://traffic_user:secretpassword@localhost:5432/traffic_system_db",
)

YOLO_MODEL_PATH = os.getenv("YOLO_MODEL_PATH", str(Path(__file__).resolve().parents[2] / "yolov8n.pt"))
WEATHER_MODEL_PATH = os.getenv("WEATHER_MODEL_PATH", str(Path(__file__).resolve().parents[2] / "weather-report.pt"))
VEHICLE_CLASS_KEYS = ("car", "motorcycle", "bus", "truck")

# weather-report.pt (recognition_model) chỉ phân loại 4 lớp: foggy/night/rainy/sunny.
# Model dự đoán LSTM lại được train trên weather_main của data/tranffic_dataset (11 lớp:
# Clear/Clouds/Drizzle/Fog/Haze/Mist/Rain/Smoke/Snow/Squall/Thunderstorm).
# Hai bộ nhãn không khớp 1-1 nên map gần đúng sang nhãn gần nghĩa nhất; "night" không có
# nhãn thời tiết tương ứng nên coi như đêm quang đãng (Clear).
WEATHER_LABEL_MAP = {
    "sunny": "Clear",
    "rainy": "Rain",
    "foggy": "Fog",
    "night": "Clear",
}

engine = create_engine(DB_URL)
detector = VehicleDetector(YOLO_MODEL_PATH)
weather_detector = WeatherClassifier(WEATHER_MODEL_PATH)


def count_vehicles_in_video(video_path, sample_interval_sec=1.0, conf_threshold=0.3):
    """Chạy YOLO (VehicleDetector) + WeatherClassifier + get_label() qua video,
    lấy mẫu ~1 frame/giây: đếm xe theo từng loại, nhãn thời tiết, và nhãn mật độ
    (empty/normal/crowded) theo diện tích bbox - đúng các hàm có sẵn trong recognition_model."""
    import cv2

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Không thể mở video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    frame_step = max(1, round(fps * sample_interval_sec))

    raw_data = []
    frame_count = 0
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            frame_count += 1

            if frame_count % frame_step != 0:
                continue

            detections = detector.detect(frame, conf_threshold=conf_threshold)
            counts = {key: 0 for key in VEHICLE_CLASS_KEYS}
            for vehicle in detections:
                if vehicle["class_name"] in counts:
                    counts[vehicle["class_name"]] += 1

            raw_weather = weather_detector.detect(frame)
            weather = WEATHER_LABEL_MAP.get(raw_weather, "Clear")
            label = get_label(detections, width, height)

            raw_data.append({
                "second_mark": int(frame_count / fps),
                "vehicles": len(detections),
                "weather": weather,
                "label": label,
                **counts,
            })
    finally:
        cap.release()

    return raw_data


def process_counting(ch, method, properties, body):
    message = json.loads(body)
    task_id = message['task_id']
    storage_path = message['storage_path']

    print(f"\n[AI Đếm xe] Đang xử lý Task: {task_id} | Video: {storage_path}")

    with engine.connect() as conn:
        conn.execute(
            text("UPDATE video_tasks SET status = 'COUNTING' WHERE task_id = :tid"),
            {"tid": task_id},
        )
        conn.commit()

    tmp_dir = tempfile.mkdtemp(prefix="traffic_video_")
    video_path = os.path.join(tmp_dir, storage_path)

    try:
        # ---------------------------------------------------------
        # 1. TẢI VIDEO THẬT TỪ MINIO VỀ MÁY
        # ---------------------------------------------------------
        download_video_from_minio(storage_path, video_path)
        print(f"[AI Đếm xe] Đã tải video về: {video_path}")

        # ---------------------------------------------------------
        # 2. CHẠY MODEL YOLO (recognition_model) ĐẾM XE THẬT
        # ---------------------------------------------------------
        # raw_data = count_vehicles_in_video(video_path)
        raw_data = process_video(video_path)
        visualize_data = count_vehicles_in_video(video_path)

        print(f"[AI Đếm xe] Lấy mẫu được {len(raw_data)} mốc giây.")

        # ---------------------------------------------------------
        # 3. GOM NHÓM DỮ LIỆU (AGGREGATION)
        # ---------------------------------------------------------
        smooth_time_series = aggregate_traffic_data(visualize_data, interval_seconds=60)
        print(f"[AI Đếm xe] Kết quả sau khi gom: {smooth_time_series}")

        # ---------------------------------------------------------
        # 4. LƯU DATABASE & ĐẨY QUA MODEL DỰ ĐOÁN
        # ---------------------------------------------------------
        with engine.connect() as conn:
            conn.execute(
                text(
                    "UPDATE video_tasks SET status = 'PREDICTING', counted_data = CAST(:data AS JSON) "
                    "WHERE task_id = :tid"
                ),
                {"data": json.dumps(smooth_time_series), "tid": task_id},
            )
            conn.commit()

        ch.basic_publish(
            exchange='',
            routing_key='traffic_prediction_queue',
            body=json.dumps({
                "task_id": task_id,
                "storage_path": storage_path,
                "time_series": smooth_time_series,
            }),
        )
        print("[AI Đếm xe] Đã đẩy dữ liệu sạch sang cho AI Dự đoán.")
        ch.basic_ack(delivery_tag=method.delivery_tag)

    except Exception as exc:
        print(f"[AI Đếm xe] Lỗi xử lý Task {task_id}: {exc}")
        with engine.connect() as conn:
            conn.execute(
                text("UPDATE video_tasks SET status = 'FAILED' WHERE task_id = :tid"),
                {"tid": task_id},
            )
            conn.commit()
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# Khởi chạy Worker
connection = pika.BlockingConnection(pika.ConnectionParameters(host=RABBITMQ_HOST))
channel = connection.channel()
channel.queue_declare(queue='traffic_counting_queue', durable=True)

print(' [*] Worker 1 (Đếm Xe thật bằng YOLO + Aggregator) đang chờ việc...')
channel.basic_consume(queue='traffic_counting_queue', on_message_callback=process_counting)
channel.start_consuming()
