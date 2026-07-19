from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from src.db.database import get_db
from src.models.video_task import VideoTask, TaskStatus

# Khởi tạo Router
router = APIRouter(prefix="/api/v1/tasks", tags=["Analysis & Results"])

# ---------------------------------------------------------
# API 1: KIỂM TRA TRẠNG THÁI (Dùng cho Polling mỗi 3 giây)
# ---------------------------------------------------------
@router.get("/{task_id}/status")
def get_task_status(task_id: str, db: Session = Depends(get_db)):
    # Tìm task trong Database
    task = db.query(VideoTask).filter(VideoTask.task_id == task_id).first()
    
    if not task:
        raise HTTPException(status_code=404, detail="Không tìm thấy Task ID này trên hệ thống.")
        
    return {
        "task_id": task.task_id,
        "status": task.status.value
    }

# ---------------------------------------------------------
# API 2: LẤY KẾT QUẢ PHÂN TÍCH (Chỉ gọi khi đã COMPLETED)
# ---------------------------------------------------------
@router.get("/{task_id}/analysis")
def get_analysis_result(task_id: str, db: Session = Depends(get_db)):
    task = db.query(VideoTask).filter(VideoTask.task_id == task_id).first()
    
    if not task:
        raise HTTPException(status_code=404, detail="Không tìm thấy Task ID này trên hệ thống.")
        
    # Chặn nếu AI chưa chạy xong
    if task.status != TaskStatus.COMPLETED:
        return {
            "message": "Video vẫn đang trong quá trình xử lý bởi AI.",
            "current_status": task.status.value
        }
        
    # Tạo cấu trúc JSON định dạng sạch sẽ cho Frontend vẽ biểu đồ
    return {
        "task_id": task.task_id,
        "video_name": task.video_name,
        # Trả về URL để Frontend có thể móc vào thẻ <video> phát trực tiếp
        "video_url": f"http://localhost:9000/traffic-videos/{task.storage_path}",
        "analysis_results": {
            "historical_chart_data": task.counted_data,  # Dữ liệu từ Model Đếm Xe
            "prediction_chart_data": task.predicted_data # Dữ liệu từ Model Dự Đoán
        }
    }


# ---------------------------------------------------------
# API 3: DỰ ĐOÁN GIAO THÔNG TƯƠNG LAI (Global Traffic)
# ---------------------------------------------------------
import sys
import os
from pathlib import Path

# Trỏ đường dẫn hệ thống tới thư mục chứa code AI (models/src)
# 1. Thử trong môi trường Docker container
if os.path.exists("/models/src"):
    if "/models/src" not in sys.path:
        sys.path.insert(0, "/models/src")
else:
    # 2. Nếu chạy Local từ terminal
    MODEL_SRC_DIR = Path(__file__).resolve().parents[3] / "models" / "src"
    if str(MODEL_SRC_DIR) not in sys.path:
        sys.path.insert(0, str(MODEL_SRC_DIR))

try:
    from pipeline import get_future_predictions_api
except ImportError as e:
    get_future_predictions_api = None
    print(f"Warning: Không thể import pipeline AI: {e}")

@router.get("/predict-future")
def predict_global_future_traffic(hours: int = 24):
    """
    API lấy dữ liệu dự đoán giao thông tương lai cho toàn hệ thống.
    - Dùng AI Model đã được train (Keras LSTM + Prophet).
    - Mặc định sẽ mô phỏng 24 tiếng tiếp theo.
    """
    if not get_future_predictions_api:
        raise HTTPException(status_code=500, detail="Không thể kết nối với AI Pipeline.")
        
    try:
        # Gọi hàm AI đã được thiết kế sẵn cho API
        # Model được nạp 1 lần duy nhất trên RAM giúp tốc độ siêu nhanh (vài mili-giây)
        data = get_future_predictions_api(hours=hours)
        return {
            "status": "success",
            "message": f"Dự đoán giao thông {hours} giờ tiếp theo",
            "data": data
        }
    except FileNotFoundError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi máy chủ khi chạy dự đoán: {str(e)}")