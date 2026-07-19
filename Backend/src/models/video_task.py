import uuid
from datetime import datetime
from enum import Enum as PyEnum
from sqlalchemy import Column, String, DateTime, Enum, JSON
from src.db.database import Base

# Định nghĩa các trạng thái của hệ thống
class TaskStatus(PyEnum):
    PENDING = "PENDING"
    COUNTING = "COUNTING"
    PREDICTING = "PREDICTING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

# Thiết kế bảng quản lý
class VideoTask(Base):
    __tablename__ = "video_tasks"

    task_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    video_name = Column(String, nullable=False)
    storage_path = Column(String, nullable=False)
    
    status = Column(Enum(TaskStatus), default=TaskStatus.PENDING)
    
    counted_data = Column(JSON, nullable=True)   # Lưu mảng đếm xe (Đầu ra AI 1)
    predicted_data = Column(JSON, nullable=True) # Lưu mảng dự đoán (Đầu ra AI 2)
    
    created_at = Column(DateTime, default=datetime.utcnow)
