// components/dashboard/KpiCards.tsx
'use client';

import { Bike, Car, Truck, Bus, Users } from 'lucide-react';
import { VehicleCount } from '@/lib/api';

interface KpiCardsProps {
  total: number;
  counts: VehicleCount;
}

interface KpiItem {
  key: keyof VehicleCount | 'total';
  label: string;
  icon: React.ElementType;
  color: string;
  bgColor: string;
  borderColor: string;
  value: number;
  unit: string;
}

export default function KpiCards({ total, counts }: KpiCardsProps) {
  const items: KpiItem[] = [
    {
      key: 'total',
      label: 'Tổng phương tiện',
      icon: Users,
      color: '#00f5ff',
      bgColor: 'rgba(0,245,255,0.08)',
      borderColor: 'rgba(0,245,255,0.25)',
      value: total,
      unit: 'xe',
    },
    {
      key: 'motorcycle',
      label: 'Xe máy',
      icon: Bike,
      color: '#a855f7',
      bgColor: 'rgba(168,85,247,0.07)',
      borderColor: 'rgba(168,85,247,0.2)',
      value: counts.motorcycle,
      unit: 'xe',
    },
    {
      key: 'car',
      label: 'Ô tô',
      icon: Car,
      color: '#0080ff',
      bgColor: 'rgba(0,128,255,0.07)',
      borderColor: 'rgba(0,128,255,0.2)',
      value: counts.car,
      unit: 'xe',
    },
    {
      key: 'truck',
      label: 'Xe tải',
      icon: Truck,
      color: '#f59e0b',
      bgColor: 'rgba(245,158,11,0.07)',
      borderColor: 'rgba(245,158,11,0.2)',
      value: counts.truck,
      unit: 'xe',
    },
    {
      key: 'bus',
      label: 'Xe buýt',
      icon: Bus,
      color: '#10b981',
      bgColor: 'rgba(16,185,129,0.07)',
      borderColor: 'rgba(16,185,129,0.2)',
      value: counts.bus,
      unit: 'xe',
    },
  ];

  return (
    <div className="space-y-2">
      <p className="text-[10px] font-mono text-slate-600 uppercase tracking-widest px-1">KPI nhanh</p>

      {/* Total - full width */}
      <div className="p-4 rounded-xl transition-all duration-200 hover:scale-[1.01]"
        style={{
          background: items[0].bgColor,
          border: `1px solid ${items[0].borderColor}`,
          boxShadow: '0 0 25px rgba(0,245,255,0.08)',
        }}>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl flex items-center justify-center"
              style={{ background: 'rgba(0,245,255,0.12)', border: '1px solid rgba(0,245,255,0.2)' }}>
              <Users className="w-4.5 h-4.5 text-cyan-400" style={{ width: '18px', height: '18px' }} />
            </div>
            <div>
              <p className="text-[11px] text-slate-500">Tổng phương tiện đếm được</p>
              <div className="flex items-baseline gap-1">
                <span className="text-2xl font-bold font-mono" style={{ color: '#00f5ff' }}>
                  {total.toLocaleString()}
                </span>
                <span className="text-xs text-slate-600">xe</span>
              </div>
            </div>
          </div>
          <div className="text-right">
            <p className="text-[10px] text-slate-600">100%</p>
            <p className="text-[10px] text-slate-700 font-mono">tổng cộng</p>
          </div>
        </div>
      </div>

      {/* Vehicle type grid */}
      <div className="grid grid-cols-2 gap-2">
        {items.slice(1).map((item) => {
          const Icon = item.icon;
          const pct = total > 0 ? Math.round((item.value / total) * 100) : 0;

          return (
            <div key={item.key}
              className="p-3.5 rounded-xl transition-all duration-200 hover:scale-[1.02] cursor-default"
              style={{
                background: item.bgColor,
                border: `1px solid ${item.borderColor}`,
              }}>
              <div className="flex items-center gap-2 mb-2">
                <div className="w-7 h-7 rounded-lg flex items-center justify-center flex-shrink-0"
                  style={{ background: `${item.color}18`, border: `1px solid ${item.color}30` }}>
                  <Icon className="w-3.5 h-3.5" style={{ color: item.color }} />
                </div>
                <p className="text-[11px] text-slate-500 truncate">{item.label}</p>
              </div>
              <div className="flex items-end justify-between">
                <span className="text-lg font-bold font-mono" style={{ color: item.color }}>
                  {item.value.toLocaleString()}
                </span>
                <span className="text-[10px] text-slate-700 font-mono pb-0.5">{pct}%</span>
              </div>
              {/* Mini bar */}
              <div className="mt-2 h-0.5 rounded-full" style={{ background: 'rgba(255,255,255,0.06)' }}>
                <div className="h-full rounded-full transition-all duration-700"
                  style={{ width: `${pct}%`, background: item.color }} />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
