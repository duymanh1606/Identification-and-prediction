import cv2
import os
from get_file_dir import get_file_dir
from reg_model import VehicleDetector
from get_label import get_label
from weather_reg_model import WeatherClassifier
from create_data_point import create_data

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
MODEL_PATH = os.path.join(PROJECT_ROOT, 'yolov8n.pt')
WEATHER_MODEL_PATH = os.path.join(PROJECT_ROOT, 'weather-report.pt')
FRAME_STEP = 120

def process_video(video_path):
    # 1.Khởi tạo đối tượng nhận diện
    vehicle_detector = VehicleDetector(MODEL_PATH)
    weather_detector = WeatherClassifier(WEATHER_MODEL_PATH)

    # 2. Mở video
    print("Input video path:", video_path)
    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        print("Error opening file")
        return ""
    
    # 2. Lấy cấu hình video
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)

    # Đảm bảo thư mục đầu ra tồn tại, nếu chưa có thì tự động tạo mới
    output_dir = os.path.abspath('./processed_data')
    os.makedirs(output_dir, exist_ok=True) 
    video_name = os.path.basename(video_path)
    data_output_path = os.path.join(output_dir, f"processed_{video_name}")

    # fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    
    # # SỬA BIẾN: Đổi từ video_path thành video_output_path để không bị ghi đè file gốc
    # out = cv2.VideoWriter(data_output_path, fourcc, fps, (width, height))

    # 3.Xử lý video
    frame_count = 0
    data_points = []

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_count += 1


        if frame_count % FRAME_STEP == 0:
            vehicles = vehicle_detector.detect(frame, conf_threshold=0.3)   
            
            weather = weather_detector.detect(frame)

            label = get_label(vehicles, width, height)

            timestamp = video_name[:-4]

            data_point = create_data(frame_count, fps, timestamp, weather, label)

            data_points.append(data_point)
            #        
        # # Khuyên dùng conf_threshold=0.3 hoặc 0.4 để tránh nhận diện lệch/nhiễu
        # vehicles = detector.detect(frame, conf_threshold=0.3)
        
        # for vehicle in vehicles:
        #     track_id = vehicle['track_id']
        #     x1, y1, x2, y2 = vehicle['bbox']
        #     name = vehicle['class_name']
        #     conf = vehicle['conf']
    
        #     cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
        #     cv2.putText(frame, f"id {track_id} {name} {conf:.2f}", (x1, y1 - 5),
        #                 cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)

        # out.write(frame)

    # 4. Giải phóng tài nguyên
    cap.release()
    # out.release()
    # cv2.destroyAllWindows()

    print("✔️ Đã xử lý xong hoàn toàn!")
    return data_points

if __name__ == '__main__':
    output_file_path = process_video('24_6_2024 00_00_00.mp4')