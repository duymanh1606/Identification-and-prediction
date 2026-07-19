// components/dashboard/TrafficChart.tsx
'use client';

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ReferenceLine,
} from 'recharts';
import { HistoricalDataPoint, PredictionDataPoint } from '@/lib/api';
import { TrendingUp } from 'lucide-react';

interface Props {
  historicalData: HistoricalDataPoint[];
  predictionData: PredictionDataPoint[];
}

// Merge historical + prediction for the chart
function buildChartData(
  historical: HistoricalDataPoint[],
  prediction: PredictionDataPoint[]
) {
  const hist = historical.map((d) => ({
    time: d.time,
    actual: d.totalVehicles,
    motorcycle: d.motorcycle,
    car: d.car,
    truck: d.truck,
    predicted: null as number | null,
    upper: null as number | null,
    lower: null as number | null,
    isPrediction: false,
  }));

  const pred = prediction.map((d) => ({
    time: d.time,
    actual: null as number | null,
    motorcycle: null as number | null,
    car: null as number | null,
    truck: null as number | null,
    predicted: d.predictedVehicles,
    upper: d.upperBound,
    lower: d.lowerBound,
    isPrediction: true,
  }));

  return [...hist, ...pred];
}

const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload?.length) return null;

  return (
    <div className="p-3 rounded-xl text-xs"
      style={{
        background: 'rgba(10,15,30,0.95)',
        border: '1px solid rgba(0,245,255,0.2)',
        backdropFilter: 'blur(20px)',
        boxShadow: '0 8px 32px rgba(0,0,0,0.5)',
      }}>
      <p className="font-mono text-slate-400 mb-2">{label}</p>
      {payload.map((entry: any) => (
        entry.value !== null && (
          <div key={entry.dataKey} className="flex items-center justify-between gap-4">
            <div className="flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full" style={{ background: entry.color }} />
              <span className="text-slate-400">{entry.name}</span>
            </div>
            <span className="font-mono font-semibold" style={{ color: entry.color }}>
              {entry.value}
            </span>
          </div>
        )
      ))}
    </div>
  );
};

