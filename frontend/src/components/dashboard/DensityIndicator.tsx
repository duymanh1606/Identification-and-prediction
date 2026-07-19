// components/dashboard/DensityIndicator.tsx
'use client';

import { AlertTriangle, CheckCircle, Zap } from 'lucide-react';
import { DensityLabel } from '@/lib/api';

interface DensityConfig {
  label: string;
  sublabel: string;
  icon: React.ElementType;
  color: string;
  glowColor: string;
  bg: string;
  border: string;
  gradient: string;
  emoji: string;
}

const densityConfig: Record<DensityLabel, DensityConfig> = {
  congested: {
    label: 'Ùn tắc',
    sublabel: 'Mật độ cao — Lưu thông bị nghẽn',
    icon: AlertTriangle,
    color: '#ef4444',
    glowColor: 'rgba(239,68,68,0.4)',
    bg: 'rgba(239,68,68,0.08)',
    border: 'rgba(239,68,68,0.3)',
    gradient: 'linear-gradient(135deg, rgba(239,68,68,0.15), rgba(220,38,38,0.08))',
    emoji: '🔴',
  },
  normal: {
    label: 'Bình thường',
    sublabel: 'Mật độ vừa — Lưu thông ổn định',
    icon: Zap,
    color: '#f59e0b',
    glowColor: 'rgba(245,158,11,0.4)',
    bg: 'rgba(245,158,11,0.06)',
    border: 'rgba(245,158,11,0.3)',
    gradient: 'linear-gradient(135deg, rgba(245,158,11,0.12), rgba(217,119,6,0.06))',
    emoji: '🟡',
  },
  clear: {
    label: 'Thông thoáng',
    sublabel: 'Mật độ thấp — Lưu thông tốt',
    icon: CheckCircle,
    color: '#10b981',
    glowColor: 'rgba(16,185,129,0.4)',
    bg: 'rgba(16,185,129,0.06)',
    border: 'rgba(16,185,129,0.3)',
    gradient: 'linear-gradient(135deg, rgba(16,185,129,0.12), rgba(5,150,105,0.06))',
    emoji: '🟢',
  },
};

interface Props {
  label: DensityLabel;
  score: number;
}

export default function DensityIndicator({ label, score }: Props) {
  const cfg = densityConfig[label];
  const Icon = cfg.icon;

  // Score bar segments
  const segments = 20;
  const filledSegments = Math.round((score / 100) * segments);

  return (
    <div className="glass-card p-5 relative overflow-hidden"
      style={{
        background: cfg.gradient,
        border: `1px solid ${cfg.border}`,
        boxShadow: `0 0 40px ${cfg.glowColor}`,
      }}>
      {/* Background glow */}
      <div className="absolute inset-0 opacity-20 pointer-events-none"
        style={{
          background: `radial-gradient(ellipse at 30% 50%, ${cfg.color}30, transparent 70%)`,
        }} />

      <div className="relative z-10">
        {/* Top row */}
        <div className="flex items-start justify-between mb-4">
          <div>
            <p className="text-[10px] font-mono text-slate-500 uppercase tracking-widest mb-1">Mật độ hiện tại</p>
            <div className="flex items-center gap-2">
              <span className="text-2xl">{cfg.emoji}</span>
              <h3 className="text-2xl font-bold" style={{ color: cfg.color, fontFamily: 'var(--font-display)', letterSpacing: '0.04em' }}>
                {cfg.label.toUpperCase()}
              </h3>
            </div>
            <p className="text-xs mt-1" style={{ color: cfg.color + 'bb' }}>{cfg.sublabel}</p>
          </div>

          <div className="w-14 h-14 rounded-2xl flex items-center justify-center flex-shrink-0"
            style={{
              background: `${cfg.color}20`,
              border: `1px solid ${cfg.color}40`,
              boxShadow: `0 0 20px ${cfg.color}30`,
            }}>
            <Icon className="w-7 h-7" style={{ color: cfg.color }} />
          </div>
        </div>

        {/* Score segments */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-[10px] text-slate-600 font-mono">Mức độ tắc nghẽn</span>
            <span className="text-sm font-bold font-mono" style={{ color: cfg.color }}>{score}%</span>
          </div>
          <div className="flex gap-0.5">
            {Array.from({ length: segments }).map((_, i) => (
              <div
                key={i}
                className="flex-1 h-2 rounded-sm transition-all duration-300"
                style={{
                  background: i < filledSegments ? cfg.color : 'rgba(255,255,255,0.06)',
                  boxShadow: i < filledSegments ? `0 0 4px ${cfg.color}60` : 'none',
                  transitionDelay: `${i * 30}ms`,
                }}
              />
            ))}
          </div>
          <div className="flex justify-between text-[9px] font-mono text-slate-700">
            <span>Thưa thớt</span>
            <span>Vừa phải</span>
            <span>Đông đúc</span>
          </div>
        </div>
      </div>
    </div>
  );
}
