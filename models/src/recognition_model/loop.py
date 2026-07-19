import cv2

from get_file_dir import get_file_dir
from reg_model import VehicleDetector
from ultralytics import YOLO

MODEL_PATH = "yolov8n.pt"

def loop(video_name: str):

    # 0. Khởi tạo máy nhận diện
    detector = VehicleDetector(MODEL_PATH)

    # 1. Đường dẫn tới file video của bạn
    video_path = get_file_dir(video_name)
    cap = cv2.VideoCapture(video_path)


    # Kiểm tra xem có mở được video không
    if not cap.isOpened():
        print("Không thể mở video. Vui lòng kiểm tra lại đường dẫn!")
        exit()
    else:
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))   # Lấy chiều rộng
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) # Lấy chiều cao
    
    # print(width, height)
    # return
    # 2. Vòng lặp đọc từng khung hình
    while True:
        # 'ret' là True/False (kiểm tra đọc thành công không), 'frame' là hình ảnh thu được
        ret, frame = cap.read()
        
        # Nếu không đọc được frame nữa (hết video) thì thoát vòng lặp
        if not ret:
            print("Đã xử lý xong video hoặc hết video.")
            break
            
        # 2. Đưa khung hình vào cho YOLO xử lý.
        vehicles = detector.detect(frame, conf_threshold=0.0)
        
        # 3. Vẽ kết quả xe thu được
        for vehicle in vehicles:
            track_id = vehicle['track_id']
            x1, y1, x2, y2 = vehicle['bbox']
            name = vehicle['class_name']
            conf = vehicle['conf']
    
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(frame, f"id {track_id} {name} {conf:.2f}", (x1, y1 - 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)

        # 4. Hiển thị khung hình lên màn hình.
        cv2.imshow("He thong Giao thong", frame)
        
        # 4. Nhấn phím 'q' trên bàn phím để thoát video giữa chừng
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    # 5. Giải phóng tài nguyên sau khi chạy xong
    cap.release()
    cv2.destroyAllWindows()

loop('last.mp4')

#19-00-00-09-06-2026.mp4

