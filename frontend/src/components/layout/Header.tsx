// components/layout/Header.tsx
'use client';

import { Bell } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useAppStore } from '@/lib/store';
import clsx from 'clsx';

const tabLabels = {
  uploader: { title: 'Tải lên & Giám sát', sub: 'Upload & Progress Monitor' },
  dashboard: { title: 'Bảng phân tích tập trung', sub: 'Traffic Analytics Dashboard' },
};

export default function Header() {
  const { state } = useAppStore();
  const label = tabLabels[state.activeTab];
  const isLive = ['pending', 'counting', 'predicting'].includes(state.taskStatus);

  return (
    <header className="h-16 flex-shrink-0 flex items-center justify-between px-6"
      style={{ borderBottom: '1px solid rgba(255,255,255,0.05)', background: 'rgba(3,7,18,0.4)', backdropFilter: 'blur(10px)' }}>
      {/* Left: breadcrumb */}
      <div className="flex items-center gap-3">
        <div>
          <h2 className="text-sm font-semibold text-slate-200" style={{ fontFamily: 'var(--font-display)', letterSpacing: '0.03em' }}>
            {label.title}
          </h2>
          <p className="text-[10px] text-slate-600 font-mono">{label.sub}</p>
        </div>

        {isLive && (
          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full"
            style={{ background: 'rgba(0,245,255,0.08)', border: '1px solid rgba(0,245,255,0.2)' }}>
            <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-pulse" />
            <span className="text-[10px] text-cyan-400 font-mono uppercase tracking-wider">LIVE</span>
          </div>
        )}
      </div>

      {/* Right: status bar */}
      <div className="flex items-center gap-4">

        <button className={clsx(
          'relative w-8 h-8 rounded-xl flex items-center justify-center transition-all',
          'hover:bg-white/8 text-slate-500 hover:text-slate-300'
        )}>
          <Bell className="w-4 h-4" />
          {state.taskStatus === 'completed' && (
            <span className="absolute top-1 right-1 w-2 h-2 bg-cyan-400 rounded-full animate-pulse" />
          )}
        </button>
      </div>
    </header>
  );
}
