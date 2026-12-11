import React from 'react';
import { ActivityAnalysisData } from '../../../types/smartwatch';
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
import { Footprints, Flame, Timer, Compass, CheckCircle2, Award } from 'lucide-react';

interface ActivityMonitoringSectionProps {
  data: ActivityAnalysisData;
}

export const ActivityMonitoringSection: React.FC<ActivityMonitoringSectionProps> = ({ data }) => {
  const percentage = Math.min(100, Math.round((data.dailySteps / data.stepGoal) * 100));

  return (
    <div className="bg-white rounded-2xl border border-[#DCE4EC] p-5 sm:p-6 shadow-xs">
      {/* Header with Title & Encouragement Message */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-[#DCE4EC]">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-blue-50 text-[#285F9C] flex items-center justify-center shrink-0">
            <Footprints className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-[#24364B]">Activity &amp; Movement Goals</h3>
            <p className="text-xs text-[#526274]">
              Daily ambulatory cadence and aerobic pacing tracked via wrist accelerometers.
            </p>
          </div>
        </div>

        {/* Progress Badge */}
        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-[#EFF5FB] border border-[#285F9C]/20 text-xs self-start sm:self-auto">
          <Award className="w-4 h-4 text-[#285F9C]" />
          <span className="text-[#24364B] font-semibold">{percentage}% of Daily Goal</span>
        </div>
      </div>

      {/* Friendly Encouragement Banner */}
      <div className="my-4 p-3.5 rounded-xl bg-[#EFF5FB] border border-[#285F9C]/20 flex items-center gap-3">
        <CheckCircle2 className="w-5 h-5 text-[#285F9C] shrink-0" />
        <p className="text-xs sm:text-sm font-semibold text-[#24364B]">
          {data.encouragementMessage}
        </p>
      </div>

      {/* 4 Activity Metric Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 my-5">
        <div className="bg-[#F7F9FC] p-3.5 rounded-xl border border-[#DCE4EC]">
          <span className="text-[11px] font-bold uppercase tracking-wider text-[#526274] flex items-center gap-1">
            <Footprints className="w-3.5 h-3.5 text-[#285F9C]" />
            Steps Today
          </span>
          <div className="mt-1 flex items-baseline gap-1">
            <span className="text-xl sm:text-2xl font-bold text-[#24364B]">
              {data.dailySteps.toLocaleString()}
            </span>
          </div>
          <span className="text-[11px] text-[#526274]">Goal: {data.stepGoal.toLocaleString()}</span>
        </div>

        <div className="bg-[#F7F9FC] p-3.5 rounded-xl border border-[#DCE4EC]">
          <span className="text-[11px] font-bold uppercase tracking-wider text-[#526274] flex items-center gap-1">
            <Compass className="w-3.5 h-3.5 text-[#285F9C]" />
            Distance
          </span>
          <div className="mt-1 flex items-baseline gap-1">
            <span className="text-xl sm:text-2xl font-bold text-[#24364B]">{data.distanceKm}</span>
            <span className="text-xs text-[#526274]">km</span>
          </div>
          <span className="text-[11px] text-[#3B8664] font-medium">Brisk outdoor walk</span>
        </div>

        <div className="bg-[#F7F9FC] p-3.5 rounded-xl border border-[#DCE4EC]">
          <span className="text-[11px] font-bold uppercase tracking-wider text-[#526274] flex items-center gap-1">
            <Timer className="w-3.5 h-3.5 text-[#285F9C]" />
            Active Mins
          </span>
          <div className="mt-1 flex items-baseline gap-1">
            <span className="text-xl sm:text-2xl font-bold text-[#24364B]">{data.activeMinutes}</span>
            <span className="text-xs text-[#526274]">min</span>
          </div>
          <span className="text-[11px] text-[#526274]">Target: 60 min</span>
        </div>

        <div className="bg-[#F7F9FC] p-3.5 rounded-xl border border-[#DCE4EC]">
          <span className="text-[11px] font-bold uppercase tracking-wider text-[#526274] flex items-center gap-1">
            <Flame className="w-3.5 h-3.5 text-amber-600" />
            Calories
          </span>
          <div className="mt-1 flex items-baseline gap-1">
            <span className="text-xl sm:text-2xl font-bold text-[#24364B]">{data.caloriesBurned}</span>
            <span className="text-xs text-[#526274]">kcal</span>
          </div>
          <span className="text-[11px] text-[#526274]">Active energy expenditure</span>
        </div>
      </div>

      {/* Weekly Activity Trend Chart */}
      <div className="pt-2">
        <div className="flex items-center justify-between mb-3">
          <span className="text-sm font-bold text-[#24364B]">7-Day Step Progression</span>
          <span className="text-xs text-[#526274]">Dashed Line: 8,000 Step Goal</span>
        </div>

        <div className="h-56 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data.weeklyTrend} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
              <XAxis dataKey="day" stroke="#94A3B8" fontSize={11} tickLine={false} axisLine={{ stroke: '#E2E8F0' }} />
              <YAxis domain={[0, 10000]} stroke="#94A3B8" fontSize={11} tickLine={false} axisLine={false} />
              <Tooltip
                content={({ active, payload, label }) => {
                  if (active && payload && payload.length) {
                    const item = payload[0].payload;
                    return (
                      <div className="bg-white p-2.5 rounded-xl shadow-md border border-[#DCE4EC] text-xs">
                        <p className="font-bold text-[#24364B]">{label} ({item.date})</p>
                        <p className="text-[#285F9C] font-semibold mt-0.5">
                          Steps: <span className="font-bold">{item.steps.toLocaleString()}</span>
                        </p>
                        <p className="text-[11px] text-[#526274]">
                          Distance: {item.distanceKm} km • Active: {item.activeMinutes}m • {item.calories} kcal
                        </p>
                      </div>
                    );
                  }
                  return null;
                }}
              />
              <ReferenceLine y={data.stepGoal} stroke="#3B8664" strokeDasharray="4 4" label={{ value: '8,000 Goal', fill: '#3B8664', fontSize: 10, position: 'insideTopRight' }} />
              <Bar dataKey="steps" fill="#285F9C" radius={[6, 6, 0, 0]} barSize={28} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
};

