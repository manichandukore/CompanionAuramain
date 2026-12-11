import React, { useState } from 'react';
import { HeartRateAnalysisData } from '../../../types/smartwatch';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';
import { Heart, Activity, ArrowUpRight, ArrowDownRight, Info } from 'lucide-react';

interface HeartRateAnalysisSectionProps {
  data: HeartRateAnalysisData;
  timeframe: 'today' | '7d' | '30d';
  onTimeframeChange: (tf: 'today' | '7d' | '30d') => void;
  isLoading?: boolean;
}

export const HeartRateAnalysisSection: React.FC<HeartRateAnalysisSectionProps> = ({
  data,
  timeframe,
  onTimeframeChange,
  isLoading = false,
}) => {
  return (
    <div className="bg-white rounded-2xl border border-[#DCE4EC] p-5 sm:p-6 shadow-xs">
      {/* Header with Title & Filter Tabs */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-[#DCE4EC]">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-red-50 text-red-600 flex items-center justify-center shrink-0">
            <Heart className="w-5 h-5 fill-red-500" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-[#24364B]">Heart Rate Analysis</h3>
            <p className="text-xs text-[#526274]">
              Continuous photoplethysmography (PPG) pulse monitoring throughout the day.
            </p>
          </div>
        </div>

        {/* Timeframe Filter Tabs */}
        <div className="inline-flex p-1 rounded-xl bg-[#F7F9FC] border border-[#DCE4EC] text-xs font-semibold self-start sm:self-auto">
          {(
            [
              { id: 'today', label: 'Today' },
              { id: '7d', label: '7 Days' },
              { id: '30d', label: '30 Days' },
            ] as const
          ).map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => onTimeframeChange(tab.id)}
              className={`min-h-[36px] px-3.5 py-1.5 rounded-lg transition-all ${
                timeframe === tab.id
                  ? 'bg-white text-[#285F9C] font-bold shadow-xs border border-[#DCE4EC]'
                  : 'text-[#526274] hover:text-[#24364B]'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* 4 Summary Stat Tiles */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 my-5">
        <div className="bg-[#F7F9FC] p-3.5 rounded-xl border border-[#DCE4EC]">
          <span className="text-[11px] font-bold uppercase tracking-wider text-[#526274]">Average Rate</span>
          <div className="flex items-baseline gap-1 mt-1">
            <span className="text-2xl font-bold text-[#24364B]">{data.averageBpm}</span>
            <span className="text-xs text-[#526274]">BPM</span>
          </div>
          <span className="text-[11px] text-[#3B8664] font-medium">Within normal clinical range</span>
        </div>

        <div className="bg-[#F7F9FC] p-3.5 rounded-xl border border-[#DCE4EC]">
          <span className="text-[11px] font-bold uppercase tracking-wider text-[#526274]">Resting Baseline</span>
          <div className="flex items-baseline gap-1 mt-1">
            <span className="text-2xl font-bold text-[#285F9C]">{data.restingBpm}</span>
            <span className="text-xs text-[#526274]">BPM</span>
          </div>
          <span className="text-[11px] text-[#526274]">Measured while calm &amp; seated</span>
        </div>

        <div className="bg-[#F7F9FC] p-3.5 rounded-xl border border-[#DCE4EC]">
          <span className="text-[11px] font-bold uppercase tracking-wider text-[#526274]">Highest Reading</span>
          <div className="flex items-baseline gap-1 mt-1">
            <span className="text-2xl font-bold text-red-600">{data.highestBpm}</span>
            <span className="text-xs text-[#526274]">BPM</span>
          </div>
          <span className="text-[11px] text-[#526274] truncate block" title={data.highestTime}>
            {data.highestTime}
          </span>
        </div>

        <div className="bg-[#F7F9FC] p-3.5 rounded-xl border border-[#DCE4EC]">
          <span className="text-[11px] font-bold uppercase tracking-wider text-[#526274]">Lowest Reading</span>
          <div className="flex items-baseline gap-1 mt-1">
            <span className="text-2xl font-bold text-[#285F9C]">{data.lowestBpm}</span>
            <span className="text-xs text-[#526274]">BPM</span>
          </div>
          <span className="text-[11px] text-[#526274] truncate block" title={data.lowestTime}>
            {data.lowestTime}
          </span>
        </div>
      </div>

      {/* Main Line Chart */}
      <div className="h-64 sm:h-72 w-full pt-2">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data.dataPoints} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
            <XAxis
              dataKey="time"
              stroke="#94A3B8"
              fontSize={11}
              tickLine={false}
              axisLine={{ stroke: '#E2E8F0' }}
            />
            <YAxis
              domain={[50, 110]}
              stroke="#94A3B8"
              fontSize={11}
              tickLine={false}
              axisLine={false}
              unit=" bpm"
            />
            <Tooltip
              content={({ active, payload, label }) => {
                if (active && payload && payload.length) {
                  const val = payload[0].value;
                  const item = payload[0].payload;
                  return (
                    <div className="bg-white p-2.5 rounded-xl shadow-md border border-[#DCE4EC] text-xs">
                      <p className="font-bold text-[#24364B]">{label}</p>
                      <p className="text-red-600 font-semibold mt-0.5">
                        Pulse: <span className="font-bold text-base">{val}</span> BPM
                      </p>
                      <p className="text-[11px] text-[#526274] mt-0.5 capitalize">
                        Status: {item.category || 'Normal'}
                      </p>
                    </div>
                  );
                }
                return null;
              }}
            />
            {/* Resting Baseline Reference Line */}
            <Line
              type="monotone"
              dataKey="resting"
              stroke="#94A3B8"
              strokeWidth={1.5}
              strokeDasharray="4 4"
              dot={false}
              name="Resting Baseline"
            />
            {/* Main Pulse Line */}
            <Line
              type="monotone"
              dataKey="bpm"
              stroke="#EF4444"
              strokeWidth={2.5}
              dot={{ r: 3, fill: '#EF4444', stroke: '#FFFFFF', strokeWidth: 1.5 }}
              activeDot={{ r: 6, fill: '#DC2626', stroke: '#FFFFFF', strokeWidth: 2 }}
              name="Heart Rate"
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Chart Footer Legend & Senior Tip */}
      <div className="mt-4 pt-3 border-t border-[#DCE4EC] flex flex-wrap items-center justify-between gap-3 text-xs text-[#526274]">
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-1.5">
            <span className="w-3 h-0.5 bg-red-500 rounded" />
            <span>Measured Pulse (BPM)</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-3 h-0.5 bg-slate-400 border-dashed rounded" />
            <span>Resting Baseline (68 BPM)</span>
          </div>
        </div>
        <div className="flex items-center gap-1 text-[11px] text-[#285F9C]">
          <Info className="w-3.5 h-3.5" />
          <span>Resting heart rate between 60–100 BPM is considered normal for older adults.</span>
        </div>
      </div>
    </div>
  );
};

