<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/TensorFlow-2.21-FF6F00?style=for-the-badge&logo=tensorflow&logoColor=white" />
  <img src="https://img.shields.io/badge/FastAPI-0.110-009688?style=for-the-badge&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/Next.js-16-000000?style=for-the-badge&logo=next.js&logoColor=white" />
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white" />
  <img src="https://img.shields.io/badge/YOLOv8-Ultralytics-00FFFF?style=for-the-badge&logo=yolo&logoColor=black" />
</p>

# 🚦 Hệ thống Nhận dạng & Dự đoán Tình trạng Giao thông

> **Hệ thống AI end-to-end** kết hợp thị giác máy tính (YOLOv8) và mô hình Hybrid Prophet + LSTM để nhận dạng phương tiện giao thông từ video, phân loại mật độ theo thời gian thực, và dự đoán tình trạng giao thông trong 24 giờ tương lai.

---

## 📑 Mục lục

- [Tổng quan](#-tổng-quan)
- [Kiến trúc hệ thống](#-kiến-trúc-hệ-thống)
- [Công nghệ sử dụng](#-công-nghệ-sử-dụng)
- [Cấu trúc thư mục](#-cấu-trúc-thư-mục)
- [Cài đặt & Khởi chạy](#-cài-đặt--khởi-chạy)
- [Chi tiết từng module](#-chi-tiết-từng-module)
- [API Endpoints](#-api-endpoints)
- [Kết quả mô hình](#-kết-quả-mô-hình)
- [Tác giả](#-tác-giả)
- [Giấy phép](#-giấy-phép)

---

## 🔍 Tổng quan

Hệ thống giải quyết bài toán **giám sát và dự đoán giao thông tự động** thông qua 3 giai đoạn chính:

| Giai đoạn | Mô tả | Công nghệ |
|---|---|---|
| **1. Nhận dạng** | Phát hiện & đếm phương tiện từ video giao thông | YOLOv8 + OpenCV |
| **2. Phân loại** | Xác định mật độ giao thông: *Vắng / Bình thường / Tắc đường* | Phân tích diện tích bbox |
| **3. Dự đoán** | Dự báo tình trạng giao thông 24h tiếp theo | Hybrid Prophet + LSTM |

### Điểm nổi bật

- 🎯 **Hybrid Model**: Kết hợp Prophet (trích xuất xu hướng thời gian) với LSTM (phân loại chuỗi thời gian) cho độ chính xác cao
- 🔄 **Autoregressive Prediction**: Cơ chế cuốn chiếu (rolling forecast) cho phép dự đoán liên tục nhiều giờ tương lai
- 📹 **Real-time Video Processing**: Phân tích video qua pipeline YOLOv8 → Aggregation → Prediction
- 🏗️ **Microservices Architecture**: Backend API, AI Workers, Message Queue tách biệt, triển khai qua Docker Compose
- 📊 **Interactive Dashboard**: Giao diện web hiện đại hiển thị kết quả phân tích và biểu đồ dự đoán

---

## 🏗 Kiến trúc hệ thống

```
┌─────────────┐     ┌──────────────────────────────────────────────────┐
│   Frontend  │     │                   Backend                        │
│  (Next.js)  │◄───►│               (FastAPI)                          │
│  Port: 3000 │     │              Port: 8000                          │
└─────────────┘     └────────┬─────────────────┬───────────────────────┘
                             │                 │
                    ┌────────▼───────┐ ┌───────▼────────┐
                    │   PostgreSQL   │ │     MinIO      │
                    │  (Metadata &   │ │ (Video Object  │
                    │   Results DB)  │ │   Storage)     │
                    │  Port: 5432    │ │  Port: 9000    │
                    └────────────────┘ └────────────────┘
                             │
                    ┌────────▼───────┐
                    │   RabbitMQ     │
                    │ (Task Queue)   │
                    │  Port: 5672    │
                    └───┬────────┬───┘
                        │        │
              ┌─────────▼──┐ ┌───▼──────────┐
              │  Worker 1  │ │  Worker 2    │
              │ (Đếm xe    │ │ (Dự đoán     │
              │  YOLO +    │ │  Prophet +   │
              │  Aggregate)│ │  LSTM)       │
              └────────────┘ └──────────────┘
```

**Luồng xử lý:**

1. **Upload** → Người dùng upload video giao thông qua Dashboard
2. **Storage** → Video được lưu vào MinIO Object Storage
3. **Queue** → Task được đẩy vào RabbitMQ `traffic_counting_queue`
4. **Worker 1** → YOLOv8 đếm xe, phân loại thời tiết, gom nhóm dữ liệu theo phút
5. **Worker 2** → Hybrid Prophet + LSTM dự đoán 24h tương lai
6. **Dashboard** → Hiển thị kết quả: video đã xử lý, biểu đồ, KPI cards, bảng dự đoán

---

## 🛠 Công nghệ sử dụng

### AI / Machine Learning
| Thành phần | Công nghệ | Mô tả |
|---|---|---|
| Phát hiện phương tiện | **YOLOv8n** (Ultralytics) | Detect car, motorcycle, bus, truck |
| Phân loại thời tiết | **YOLOv8** (Custom) | Classify: sunny, rainy, foggy, night |
| Trích xuất xu hướng | **Facebook Prophet** | Time-series trend extraction |
| Dự đoán giao thông | **LSTM** (TensorFlow/Keras) | 2-layer LSTM multi-class classifier |
| Xử lý ảnh | **OpenCV** | Frame extraction, video processing |

### Backend & Infrastructure
| Thành phần | Công nghệ | Mô tả |
|---|---|---|
| API Server | **FastAPI** + Uvicorn | RESTful API với auto-generated docs |
| Database | **PostgreSQL 15** | Lưu metadata task, kết quả phân tích |
| Object Storage | **MinIO** | Lưu trữ video upload (S3-compatible) |
| Message Queue | **RabbitMQ** | Phân phối task cho AI Workers |
| ORM | **SQLAlchemy** | Database abstraction layer |
| Containerization | **Docker Compose** | Orchestration toàn bộ hệ thống |

### Frontend
| Thành phần | Công nghệ | Mô tả |
|---|---|---|
| Framework | **Next.js 16** (App Router) | React framework with SSR |
| Language | **TypeScript** | Type-safe development |
| Styling | **Tailwind CSS** | Utility-first CSS framework |
| Charts | **Recharts** | Interactive data visualization |
| Icons | **Lucide React** | Modern icon library |

---

## 📁 Cấu trúc thư mục

```
Identification-and-prediction/
│
├── Backend/                          # 🖥️ FastAPI Backend Server
│   ├── main.py                       # Entry point, CORS, router registration
│   ├── Dockerfile                    # Python 3.11 container
│   ├── requirements.txt              # Backend dependencies
│   └── src/
│       ├── api/
│       │   ├── upload_router.py      # POST /api/v1/upload — Upload video
│       │   └── analysis_router.py    # GET  /api/v1/analysis — Lấy kết quả
│       ├── services/
│       │   ├── minio_service.py      # Upload/Download video từ MinIO
│       │   ├── rabbitmq_service.py   # Publish task vào RabbitMQ
│       │   └── model_service.py      # Load & gọi Keras model dự đoán
│       ├── db/
│       │   └── database.py           # SQLAlchemy engine & session
│       ├── models/
│       │   └── video_task.py         # ORM model: VideoTask table
│       └── core/
│           └── aggregator.py         # Gom nhóm raw data → time series
│
├── models/                           # 🧠 AI / Machine Learning
│   ├── src/
│   │   ├── config.py                 # Hyperparameters & đường dẫn
│   │   ├── processing.py            # ProphetTrendExtractor, DataPreprocessor
│   │   ├── model.py                  # LSTMMultiClassifier (2-layer LSTM)
│   │   ├── train.py                  # Training loop với Early Stopping
│   │   ├── pipeline.py              # End-to-end: Train → Evaluate → Predict
│   │   ├── visualize.py             # Vẽ biểu đồ: confusion matrix, timeline
│   │   ├── mock_worker_counting.py  # Worker 1: YOLO đếm xe + Aggregation
│   │   ├── mock_worker_predicting.py # Worker 2: Prophet + LSTM dự đoán
│   │   └── recognition_model/       # 🔍 YOLOv8 Vehicle Detection
│   │       ├── reg_model.py          # VehicleDetector (YOLO wrapper)
│   │       ├── weather_reg_model.py  # WeatherClassifier
│   │       ├── process_video.py      # Video → data points pipeline
│   │       ├── get_label.py          # Density label (empty/normal/crowded)
│   │       ├── get_total_vehicle_area.py  # Tính tổng diện tích bbox
│   │       └── SegmentTree.cpp       # Tối ưu tính toán diện tích chồng lấn
│   ├── figures/                      # 📊 Biểu đồ kết quả training
│   ├── save_models/                  # 💾 Pretrained models (.keras, .pkl)
│   └── requirements.txt             # ML dependencies (full pinned)
│
├── frontend/                         # 🎨 Next.js Web Dashboard
│   ├── src/
│   │   ├── app/                      # Next.js App Router (layout, page)
│   │   ├── components/
│   │   │   ├── dashboard/            # Dashboard UI components
│   │   │   │   ├── DashboardScreen.tsx
│   │   │   │   ├── KpiCards.tsx       # Thẻ KPI: tổng xe, mật độ, thời tiết
│   │   │   │   ├── TrafficChart.tsx   # Biểu đồ Recharts
│   │   │   │   ├── VideoPlayer.tsx    # Video player với overlay
│   │   │   │   └── DensityIndicator.tsx
│   │   │   ├── uploader/             # Video upload UI
│   │   │   │   ├── UploaderScreen.tsx
│   │   │   │   ├── DropZone.tsx       # Drag & drop upload
│   │   │   │   └── ProgressStepper.tsx
│   │   │   └── layout/               # Layout components (Navbar, Sidebar)
│   │   ├── lib/                      # API client, utilities
│   │   └── styles/                   # Global CSS
│   ├── Dockerfile                    # Multi-stage build (Node 20 Alpine)
│   ├── package.json
│   ├── tailwind.config.js
│   └── tsconfig.json
│
├── data/                             # 📦 Dataset (gitignored)
│   ├── tranffic_dataset              # Raw CSV dataset (~3.2MB)
│   ├── tranffic_processed.csv        # Preprocessed data
│   └── sample.csv                    # Test sample
│
├── docker-compose.yml                # 🐳 Orchestrate toàn bộ hệ thống
├── evaluate_model.py                 # 📏 Script đánh giá model độc lập
├── yolov8n.pt                        # 🎯 Pretrained YOLOv8 Nano
├── weather-report.pt                 # 🌤️ Custom weather classification model
└── .gitignore
```

---

## 🚀 Cài đặt & Khởi chạy

### Yêu cầu hệ thống

- **Docker** ≥ 20.10 & **Docker Compose** ≥ 2.0
- **NVIDIA GPU** (khuyến nghị) + CUDA drivers cho inference nhanh hơn
- **RAM** ≥ 8GB (16GB khuyến nghị cho training)

### Khởi chạy nhanh với Docker Compose

```bash
# 1. Clone repository
git clone https://github.com/duymanh1606/Identification-and-prediction.git
cd Identification-and-prediction

# 2. Khởi chạy toàn bộ hệ thống (5 services)
docker compose up --build -d

# 3. Kiểm tra trạng thái
docker compose ps
```

**Các services sẽ sẵn sàng tại:**

| Service | URL | Mô tả |
|---|---|---|
| 🎨 Frontend | [http://localhost:3000](http://localhost:3000) | Web Dashboard |
| 🖥️ Backend API | [http://localhost:8000](http://localhost:8000) | FastAPI (auto-redirect → /docs) |
| 📖 API Docs | [http://localhost:8000/docs](http://localhost:8000/docs) | Swagger UI |
| 🐰 RabbitMQ | [http://localhost:15672](http://localhost:15672) | Management UI (guest/guest) |
| 📦 MinIO Console | [http://localhost:9001](http://localhost:9001) | Object Storage UI |

### Cài đặt thủ công (Development)

<details>
<summary>📋 Hướng dẫn chi tiết</summary>

#### 1. Backend

```bash
cd Backend
python -m venv venv
source venv/bin/activate       # Linux/macOS
pip install -r requirements.txt

# Khởi chạy (yêu cầu PostgreSQL, RabbitMQ, MinIO đang chạy)
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

#### 2. ML Models (Training)

```bash
cd models
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Huấn luyện pipeline end-to-end
python src/pipeline.py --pipeline

# Dự đoán từ video
python src/pipeline.py --predict --video "path/to/video.mp4" --hours 24
```

#### 3. Frontend

```bash
cd frontend
npm install

# Development server
npm run dev        # → http://localhost:3000
```

#### 4. AI Workers

```bash
# Terminal 1 — Worker đếm xe
cd models/src
python mock_worker_counting.py

# Terminal 2 — Worker dự đoán
python mock_worker_predicting.py
```

</details>

---

## 🔬 Chi tiết từng module

### 1. Vehicle Detection (YOLOv8)

Module **`recognition_model/`** sử dụng YOLOv8 Nano để phát hiện 4 loại phương tiện:

```
car | motorcycle | bus | truck
```

- **Input**: Frame video → resize & preprocess
- **Output**: Bounding boxes + class labels + confidence scores
- **Density Label**: Tính tổng diện tích bbox / diện tích frame → phân loại:
  - `empty` (Vắng) — diện tích ≤ ngưỡng thấp
  - `normal` (Bình thường) — diện tích trung bình
  - `crowded` (Tắc đường) — diện tích ≥ ngưỡng cao

### 2. Weather Classification

Model custom **`weather-report.pt`** phân loại thời tiết từ frame video:

```
sunny → Clear  |  rainy → Rain  |  foggy → Fog  |  night → Clear
```

### 3. Hybrid Prophet + LSTM Pipeline

#### Giai đoạn Training

```
Raw CSV Data
    │
    ▼
┌─────────────────────┐
│  Prophet Extractor  │  → Trích xuất trend (y_hat_prophet)
└─────────┬───────────┘
          ▼
┌─────────────────────┐
│  Data Preprocessor  │  → Feature engineering + MinMaxScaler
│  6 features/step:   │
│  • traffic_status   │
│  • holiday          │
│  • day_of_week      │
│  • hour             │
│  • weather          │
│  • y_hat_prophet    │
└─────────┬───────────┘
          ▼
┌─────────────────────┐
│  LSTM Classifier    │  → 2-layer LSTM → Softmax (3 classes)
│  Architecture:      │
│  LSTM(128) → Drop   │
│  LSTM(64)  → Drop   │
│  BatchNorm → Dense  │
│  Dense(3, softmax)  │
└─────────────────────┘
```

#### Giai đoạn Prediction (Autoregressive)

- Sử dụng **sliding window** (lookback = 14 steps)
- Cơ chế **cuốn chiếu**: kết quả dự đoán step `t` trở thành input cho step `t+1`
- Dự đoán liên tục **24h** (hoặc tùy chỉnh) vào tương lai

#### Output Classes

| Label | Tên | Mô tả |
|---|---|---|
| 0 | Vắng | Ít phương tiện, giao thông thông thoáng |
| 1 | Bình thường | Lưu lượng trung bình, di chuyển ổn định |
| 2 | Tắc đường | Mật độ cao, di chuyển chậm hoặc ùn tắc |

### 4. Message Queue Workers

Hệ thống sử dụng **2 worker** chạy bất đồng bộ qua RabbitMQ:

| Worker | Queue | Chức năng |
|---|---|---|
| **Worker 1** (Counting) | `traffic_counting_queue` | YOLO đếm xe → Weather classify → Aggregate |
| **Worker 2** (Predicting) | `traffic_prediction_queue` | Load LSTM model → Autoregressive predict |

---

## 📡 API Endpoints

| Method | Endpoint | Mô tả |
|---|---|---|
| `GET` | `/` | Redirect → Swagger Docs |
| `GET` | `/health` | Health check |
| `POST` | `/api/v1/upload` | Upload video giao thông |
| `GET` | `/api/v1/analysis/{task_id}` | Lấy kết quả phân tích theo task |

> 📝 Xem chi tiết tại **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## 📊 Kết quả mô hình

### Training Visualizations

<p align="center">
  <img src="models/figures/hybrid_training_history.png" width="45%" alt="Training History" />
  <img src="models/figures/hybrid_confusion_matrix.png" width="45%" alt="Confusion Matrix" />
</p>

<p align="center">
  <img src="models/figures/hybrid_prediction_timeline.png" width="90%" alt="Prediction Timeline" />
</p>

### Prophet Trend Analysis

<p align="center">
  <img src="models/figures/prophet_trend_vs_actual.png" width="90%" alt="Prophet Trend vs Actual" />
</p>

### 24h Future Prediction

<p align="center">
  <img src="models/figures/future_24h_congestion.png" width="90%" alt="24h Congestion Prediction" />
</p>

---

## 🧪 Đánh giá mô hình

Chạy script đánh giá trên tập test:

```bash
python evaluate_model.py
```

Output bao gồm **Accuracy** và **Classification Report** cho 3 lớp:

```
              precision    recall  f1-score   support

    0: Vắng       ...       ...      ...        ...
1: Bình thường    ...       ...      ...        ...
  2: Tắc đường    ...       ...      ...        ...

      accuracy                        ...
```

---

## 👥 Tác giả

**Duy Mạnh** — [@duymanh1606](https://github.com/duymanh1606)

---

## 📄 Giấy phép

Dự án này được phân phối dưới giấy phép **MIT License**. Xem file [LICENSE](LICENSE) để biết thêm chi tiết.

---

<p align="center">
  <b>⭐ Nếu dự án hữu ích, hãy cho một star trên GitHub!</b>
</p>
