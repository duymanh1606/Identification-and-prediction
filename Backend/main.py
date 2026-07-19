from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from src.db.database import engine, Base
from src.models import video_task
from src.api.upload_router import router as upload_router
from src.api.analysis_router import router as analysis_router

# Tự động tạo bảng vào Database khi khởi động
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Traffic Video Analysis API")

# Cấu hình CORS để Frontend có thể gọi API mà không bị lỗi chặn Cross-Origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Trong môi trường dev, cho phép mọi domain gọi vào
    allow_credentials=True,
    allow_methods=["*"], # Cho phép tất cả các method GET, POST, PUT, DELETE...
    allow_headers=["*"],
)

# Gắn các API Router
app.include_router(upload_router)
app.include_router(analysis_router)

@app.get("/")
def root():
    return RedirectResponse(url="/docs")

@app.get("/health")
def health_check():
    return {
        "status": "success", 
        "message": "Backend hệ thống giao thông đang hoạt động mượt mà!"
    }
