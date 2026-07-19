# Traffic Analytics Dashboard — Frontend

Hệ thống Đếm lưu lượng Giao thông và Dự báo Mật độ đường  
**Stack**: Next.js 14 (App Router) · Tailwind CSS · Recharts · Lucide React

---

## 🚀 Cài đặt & Chạy

```bash
# Cài dependencies
npm install

# Chạy development server
npm run dev

# Build production
npm run build && npm start
```

Truy cập: http://localhost:3000

---

## 📁 Cấu trúc thư mục

```
src/
├── app/
│   ├── layout.tsx          # Root layout + global metadata
│   └── page.tsx            # Trang chính + AppProvider
├── components/
│   ├── layout/
│   │   ├── Sidebar.tsx     # Sidebar điều hướng (Glassmorphism)
│   │   └── Header.tsx      # Header bar + đồng hồ thời gian thực
│   ├── uploader/
│   │   ├── DropZone.tsx    # Drag & Drop upload + validation
│   │   ├── ProgressStepper.tsx  # 4-step pipeline stepper
│   │   └── UploaderScreen.tsx   # Màn hình 1: Upload & Monitor
│   └── dashboard/
│       ├── VideoPlayer.tsx       # Video player có controls
│       ├── DensityIndicator.tsx  # Khối màu mật độ giao thông
│       ├── KpiCards.tsx          # KPI nhanh theo loại xe
│       ├── TrafficChart.tsx      # Line chart lịch sử + dự báo
│       └── DashboardScreen.tsx   # Màn hình 2: Analytics Dashboard
├── lib/
│   ├── api.ts              # Mock API service (thay bằng fetch thật)
│   └── store.tsx           # Global state (React Context + useReducer)
└── styles/
    └── globals.css         # CSS toàn cục + design system
```

---

## 🔌 Tích hợp API thật

Mở `src/lib/api.ts` và thay các hàm mock bằng `fetch()` thật:

### POST /api/upload-video
```ts
export async function uploadVideo(file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append('video', file);
  const res = await fetch('http://your-backend/api/upload-video', {
    method: 'POST',
    body: formData,
  });
  return res.json();
}
```

### GET /api/task-status?id=xxx
```ts
export async function getTaskStatus(taskId: string): Promise<TaskStatusResponse> {
  const res = await fetch(`http://your-backend/api/task-status?id=${taskId}`);
  return res.json();
}
```

### GET /api/analysis-result?id=xxx
```ts
export async function getAnalysisResult(taskId: string): Promise<AnalysisResult> {
  const res = await fetch(`http://your-backend/api/analysis-result?id=${taskId}`);
  return res.json();
}
```

---

## 📊 Schema dữ liệu Backend cần trả về

### TaskStatusResponse
```json
{
  "task_id": "task-123",
  "status": "counting",       // "pending" | "counting" | "predicting" | "completed" | "failed"
  "progress": 45,             // 0-100
  "message": "AI đang đếm phương tiện..."
}
```

### AnalysisResult
```json
{
  "task_id": "task-123",
  "videoResultUrl": "https://minio.example.com/result-video.mp4",
  "densityLabel": "normal",   // "congested" | "normal" | "clear"
  "densityScore": 62,         // 0-100
  "totalVehicles": 348,
  "vehicleCounts": {
    "motorcycle": 180,
    "car": 110,
    "truck": 38,
    "bus": 20
  },
  "historicalData": [
    {
      "time": "00:00",
      "totalVehicles": 25,
      "motorcycle": 13,
      "car": 8,
      "truck": 3,
      "bus": 1
    }
  ],
  "predictionData": [
    {
      "time": "05:00",
      "predictedVehicles": 42,
      "upperBound": 50,
      "lowerBound": 34
    }
  ]
}
```

---

## 🎨 Design System

- **Theme**: Dark Glassmorphism
- **Font chính**: Exo 2 (body) + Orbitron (display/headings) + JetBrains Mono (code/metrics)
- **Màu nền**: `#030712` → `#0a0f1e` → `#0d1526`
- **Accent chính**: `#00f5ff` (Cyan) · `#0080ff` (Blue) · `#a855f7` (Purple)
- **Status màu**: Đỏ `#ef4444` · Vàng `#f59e0b` · Xanh `#10b981`

---

## ⚙️ Polling Logic

Frontend tự động polling `GET /api/task-status` mỗi **2 giây** sau khi upload xong.  
Khi `status === "completed"`, dừng polling và gọi `GET /api/analysis-result`.  
Interval được quản lý bằng `useRef` để tránh memory leak.
