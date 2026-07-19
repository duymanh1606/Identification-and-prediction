// lib/api.ts
// API service - Connected to Backend (FastAPI)

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

export type TaskStatus = 'idle' | 'pending' | 'counting' | 'predicting' | 'completed' | 'failed';

export interface UploadResponse {
  success: boolean;
  task_id: string;
}

export interface TaskStatusResponse {
  task_id: string;
  status: TaskStatus;
  progress: number; // 0-100
  message: string;
}

export interface VehicleCount {
  motorcycle: number;
  car: number;
  truck: number;
  bus: number;
}

export interface HistoricalDataPoint {
  time: string;         // "00:00", "00:30", "01:00", ...
  totalVehicles: number;
  motorcycle: number;
  car: number;
  truck: number;
  bus: number;
}

export interface PredictionDataPoint {
  time: string;
  predictedVehicles: number;
  upperBound: number;
  lowerBound: number;
}

export type DensityLabel = 'congested' | 'normal' | 'clear';

export interface AnalysisResult {
  task_id: string;
  videoResultUrl: string;
  densityLabel: DensityLabel;
  densityScore: number; // 0-100
  totalVehicles: number;
  vehicleCounts: VehicleCount;
  historicalData: HistoricalDataPoint[];
  predictionData: PredictionDataPoint[];
}

// ─── Status mapping from Backend to Frontend ─────────────────────────────────
const statusMap: Record<string, TaskStatus> = {
  'PENDING': 'pending',
  'COUNTING': 'counting',
  'PREDICTING': 'predicting',
  'COMPLETED': 'completed',
  'FAILED': 'failed',
};

const progressMap: Record<TaskStatus, number> = {
  'idle': 0,
  'pending': 15,
  'counting': 45,
  'predicting': 75,
  'completed': 100,
  'failed': 0,
};

const statusMessages: Record<TaskStatus, string> = {
  idle: 'Chờ tệp video...',
  pending: 'Tác vụ đang trong hàng đợi xử lý...',
  counting: 'AI đang nhận diện và đếm phương tiện...',
  predicting: 'Mô hình đang chạy dự báo lưu lượng...',
  completed: 'Phân tích hoàn tất! Đang tải dữ liệu...',
  failed: 'Có lỗi xảy ra trong quá trình xử lý.',
};

// ─── POST /api/v1/videos/upload ──────────────────────────────────────────────
export async function uploadVideo(file: File): Promise<UploadResponse> {
  try {
    const formData = new FormData();
    formData.append('file', file);
    
    const response = await fetch(`${API_URL}/videos/upload`, {
      method: 'POST',
      body: formData,
    });
    
    if (!response.ok) {
      throw new Error(`Upload failed: ${response.statusText}`);
    }
    
    const data = await response.json();
    return {
      success: true,
      task_id: data.task_id,
    };
  } catch (error) {
    console.error('Upload error:', error);
    throw error;
  }
}

// ─── GET /api/v1/tasks/{task_id}/status ──────────────────────────────────────
export async function getTaskStatus(taskId: string): Promise<TaskStatusResponse> {
  try {
    const response = await fetch(`${API_URL}/tasks/${taskId}/status`, {
      method: 'GET',
    });
    
    if (!response.ok) {
      if (response.status === 404) {
        throw new Error('Task not found');
      }
      throw new Error(`Status check failed: ${response.statusText}`);
    }
    
    const data = await response.json();
    const status: TaskStatus = statusMap[data.status] || 'failed';
    
    return {
      task_id: taskId,
      status,
      progress: progressMap[status],
      message: statusMessages[status],
    };
  } catch (error) {
    console.error('Status check error:', error);
    throw error;
  }
}

// ─── GET /api/v1/tasks/{task_id}/analysis ────────────────────────────────────
export async function getAnalysisResult(taskId: string): Promise<AnalysisResult> {
  try {
    const response = await fetch(`${API_URL}/tasks/${taskId}/analysis`, {
      method: 'GET',
    });
    
    if (!response.ok) {
      if (response.status === 404) {
        throw new Error('Task not found');
      }
      throw new Error(`Analysis fetch failed: ${response.statusText}`);
    }
    
    const data = await response.json();
    
    // Transform Backend response to Frontend format
    const predictionData = (data.analysis_results?.prediction_chart_data || []).map((item: any) => ({
      time: item.time || 'N/A',
      predictedVehicles: item.predicted_vehicles || 0,
      upperBound: Math.round((item.predicted_vehicles || 0) * 1.15),
      lowerBound: Math.round((item.predicted_vehicles || 0) * 0.85),
    }));
    
    const historicalData = (data.analysis_results?.historical_chart_data || []).map((item: any) => ({
      time: item.time || item.time_block || 'N/A',
      totalVehicles: item.total_vehicles || item.count || 0,
      motorcycle: item.motorcycle || 0,
      car: item.car || 0,
      truck: item.truck || 0,
      bus: item.bus || 0,
    }));

    const totalVehicles = historicalData.reduce((sum: number, d: any) => sum + d.totalVehicles, 0);
    const avgPerInterval = totalVehicles / (historicalData.length || 1);
    const vehicleCounts = historicalData.reduce(
      (acc: VehicleCount, d: any) => ({
        motorcycle: acc.motorcycle + d.motorcycle,
        car: acc.car + d.car,
        truck: acc.truck + d.truck,
        bus: acc.bus + d.bus,
      }),
      { motorcycle: 0, car: 0, truck: 0, bus: 0 }
    );

    return {
      task_id: taskId,
      videoResultUrl: data.video_url || '',
      densityLabel: avgPerInterval > 40 ? 'congested' : avgPerInterval > 25 ? 'normal' : 'clear',
      densityScore: Math.min(100, Math.round(avgPerInterval * 2)),
      totalVehicles,
      vehicleCounts,
      historicalData,
      predictionData,
    };
  } catch (error) {
    console.error('Analysis fetch error:', error);
    throw error;
  }
}
