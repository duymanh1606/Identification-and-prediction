import io
import os
import time
from minio import Minio

# Kết nối tới MinIO. Mặc định "minio:9000" (tên service trong docker-compose) -
# khi chạy worker ngoài Docker (trên host), set MINIO_ENDPOINT=localhost:9000
minio_client = Minio(
    os.getenv("MINIO_ENDPOINT", "minio:9000").strip(),
    access_key=os.getenv("MINIO_ACCESS_KEY", "admin_minio").strip(),
    secret_key=os.getenv("MINIO_SECRET_KEY", "supersecretpassword").strip(),
    secure=False  # Đang chạy local nên không dùng HTTPS
)

BUCKET_NAME = "traffic-videos"

# Tự động tạo bucket nếu chưa có - với retry logic
def init_bucket(max_retries=5, retry_delay=2):
    """Khởi tạo bucket với retry logic để chờ MinIO sẵn sàng"""
    for attempt in range(max_retries):
        try:
            if not minio_client.bucket_exists(BUCKET_NAME):
                minio_client.make_bucket(BUCKET_NAME)
                print(f"✓ Đã tạo bucket: {BUCKET_NAME}")
            else:
                print(f"✓ Bucket {BUCKET_NAME} đã tồn tại")
            return True
        except Exception as e:
            print(f"⚠ Lần thử {attempt + 1}/{max_retries}: Không thể kết nối MinIO - {str(e)}")
            if attempt < max_retries - 1:
                time.sleep(retry_delay)
            else:
                print(f"✗ Thất bại sau {max_retries} lần thử")
                raise

def upload_video_to_minio(object_name: str, file_data: bytes):
    """Hàm hỗ trợ đẩy file lên MinIO"""
    file_stream = io.BytesIO(file_data)
    minio_client.put_object(
        bucket_name=BUCKET_NAME,
        object_name=object_name,
        data=file_stream,
        length=len(file_data),
        content_type="video/mp4"
    )
    return object_name

def download_video_from_minio(object_name: str, dest_path: str):
    """Hàm hỗ trợ tải video từ MinIO về một đường dẫn cục bộ (để AI xử lý)"""
    minio_client.fget_object(
        bucket_name=BUCKET_NAME,
        object_name=object_name,
        file_path=dest_path,
    )
    return dest_path