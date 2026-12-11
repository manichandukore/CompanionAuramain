import React from 'react';
import { TodayHealthMetrics } from '../../../types/smartwatch';
import {
  Heart,
  Droplets,
  Footprints,
  Moon,
  Flame,
  Timer,
  TrendingUp,
  CheckCircle2,
} from 'lucide-react';

interface TodayOverviewGridProps {
  metrics: TodayHealthMetrics;
}

export const TodayOverviewGrid: React.FC<TodayOverviewGridProps> = ({ metrics }) => {
  return (
    <div className="space-y-3">
      {/* Section Header */}
      <div className="flex items-center justify-between flex-wrap gap-2">
        <div>
          <h3 className="text-lg font-bold text-[#24364B]">Today's Health Overview</h3>
          <p className="text-xs text-[#526274]">
            Continuous vitals and daily activity streams captured from your wearable.
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-[#EFF5FB] text-[#285F9C] border border-[#285F9C]/20">
          <span className="w-1.5 h-1.5 rounded-full bg-[#285F9C]" />
          Sample Data
        </span>
      </div>

      {/* 6 Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-3.5">
        {/* 1. Heart Rate */}
        <div className="bg-white rounded-2xl border-2 border-[#006269]/35 hover:border-[#006269] p-4 flex flex-col justify-between shadow-md hover:shadow-lg transition-all">
          <div>
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-[#526274]">Heart Rate</span>
              <div className="w-8 h-8 rounded-lg bg-red-50 text-red-600 flex items-center justify-center shrink-0">
                <Heart className="w-4 h-4 fill-red-500" />
              </div>
            </div>

            <div className="mt-3 flex items-baseline gap-1.5">
              <span className="text-2xl sm:text-3xl font-bold text-[#24364B]">{metrics.heartRate.current}</span>
              <span className="text-xs font-bold text-[#526274]">{metrics.heartRate.unit}</span>
            </div>

            <p className="text-xs text-[#526274] mt-1">
              Resting: <strong className="text-[#24364B]">{metrics.heartRate.resting} BPM</strong>
            </p>
          </div>

          <div className="mt-3 pt-2.5 border-t border-[#DCE4EC]/70 flex items-center gap-1.5 text-[11px] text-[#3B8664] font-medium">
            <TrendingUp className="w-3.5 h-3.5 shrink-0" />
            <span className="truncate">{metrics.heartRate.trendLabel}</span>
          </div>
        </div>

        {/* 2. Blood Oxygen */}
        <div className="bg-white rounded-2xl border-2 border-[#006269]/35 hover:border-[#006269] p-4 flex flex-col justify-between shadow-md hover:shadow-lg transition-all">
          <div>
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-[#526274]">Blood Oxygen</span>
              <div className="w-8 h-8 rounded-lg bg-sky-50 text-sky-600 flex items-center justify-center shrink-0">
                <Droplets className="w-4 h-4" />
              </div>
            </div>

            <div className="mt-3 flex items-baseline gap-1.5">
              <span className="text-2xl sm:text-3xl font-bold text-[#24364B]">{metrics.bloodOxygen.current}</span>
              <span className="text-xs font-bold text-[#526274]">{metrics.bloodOxygen.unit}</span>
            </div>

            {/* Simple Visual Gauge Bar */}
            <div className="w-full bg-[#F7F9FC] h-2 rounded-full overflow-hidden mt-2.5 border border-[#DCE4EC]">
              <div
                className="bg-[#285F9C] h-full rounded-full transition-all duration-500"
                style={{ width: `${Math.min(100, metrics.bloodOxygen.current)}%` }}
              />
            </div>
          </div>

          <div className="mt-3 pt-2.5 border-t border-[#DCE4EC]/70 flex items-center gap-1.5 text-[11px] text-[#3B8664] font-medium">
            <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
            <span className="truncate">{metrics.bloodOxygen.statusLabel}</span>
          </div>
        </div>

        {/* 3. Steps */}
        <div className="bg-white rounded-2xl border-2 border-[#006269]/35 hover:border-[#006269] p-4 flex flex-col justify-between shadow-md hover:shadow-lg transition-all">
          <div>
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-[#526274]">Steps</span>
              <div className="w-8 h-8 rounded-lg bg-blue-50 text-[#285F9C] flex items-center justify-center shrink-0">
                <Footprints className="w-4 h-4" />
              </div>
            </div>

            <div className="mt-3 flex items-baseline gap-1.5">
              <span className="text-2xl sm:text-3xl font-bold text-[#24364B]">
                {metrics.steps.current.toLocaleString()}
              </span>
              <span className="text-xs text-[#526274]">steps</span>
            </div>

            {/* Steps Progress */}
            <div className="w-full bg-[#F7F9FC] h-2 rounded-full overflow-hidden mt-2.5 border border-[#DCE4EC]">
              <div
                className="bg-[#285F9C] h-full rounded-full transition-all duration-500"
                style={{ width: `${Math.min(100, metrics.steps.percentage)}%` }}
              />
            </div>
          </div>

          <div className="mt-3 pt-2.5 border-t border-[#DCE4EC]/70 flex items-center justify-between text-[11px] text-[#526274]">
            <span>Goal: {metrics.steps.goal.toLocaleString()}</span>
            <span className="font-bold text-[#285F9C]">{metrics.steps.percentage}%</span>
          </div>
        </div>

        {/* 4. Sleep */}
        <div className="bg-white rounded-2xl border-2 border-[#006269]/35 hover:border-[#006269] p-4 flex flex-col justify-between shadow-md hover:shadow-lg transition-all">
          <div>
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-[#526274]">Sleep</span>
              <div className="w-8 h-8 rounded-lg bg-indigo-50 text-indigo-600 flex items-center justify-center shrink-0">
                <Moon className="w-4 h-4" />
              </div>
            </div>

            <div className="mt-3 flex items-baseline gap-1.5">
              <span className="text-2xl sm:text-3xl font-bold text-[#24364B]">
                {metrics.sleep.formattedDuration}
              </span>
            </div>

            <p className="text-xs text-[#526274] mt-1">
              Quality Score: <strong className="text-[#24364B]">{metrics.sleep.qualityScore}/100</strong>
            </p>
          </div>

          <div className="mt-3 pt-2.5 border-t border-[#DCE4EC]/70 flex items-center gap-1.5 text-[11px] text-[#3B8664] font-medium">
            <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
            <span>Restful Night Sleep</span>
          </div>
        </div>

        {/* 5. Calories Burned */}
        <div className="bg-white rounded-2xl border-2 border-[#006269]/35 hover:border-[#006269] p-4 flex flex-col justify-between shadow-md hover:shadow-lg transition-all">
          <div>
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-[#526274]">Calories</span>
              <div className="w-8 h-8 rounded-lg bg-amber-50 text-amber-600 flex items-center justify-center shrink-0">
                <Flame className="w-4 h-4" />
              </div>
            </div>

            <div className="mt-3 flex items-baseline gap-1.5">
              <span className="text-2xl sm:text-3xl font-bold text-[#24364B]">{metrics.calories.burnedKcal}</span>
              <span className="text-xs font-bold text-[#526274]">kcal</span>
            </div>

            <p className="text-xs text-[#526274] mt-1">Active movement burn</p>
          </div>

          <div className="mt-3 pt-2.5 border-t border-[#DCE4EC]/70 text-[11px] text-[#526274]">
            Target: <strong>{metrics.calories.goalKcal} kcal</strong>
          </div>
        </div>

        {/* 6. Active Minutes */}
        <div className="bg-white rounded-2xl border-2 border-[#006269]/35 hover:border-[#006269] p-4 flex flex-col justify-between shadow-md hover:shadow-lg transition-all">
          <div>
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-[#526274]">Active Mins</span>
              <div className="w-8 h-8 rounded-lg bg-emerald-50 text-emerald-600 flex items-center justify-center shrink-0">
                <Timer className="w-4 h-4" />
              </div>
            </div>

            <div className="mt-3 flex items-baseline gap-1.5">
              <span className="text-2xl sm:text-3xl font-bold text-[#24364B]">{metrics.activeMinutes.current}</span>
              <span className="text-xs font-bold text-[#526274]">min</span>
            </div>

            <p className="text-xs text-[#526274] mt-1">Brisk walking &amp; stretch</p>
          </div>

          <div className="mt-3 pt-2.5 border-t border-[#DCE4EC]/70 text-[11px] text-[#3B8664] font-medium">
            Goal: 60 min daily
          </div>
        </div>
      </div>
    </div>
  );
};

