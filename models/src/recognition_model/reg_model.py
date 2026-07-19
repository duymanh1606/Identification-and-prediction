import cv2
from ultralytics import YOLO

class VehicleDetector:
    def __init__(self, model_path):
        # 1. Khởi tạo mô hình YOLO (Chỉ chạy DUY NHẤT 1 lần khi bật phần mềm)
        self.model = YOLO(model_path)
        self.class_names = self.model.names
        # Danh sách các xe cần lọc
        self.traffic_classes = ["car", "motorcycle", "bus", "truck", "bicycle"]

    def detect(self, frame, conf_threshold=0.4):
        """
        Hàm nhận vào 1 khung hình thô, trả về danh sách các xe phát hiện được
        """
        detections = []
        results = self.model.track(frame, stream=True, persist=True, verbose=False)
        
        for r in results:
            for box in r.boxes:
                # Lấy ID và tên class
                class_id = int(box.cls[0])
                class_name = self.class_names[class_id]
                conf = float(box.conf[0])
                
                # Lọc đúng loại xe và độ tự tin cao
                if class_name in self.traffic_classes and conf > conf_threshold:
                    x1, y1, x2, y2 = box.xyxy[0]

                    if box.id is not None:
                        track_id = int(box.id[0])
                    else:
                        track_id = -1

                    # Lưu thông tin xe dưới dạng một dictionary cho dễ quản lý
                    detections.append({
                        "track_id": track_id,
                        "bbox": (int(x1), int(y1), int(x2), int(y2)),
                        "class_name": class_name,
                        "conf": conf
                    })
                    
        return detections # Trả về danh sách tọa độ và loại xe