export default function TrafficChart({ historicalData, predictionData }: Props) {
  const data = buildChartData(historicalData, predictionData);
  const splitTime = historicalData[historicalData.length - 1]?.time;

  return (
    <div className="glass-card p-5">
      {/* Header */}
      <div className="flex items-center justify-between mb-5">
        <div className="flex items-center gap-2">
          <TrendingUp className="w-4 h-4 text-cyan-500" />
          <div>
            <h3 className="text-sm font-semibold text-slate-300" style={{ fontFamily: 'var(--font-display)', letterSpacing: '0.04em' }}>
              BIẾN ĐỘNG & DỰ BÁO LƯU LƯỢNG
            </h3>
            <p className="text-[10px] text-slate-600 font-mono">Lịch sử video + Dự báo 30 phút tới</p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5">
            <span className="w-6 h-0.5 rounded-full" style={{ background: '#00f5ff' }} />
            <span className="text-[10px] text-slate-500">Thực tế</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-6 h-0.5 rounded-full border-t-2 border-dashed" style={{ borderColor: '#a855f7', display: 'block', height: 0 }} />
            <span className="text-[10px] text-slate-500">Dự báo</span>
          </div>
        </div>
      </div>

      {/* Chart */}
      <ResponsiveContainer width="100%" height={260}>
        <LineChart data={data} margin={{ top: 5, right: 10, left: -10, bottom: 5 }}>
          <CartesianGrid
            strokeDasharray="3 3"
            stroke="rgba(255,255,255,0.04)"
            vertical={false}
          />
          <XAxis
            dataKey="time"
            tick={{ fill: '#475569', fontSize: 10, fontFamily: 'JetBrains Mono' }}
            axisLine={{ stroke: 'rgba(255,255,255,0.06)' }}
            tickLine={false}
            interval="preserveStartEnd"
          />
          <YAxis
            tick={{ fill: '#475569', fontSize: 10, fontFamily: 'JetBrains Mono' }}
            axisLine={false}
            tickLine={false}
            width={30}
          />
          <Tooltip content={<CustomTooltip />} />

          {/* Split reference line */}
          {splitTime && (
            <ReferenceLine
              x={splitTime}
              stroke="rgba(255,255,255,0.15)"
              strokeDasharray="4 4"
              label={{
                value: 'Kết thúc video',
                position: 'top',
                fill: '#475569',
                fontSize: 9,
                fontFamily: 'JetBrains Mono',
              }}
            />
          )}

          {/* Historical lines */}
          <Line
            type="monotone"
            dataKey="actual"
            name="Tổng xe (thực tế)"
            stroke="#00f5ff"
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 4, fill: '#00f5ff', strokeWidth: 0 }}
            connectNulls={false}
          />
          <Line
            type="monotone"
            dataKey="motorcycle"
            name="Xe máy"
            stroke="#a855f7"
            strokeWidth={1.5}
            dot={false}
            activeDot={{ r: 3, fill: '#a855f7', strokeWidth: 0 }}
            connectNulls={false}
            opacity={0.8}
          />
          <Line
            type="monotone"
            dataKey="car"
            name="Ô tô"
            stroke="#0080ff"
            strokeWidth={1.5}
            dot={false}
            activeDot={{ r: 3, fill: '#0080ff', strokeWidth: 0 }}
            connectNulls={false}
            opacity={0.8}
          />
          <Line
            type="monotone"
            dataKey="truck"
            name="Xe tải"
            stroke="#f59e0b"
            strokeWidth={1.5}
            dot={false}
            activeDot={{ r: 3, fill: '#f59e0b', strokeWidth: 0 }}
            connectNulls={false}
            opacity={0.7}
          />

          {/* Prediction lines */}
          <Line
            type="monotone"
            dataKey="predicted"
            name="Dự báo (tổng)"
            stroke="#a855f7"
            strokeWidth={2}
            strokeDasharray="6 3"
            dot={false}
            activeDot={{ r: 4, fill: '#a855f7', strokeWidth: 0 }}
            connectNulls={false}
          />
          <Line
            type="monotone"
            dataKey="upper"
            name="Biên trên"
            stroke="#a855f7"
            strokeWidth={1}
            strokeDasharray="2 4"
            dot={false}
            opacity={0.35}
            connectNulls={false}
          />
          <Line
            type="monotone"
            dataKey="lower"
            name="Biên dưới"
            stroke="#a855f7"
            strokeWidth={1}
            strokeDasharray="2 4"
            dot={false}
            opacity={0.35}
            connectNulls={false}
          />
        </LineChart>
      </ResponsiveContainer>

      {/* Legend */}
      <div className="mt-3 pt-3 flex flex-wrap gap-x-4 gap-y-1.5"
        style={{ borderTop: '1px solid rgba(255,255,255,0.04)' }}>
        {[
          { color: '#00f5ff', label: 'Tổng xe (thực tế)' },
          { color: '#a855f7', label: 'Xe máy' },
          { color: '#0080ff', label: 'Ô tô' },
          { color: '#f59e0b', label: 'Xe tải' },
          { color: '#a855f7', label: 'Dự báo', dashed: true },
        ].map((item, i) => (
          <div key={i} className="flex items-center gap-1.5">
            {item.dashed ? (
              <svg width="20" height="3" className="flex-shrink-0">
                <line x1="0" y1="1.5" x2="20" y2="1.5" stroke={item.color} strokeWidth="2" strokeDasharray="4 2" />
              </svg>
            ) : (
              <span className="w-4 h-0.5 rounded-full flex-shrink-0" style={{ background: item.color }} />
            )}
            <span className="text-[10px] text-slate-600 font-mono">{item.label}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
