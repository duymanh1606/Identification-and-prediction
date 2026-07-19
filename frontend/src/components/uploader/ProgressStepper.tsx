// components/uploader/ProgressStepper.tsx
'use client';

import { Clock, Cpu, TrendingUp, CheckCircle2, XCircle, Loader2 } from 'lucide-react';
import { useAppStore } from '@/lib/store';
import { TaskStatus } from '@/lib/api';
import clsx from 'clsx';

interface Step {
  id: TaskStatus;
  label: string;
  sublabel: string;
  icon: React.ElementType;
  color: string;
  bgColor: string;
  borderColor: string;
}

const steps: Step[] = [
  {
    id: 'pending',
    label: 'Hàng đợi',
    sublabel: 'Tác vụ đang chờ xử lý',
    icon: Clock,
    color: '#f59e0b',
    bgColor: 'rgba(245,158,11,0.1)',
    borderColor: 'rgba(245,158,11,0.3)',
  },
  {
    id: 'counting',
    label: 'Đếm phương tiện',
    sublabel: 'AI nhận diện & đếm xe',
    icon: Cpu,
    color: '#00f5ff',
    bgColor: 'rgba(0,245,255,0.08)',
    borderColor: 'rgba(0,245,255,0.25)',
  },
  {
    id: 'predicting',
    label: 'Dự báo lưu lượng',
    sublabel: 'Mô hình tính toán xu hướng',
    icon: TrendingUp,
    color: '#a855f7',
    bgColor: 'rgba(168,85,247,0.08)',
    borderColor: 'rgba(168,85,247,0.25)',
  },
  {
    id: 'completed',
    label: 'Hoàn tất',
    sublabel: 'Sẵn sàng xem kết quả',
    icon: CheckCircle2,
    color: '#10b981',
    bgColor: 'rgba(16,185,129,0.08)',
    borderColor: 'rgba(16,185,129,0.25)',
  },
];

const stepOrder: TaskStatus[] = ['pending', 'counting', 'predicting', 'completed'];

function getStepState(stepId: TaskStatus, currentStatus: TaskStatus): 'idle' | 'active' | 'done' | 'error' {
  if (currentStatus === 'failed') return 'error';
  if (currentStatus === 'idle') return 'idle';
  const currentIdx = stepOrder.indexOf(currentStatus);
  const stepIdx = stepOrder.indexOf(stepId);
  if (stepIdx < currentIdx) return 'done';
  if (stepIdx === currentIdx) return 'active';
  return 'idle';
}

