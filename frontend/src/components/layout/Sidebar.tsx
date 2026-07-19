// components/layout/Sidebar.tsx
'use client';

import { Activity, Upload, BarChart3, Settings, Radio, ChevronRight } from 'lucide-react';
import { useAppStore } from '@/lib/store';
import clsx from 'clsx';

const navItems = [
  { id: 'uploader', label: 'Tải lên', sublabel: 'Upload & Monitor', icon: Upload },
  { id: 'dashboard', label: 'Phân tích', sublabel: 'Analytics Dashboard', icon: BarChart3 },
] as const;

export default function Sidebar() {
  const { state, dispatch } = useAppStore();

  return (
    <aside className="w-64 flex-shrink-0 flex flex-col h-full relative">
      {/* Glass background */}
      <div className="absolute inset-0 glass-card rounded-none rounded-r-0" style={{ borderRadius: 0, borderTop: 'none', borderBottom: 'none', borderLeft: 'none' }} />

      <div className="relative z-10 flex flex-col h-full p-4">
        {/* Logo */}
        <div className="mb-8 pt-2">
          <div className="flex items-center gap-3 mb-1">
            <div className="relative">
              <div className="w-9 h-9 rounded-xl flex items-center justify-center"
                style={{ background: 'linear-gradient(135deg, rgba(0,245,255,0.2), rgba(0,128,255,0.15))', border: '1px solid rgba(0,245,255,0.3)' }}>
                <Radio className="w-5 h-5 text-cyan-400" />
              </div>
              <span className="absolute -top-1 -right-1 w-2.5 h-2.5 bg-cyan-400 rounded-full animate-pulse-glow" />
            </div>
            <div>
              <h1 className="text-sm font-bold text-gradient-cyan" style={{ fontFamily: 'var(--font-display)', letterSpacing: '0.05em' }}>
                TRAFFIC AI
              </h1>
              <p className="text-[10px] text-slate-500 font-mono">Analytics v1.0</p>
            </div>
          </div>
          <div className="h-px w-full mt-4" style={{ background: 'linear-gradient(90deg, rgba(0,245,255,0.3), transparent)' }} />
        </div>

        {/* Navigation */}
        <nav className="flex-1 space-y-1">
          <p className="text-[10px] font-semibold text-slate-600 uppercase tracking-widest mb-3 px-2">Điều hướng</p>
          {navItems.map(({ id, label, sublabel, icon: Icon }) => {
            const isActive = state.activeTab === id;
            const isDisabled = id === 'dashboard' && !state.analysisResult;

            return (
              <button
                key={id}
                onClick={() => !isDisabled && dispatch({ type: 'SET_TAB', tab: id as 'uploader' | 'dashboard' })}
                disabled={isDisabled}
                className={clsx(
                  'w-full flex items-center gap-3 px-3 py-3 rounded-xl transition-all duration-200 group relative',
                  isActive
                    ? 'text-cyan-300'
                    : isDisabled
                    ? 'text-slate-700 cursor-not-allowed'
                    : 'text-slate-400 hover:text-slate-200 cursor-pointer'
                )}
                style={isActive ? {
                  background: 'linear-gradient(135deg, rgba(0,245,255,0.1), rgba(0,128,255,0.07))',
                  border: '1px solid rgba(0,245,255,0.2)',
                  boxShadow: '0 0 20px rgba(0,245,255,0.07)',
                } : {
                  background: 'transparent',
                  border: '1px solid transparent',
                }}
              >
                {isActive && (
                  <span className="absolute left-0 top-1/2 -translate-y-1/2 w-0.5 h-6 rounded-full bg-cyan-400" />
                )}
                <div className={clsx(
                  'w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 transition-all',
                  isActive
                    ? 'bg-cyan-400/15 text-cyan-400'
                    : isDisabled
                    ? 'bg-white/3 text-slate-700'
                    : 'bg-white/5 text-slate-500 group-hover:bg-white/8 group-hover:text-slate-300'
                )}>
                  <Icon className="w-4 h-4" />
                </div>
                <div className="flex-1 text-left">
                  <p className={clsx('text-xs font-semibold', isActive ? 'text-cyan-300' : '')}>{label}</p>
                  <p className="text-[10px] text-slate-600">{sublabel}</p>
                </div>
                {isActive && <ChevronRight className="w-3 h-3 text-cyan-500 flex-shrink-0" />}
              </button>
            );
          })}
        </nav>

        {/* Task status indicator */}
        {state.taskId && state.taskStatus !== 'idle' && (
          <div className="mt-4 p-3 rounded-xl" style={{ background: 'rgba(0,245,255,0.04)', border: '1px solid rgba(0,245,255,0.12)' }}>
            <div className="flex items-center gap-2 mb-2">
              <Activity className="w-3 h-3 text-cyan-500" />
              <span className="text-[10px] text-slate-500 font-mono uppercase tracking-wider">Tác vụ hiện tại</span>
            </div>
            <p className="text-[11px] text-cyan-400 font-mono truncate">{state.taskId}</p>
            <div className="mt-2 flex items-center gap-2">
              <div className={clsx('status-dot', ['pending','counting','predicting'].includes(state.taskStatus) ? 'active' : '')}
                style={{ background: state.taskStatus === 'completed' ? '#10b981' : state.taskStatus === 'failed' ? '#ef4444' : '#00f5ff' }} />
              <span className="text-[10px] capitalize text-slate-400">{state.taskStatus}</span>
            </div>
            <div className="mt-2 w-full h-1 rounded-full bg-white/5 overflow-hidden">
              <div className="h-full rounded-full transition-all duration-700"
                style={{ width: `${state.taskProgress}%`, background: 'linear-gradient(90deg, #00f5ff, #0080ff)' }} />
            </div>
          </div>
        )}

        {/* Bottom settings */}
        <div className="mt-4 pt-4" style={{ borderTop: '1px solid rgba(255,255,255,0.05)' }}>
          <button className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-slate-600 hover:text-slate-400 transition-colors group">
            <div className="w-7 h-7 rounded-lg flex items-center justify-center bg-white/3 group-hover:bg-white/6 transition-colors">
              <Settings className="w-3.5 h-3.5" />
            </div>
            <span className="text-xs">Cài đặt hệ thống</span>
          </button>
        </div>
      </div>
    </aside>
  );
}
