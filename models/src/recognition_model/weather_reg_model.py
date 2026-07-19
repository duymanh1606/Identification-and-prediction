from ultralytics import YOLO
import cv2

class WeatherClassifier:
    def __init__(self, model_path="weather_model.pt"):
        # Tải mô hình YOLO Classification
        self.model = YOLO(model_path)
        
    def detect(self, frame, conf_threshold = 0.3):
        """
        Nhận đầu vào là 1 frame (ma trận numpy) 
        Trả về: Tên thời tiết và độ tự tin (%)
        """
        # Chạy dự đoán với verbose=False để đỡ rác terminal
        results = self.model(frame, verbose=False)
        
        for r in results:
            # Lấy ID của class có điểm cao nhất
            highest_class_id = r.probs.top1 

            weather_name = r.names[highest_class_id]
            # Lấy độ tự tin (confidence)
            confidence = float(r.probs.top1conf)
            
            if confidence >= conf_threshold:
                return weather_name
        
        return "Unknown"

# --- CÁCH TÍCH HỢP VÀO VÒNG LẶP VIDEO ---
# weather_detector = WeatherClassifier("weather_model.pt")
# label, score = weather_detector.predict_weather(frame)
# print(f"Thời tiết hiện tại: {label} ({score*100:.1f}%)")