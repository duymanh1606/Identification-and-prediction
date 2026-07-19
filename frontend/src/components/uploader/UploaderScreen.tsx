// components/uploader/UploaderScreen.tsx
'use client';

import { Info, RefreshCw } from 'lucide-react';
import DropZone from './DropZone';
import ProgressStepper from './ProgressStepper';
import { useAppStore } from '@/lib/store';
import clsx from 'clsx';

export default function UploaderScreen() {
  const { state, resetAll } = useAppStore();
  const isProcessing = ['pending', 'counting', 'predicting'].includes(state.taskStatus);
  const isDone = state.taskStatus === 'completed';

  return (
    <div className="h-full overflow-y-auto p-6">
      <div className="max-w-2xl mx-auto space-y-6">
        {/* Page title */}
        <div className="animate-fade-in-up">
          <h2 className="text-xl font-bold text-slate-100" style={{ fontFamily: 'var(--font-display)', letterSpacing: '0.04em' }}>
            Tải lên Video Giao thông
          </h2>
          <p className="text-sm text-slate-500 mt-1">
            Hệ thống sẽ tự động đếm phương tiện và dự báo mật độ lưu lượng
          </p>
        </div>

        {/* Info banner */}
        <div className="p-3.5 rounded-xl flex items-start gap-3 animate-fade-in-up"
          style={{ background: 'rgba(0,128,255,0.06)', border: '1px solid rgba(0,128,255,0.18)' }}>
          <Info className="w-4 h-4 text-blue-400 flex-shrink-0 mt-0.5" />
          <div>
            <p className="text-xs text-slate-400 leading-relaxed">
              Hệ thống xử lý tự động theo pipeline 4 bước: <span className="text-blue-400">Hàng đợi</span> →{' '}
              <span className="text-cyan-400">Đếm xe AI</span> →{' '}
              <span className="text-purple-400">Dự báo</span> →{' '}
              <span className="text-emerald-400">Hoàn tất</span>.
              Thời gian xử lý trung bình 15-30 giây.
            </p>
          </div>
        </div>

        {/* Upload section */}
        <div className="glass-card p-5 animate-fade-in-up" style={{ animationDelay: '0.1s' }}>
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-semibold text-slate-300">Chọn tệp video</h3>
            {(isProcessing || isDone || state.taskStatus === 'failed') && (
              <button
                onClick={resetAll}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs text-slate-500 hover:text-slate-300 hover:bg-white/5 transition-all"
              >
                <RefreshCw className="w-3 h-3" />
                Làm mới
              </button>
            )}
          </div>
          <DropZone />
        </div>

        {/* Progress section */}
        {state.taskId && (
          <div className={clsx('glass-card p-5', isDone ? 'glow-border-cyan' : '')}
            style={{ animationDelay: '0.2s' }}>
            <ProgressStepper />
          </div>
        )}

        {/* Success CTA */}
        {isDone && state.analysisResult && (
          <div className="p-5 rounded-2xl animate-fade-in-up flex items-center justify-between"
            style={{
              background: 'linear-gradient(135deg, rgba(16,185,129,0.1), rgba(0,245,255,0.06))',
              border: '1px solid rgba(16,185,129,0.3)',
              boxShadow: '0 0 30px rgba(16,185,129,0.1)',
            }}>
            <div>
              <p className="text-sm font-semibold text-emerald-400">🎉 Phân tích hoàn tất!</p>
              <p className="text-xs text-slate-500 mt-0.5">Kết quả đã sẵn sàng để xem trực quan hóa</p>
            </div>
            <button
              onClick={() => {}} // handled by clicking dashboard tab
              className="btn-primary px-4 py-2 rounded-xl text-xs font-semibold"
              style={{ fontFamily: 'var(--font-display)', letterSpacing: '0.05em' }}
            >
              Xem Dashboard →
            </button>
          </div>
        )}

        {/* Loading result state */}
        {state.isLoadingResult && (
          <div className="glass-card p-5 animate-fade-in-up flex items-center gap-3">
            <div className="w-8 h-8 border-2 border-cyan-400/20 border-t-cyan-400 rounded-full animate-spin flex-shrink-0" />
            <div>
              <p className="text-sm text-slate-300">Đang tải kết quả phân tích...</p>
              <p className="text-xs text-slate-600">Vui lòng đợi trong giây lát</p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
