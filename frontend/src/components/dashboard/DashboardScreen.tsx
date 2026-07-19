// components/dashboard/DashboardScreen.tsx
'use client';

import { useAppStore } from '@/lib/store';
import VideoPlayer from './VideoPlayer';
import DensityIndicator from './DensityIndicator';
import KpiCards from './KpiCards';
import TrafficChart from './TrafficChart';
import { RefreshCw, Download, Share2, LayoutDashboard } from 'lucide-react';

export default function DashboardScreen() {
  const { state, resetAll } = useAppStore();
  const result = state.analysisResult;

  if (!result) {
    return (
      <div className="h-full flex flex-col items-center justify-center p-6">
        <div className="text-center max-w-sm">
          <div className="w-20 h-20 rounded-3xl flex items-center justify-center mx-auto mb-5"
            style={{ background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.07)' }}>
            <LayoutDashboard className="w-9 h-9 text-slate-700" />
          </div>
          <h3 className="text-base font-semibold text-slate-500 mb-2">Chưa có dữ liệu</h3>
          <p className="text-sm text-slate-700">
            Hãy tải lên video giao thông và chờ phân tích hoàn tất để xem bảng điều khiển
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="h-full overflow-y-auto">
      {/* Dashboard header bar */}
      <div className="sticky top-0 z-10 px-6 py-3 flex items-center justify-between"
        style={{
          background: 'rgba(3,7,18,0.85)',
          backdropFilter: 'blur(20px)',
          borderBottom: '1px solid rgba(255,255,255,0.05)',
        }}>
        <div>
          <p className="text-[10px] font-mono text-slate-600 uppercase tracking-widest">Task ID</p>
          <p className="text-xs font-mono text-cyan-500">{result.task_id}</p>
        </div>
        <div className="flex items-center gap-2">
          <button className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs text-slate-500 hover:text-slate-300 hover:bg-white/5 transition-all">
            <Download className="w-3 h-3" />
            Xuất báo cáo
          </button>
          <button className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs text-slate-500 hover:text-slate-300 hover:bg-white/5 transition-all">
            <Share2 className="w-3 h-3" />
            Chia sẻ
          </button>
          <button
            onClick={resetAll}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs btn-primary transition-all">
            <RefreshCw className="w-3 h-3" />
            Phân tích mới
          </button>
        </div>
      </div>

      {/* Main content */}
      <div className="p-6 space-y-6 animate-fade-in-up">
        {/* Top: two-column layout */}
        <div className="grid grid-cols-1 xl:grid-cols-5 gap-5">
          {/* Left: Video player (3/5) */}
          <div className="xl:col-span-3 space-y-5">
            <VideoPlayer src={result.videoResultUrl} />

            {/* Density indicator below video */}
            <DensityIndicator
              label={result.densityLabel}
              score={result.densityScore}
            />
          </div>

          {/* Right: KPI panel (2/5) */}
          <div className="xl:col-span-2">
            <KpiCards
              total={result.totalVehicles}
              counts={result.vehicleCounts}
            />
          </div>
        </div>

        {/* Bottom: Full-width chart */}
        <TrafficChart
          historicalData={result.historicalData}
          predictionData={result.predictionData}
        />

        {/* Footer info */}
        <div className="flex items-center justify-between pb-2">
          <p className="text-[10px] font-mono text-slate-700">
            Dữ liệu được thu thập từ video phân tích · AI Model: YOLOv8 · Prediction: LSTM
          </p>
          <p className="text-[10px] font-mono text-slate-700">
            © Traffic Analytics System
          </p>
        </div>
      </div>
    </div>
  );
}