export default function ProgressStepper() {
  const { state } = useAppStore();
  const { taskStatus, taskMessage, taskProgress } = state;

  if (taskStatus === 'idle') return null;

  const isFailed = taskStatus === 'failed';

  return (
    <div className="animate-fade-in-up">
      {/* Header */}
      <div className="flex items-center justify-between mb-5">
        <div>
          <h3 className="text-sm font-semibold text-slate-300" style={{ fontFamily: 'var(--font-display)', letterSpacing: '0.04em' }}>
            TIẾN TRÌNH XỬ LÝ
          </h3>
          <p className="text-[11px] text-slate-600 mt-0.5 font-mono">{taskMessage}</p>
        </div>
        <div className="text-right">
          <span className="text-lg font-bold font-mono text-gradient-cyan">{taskProgress}%</span>
          <p className="text-[10px] text-slate-600">hoàn thành</p>
        </div>
      </div>

      {/* Global progress bar */}
      <div className="w-full h-1.5 rounded-full mb-6 overflow-hidden"
        style={{ background: 'rgba(255,255,255,0.05)' }}>
        <div
          className="h-full rounded-full transition-all duration-700 ease-out"
          style={{
            width: `${taskProgress}%`,
            background: isFailed
              ? '#ef4444'
              : 'linear-gradient(90deg, #00f5ff, #0080ff, #7c3aed)',
            boxShadow: isFailed ? '0 0 10px rgba(239,68,68,0.5)' : '0 0 15px rgba(0,245,255,0.4)',
          }}
        />
      </div>

      {/* Steps */}
      <div className="relative">
        {/* Vertical connector line */}
        <div className="absolute left-5 top-8 bottom-8 w-px"
          style={{ background: 'rgba(255,255,255,0.05)' }} />

        <div className="space-y-3">
          {steps.map((step, idx) => {
            const stepState = getStepState(step.id, taskStatus);
            const Icon = step.icon;
            const isActive = stepState === 'active';
            const isDone = stepState === 'done';
            const isError = stepState === 'error' && step.id === 'counting';

            return (
              <div key={step.id} className={clsx(
                'flex items-center gap-4 p-3.5 rounded-xl transition-all duration-500 relative z-10',
                isActive ? 'translate-x-1' : ''
              )}
                style={{
                  background: isActive ? step.bgColor : isDone ? 'rgba(16,185,129,0.04)' : 'rgba(255,255,255,0.02)',
                  border: `1px solid ${isActive ? step.borderColor : isDone ? 'rgba(16,185,129,0.15)' : 'rgba(255,255,255,0.05)'}`,
                  boxShadow: isActive ? `0 0 20px ${step.color}20` : 'none',
                }}>

                {/* Step icon */}
                <div className={clsx(
                  'w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0 transition-all duration-300',
                )}
                  style={{
                    background: isActive
                      ? `linear-gradient(135deg, ${step.color}25, ${step.color}10)`
                      : isDone
                      ? 'rgba(16,185,129,0.12)'
                      : 'rgba(255,255,255,0.04)',
                    border: `1px solid ${isActive ? step.color + '50' : isDone ? 'rgba(16,185,129,0.3)' : 'rgba(255,255,255,0.06)'}`,
                    boxShadow: isActive ? `0 0 15px ${step.color}30` : 'none',
                  }}>
                  {isError ? (
                    <XCircle className="w-5 h-5 text-red-400" />
                  ) : isDone ? (
                    <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                  ) : isActive ? (
                    <Loader2 className="w-5 h-5 animate-spin" style={{ color: step.color }} />
                  ) : (
                    <Icon className="w-5 h-5 text-slate-600" />
                  )}
                </div>

                {/* Step info */}
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <p className={clsx(
                      'text-sm font-semibold transition-colors',
                      isActive ? 'text-slate-100' : isDone ? 'text-emerald-400' : 'text-slate-600'
                    )}>
                      {step.label}
                    </p>
                    {isActive && (
                      <span className="flex gap-0.5">
                        {[0, 1, 2].map(i => (
                          <span key={i} className="w-1 h-1 rounded-full"
                            style={{
                              background: step.color,
                              animation: `dot-bounce 1.4s ease-in-out ${i * 0.16}s infinite`,
                            }} />
                        ))}
                      </span>
                    )}
                  </div>
                  <p className={clsx(
                    'text-[11px] transition-colors font-mono',
                    isActive ? 'text-slate-400' : 'text-slate-700'
                  )}>
                    {step.sublabel}
                  </p>
                </div>

                {/* Step number / checkmark */}
                <div className={clsx(
                  'w-6 h-6 rounded-full flex items-center justify-center text-[10px] font-bold flex-shrink-0 transition-all font-mono',
                  isActive ? 'text-white' : isDone ? 'text-emerald-400' : 'text-slate-700'
                )}
                  style={{
                    background: isActive
                      ? step.color
                      : isDone
                      ? 'rgba(16,185,129,0.2)'
                      : 'rgba(255,255,255,0.04)',
                    boxShadow: isActive ? `0 0 12px ${step.color}60` : 'none',
                  }}>
                  {isDone ? '✓' : idx + 1}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Failed state */}
      {isFailed && (
        <div className="mt-4 p-3 rounded-xl animate-fade-in-up flex items-center gap-2"
          style={{ background: 'rgba(239,68,68,0.08)', border: '1px solid rgba(239,68,68,0.25)' }}>
          <XCircle className="w-4 h-4 text-red-400 flex-shrink-0" />
          <p className="text-xs text-red-400">Tác vụ gặp lỗi. Vui lòng tải lên lại video.</p>
        </div>
      )}
    </div>
  );
}
