import traceback
import uuid
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session

from src.db.database import get_db
from src.models.video_task import VideoTask, TaskStatus
from src.services.minio_service import upload_video_to_minio, init_bucket
from src.services.rabbitmq_service import publish_task

# Khởi tạo bucket khi load router này - with error handling
try:
    init_bucket()
    print("✓ MinIO bucket initialized successfully")
except Exception as e:
    print(f"⚠ Warning: MinIO initialization failed - {e}")
    print("   Will retry when first upload is made")

router = APIRouter(prefix="/api/v1/videos", tags=["Upload Video"])

@router.post("/upload")
async def upload_video(file: UploadFile = File(...), db: Session = Depends(get_db)):
    # 1. Kiểm tra định dạng (Chỉ cho phép mp4, avi)
    if not file.filename.endswith(('.mp4', '.avi')):
        raise HTTPException(status_code=400, detail="Hệ thống chỉ hỗ trợ định dạng .mp4 hoặc .avi")

    # 2. Tạo mã số cho nhiệm vụ
    task_id = str(uuid.uuid4())
    file_extension = file.filename.split('.')[-1]
    object_name = f"{task_id}.{file_extension}"

    try:
        # Đọc dữ liệu file
        file_data = await file.read()

        # 3. Đẩy file lên MinIO
        upload_video_to_minio(object_name, file_data)

        # 4. Ghi trạng thái ban đầu vào Database
        new_task = VideoTask(
            task_id=task_id,
            video_name=file.filename,
            storage_path=object_name,
            status=TaskStatus.PENDING
        )
        db.add(new_task)
        db.commit()

        # 5. Đẩy Task ID vào hàng đợi RabbitMQ
        publish_task(task_id, object_name)

        # 6. Trả phản hồi ngay lập tức cho Frontend
        return {
            "message": "Upload thành công! Video đang chờ AI xử lý.",
            "task_id": task_id,
            "status": TaskStatus.PENDING.value
        }

    except Exception as e:
        db.rollback()
        print("Upload failed:")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Lỗi xử lý hệ thống: {str(e)}")
