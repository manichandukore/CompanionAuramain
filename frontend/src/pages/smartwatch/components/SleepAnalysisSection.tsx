import React from 'react';
import { SleepAnalysisData } from '../../../types/smartwatch';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ReferenceLine,
} from 'recharts';
import { Moon, Sparkles, Bed, Clock, ShieldCheck } from 'lucide-react';

interface SleepAnalysisSectionProps {
  data: SleepAnalysisData;
}

export const SleepAnalysisSection: React.FC<SleepAnalysisSectionProps> = ({ data }) => {
  return (
    <div className="bg-white rounded-2xl border border-[#DCE4EC] p-5 sm:p-6 shadow-xs">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-[#DCE4EC]">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center shrink-0">
            <Moon className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-[#24364B]">Sleep Architecture &amp; Stages</h3>
            <p className="text-xs text-[#526274]">
              Overnight polysomnography proxy measuring restorative deep, light, and REM sleep cycles.
            </p>
          </div>
        </div>

        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-[#F7F9FC] border border-[#DCE4EC] text-xs self-start sm:self-auto">
          <Clock className="w-4 h-4 text-indigo-600" />
          <span className="text-[#526274]">Total Sleep:</span>
          <strong className="text-[#24364B] font-bold text-sm">{data.totalDuration}</strong>
        </div>
      </div>

      {/* Sleep Stages Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 my-5">
        {data.stages.map((stg) => (
          <div
            key={stg.stage}
            className="p-3.5 rounded-xl border border-[#DCE4EC] bg-[#F7F9FC] flex flex-col justify-between"
          >
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-bold uppercase tracking-wider text-[#526274]">
                {stg.stage}
              </span>
              <span
                className="w-2.5 h-2.5 rounded-full"
                style={{ backgroundColor: stg.color }}
              />
            </div>

            <div className="mt-2">
              <span className="text-xl font-bold text-[#24364B]">
                {Math.floor(stg.durationMinutes / 60) > 0
                  ? `${Math.floor(stg.durationMinutes / 60)}h ${stg.durationMinutes % 60}m`
                  : `${stg.durationMinutes}m`}
              </span>
            </div>

            <div className="mt-2 text-xs text-[#526274]">
              {stg.percentage}% of total sleep
            </div>
          </div>
        ))}
      </div>

      {/* Sleep Stage Visual Timeline (Stacked Horizontal Bar) */}
      <div className="space-y-2 mb-6">
        <div className="flex items-center justify-between text-xs text-[#526274]">
          <span className="font-semibold text-[#24364B]">Overnight Stage Timeline</span>
          <span>11:00 PM – 06:30 AM (7h 25m)</span>
        </div>

        {/* Multi-segment Progress Bar */}
        <div className="h-6 w-full rounded-xl overflow-hidden flex bg-slate-100 border border-[#DCE4EC] p-0.5 shadow-inner">
          {data.stages.map((stg) => (
            <div
              key={stg.stage}
              className="h-full first:rounded-l-lg last:rounded-r-lg transition-all relative group"
              style={{
                width: `${stg.percentage}%`,
                backgroundColor: stg.color,
              }}
              title={`${stg.label} (${stg.percentage}%)`}
            />
          ))}
        </div>

        {/* Timeline Legend */}
        <div className="flex flex-wrap items-center gap-4 text-xs pt-1 text-[#526274]">
          {data.stages.map((stg) => (
            <div key={stg.stage} className="flex items-center gap-1.5">
              <span
                className="w-3 h-3 rounded"
                style={{ backgroundColor: stg.color }}
              />
              <span>{stg.label}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Weekly Sleep Trend Chart */}
      <div className="pt-4 border-t border-[#DCE4EC]">
        <div className="flex items-center justify-between mb-3">
          <span className="text-sm font-bold text-[#24364B]">7-Day Sleep Duration Trend</span>
          <span className="text-xs text-[#526274]">Target: 7.0 hrs / night</span>
        </div>

        <div className="h-56 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data.weeklyTrend} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
              <XAxis dataKey="day" stroke="#94A3B8" fontSize={11} tickLine={false} axisLine={{ stroke: '#E2E8F0' }} />
              <YAxis domain={[0, 10]} stroke="#94A3B8" fontSize={11} tickLine={false} axisLine={false} unit="h" />
              <Tooltip
                content={({ active, payload, label }) => {
                  if (active && payload && payload.length) {
                    const item = payload[0].payload;
                    return (
                      <div className="bg-white p-2.5 rounded-xl shadow-md border border-[#DCE4EC] text-xs">
                        <p className="font-bold text-[#24364B]">{label} ({item.date})</p>
                        <p className="text-indigo-600 font-semibold mt-0.5">
                          Total Sleep: <span className="font-bold">{item.hours}h</span>
                        </p>
                        <p className="text-[11px] text-[#526274]">
                          Deep Sleep: {item.deepHours}h • Quality: {item.quality}%
                        </p>
                      </div>
                    );
                  }
                  return null;
                }}
              />
              <ReferenceLine y={7.0} stroke="#285F9C" strokeDasharray="4 4" label={{ value: 'Target 7h', fill: '#285F9C', fontSize: 10, position: 'insideTopRight' }} />
              <Bar dataKey="hours" fill="#4F46E5" radius={[6, 6, 0, 0]} barSize={28} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
};

