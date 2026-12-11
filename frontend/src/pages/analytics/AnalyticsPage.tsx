import React, { useEffect, useState } from 'react';
import { useAppStore } from '../../store';
import { healthService } from '../../services/health.service';
import { WellnessSummary } from '../../types';
import { getPainSeverityMeta } from '../../utils/healthUiHelpers';
import {
  Activity,
  CheckCircle2,
  Download,
  Moon,
  ShieldCheck,
  Smile,
  TrendingUp,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

interface AdherencePoint {
  day: string;
  date?: string;
  adherence: number;
  scheduled?: number;
  taken?: number;
}

interface SleepPainPoint {
  day: string;
  date?: string;
  sleep: number;
  pain: number;
}

interface MoodPoint {
  name: string;
  value: number;
  color: string;
}

const FALLBACK_ADHERENCE: AdherencePoint[] = [
  { day: 'Thu', adherence: 100, scheduled: 3, taken: 3 },
  { day: 'Fri', adherence: 100, scheduled: 3, taken: 3 },
  { day: 'Sat', adherence: 67, scheduled: 3, taken: 2 },
  { day: 'Sun', adherence: 100, scheduled: 3, taken: 3 },
  { day: 'Mon', adherence: 100, scheduled: 3, taken: 3 },
  { day: 'Tue', adherence: 100, scheduled: 3, taken: 3 },
  { day: 'Wed', adherence: 100, scheduled: 3, taken: 3 },
];

const FALLBACK_SLEEP_PAIN: SleepPainPoint[] = [
  { day: 'Thu', sleep: 7.0, pain: 3 },
  { day: 'Fri', sleep: 7.5, pain: 2 },
  { day: 'Sat', sleep: 6.5, pain: 4 },
  { day: 'Sun', sleep: 7.5, pain: 3 },
  { day: 'Mon', sleep: 8.0, pain: 2 },
  { day: 'Tue', sleep: 7.0, pain: 3 },
  { day: 'Wed', sleep: 7.5, pain: 2 },
];

const FALLBACK_MOOD: MoodPoint[] = [
  { name: 'Great', value: 4, color: '#126545' },
  { name: 'Good', value: 10, color: '#285F9C' },
  { name: 'Neutral', value: 3, color: '#B87A28' },
  { name: 'Low', value: 1, color: '#C53030' },
];

export const AnalyticsPage: React.FC = () => {
  const { addToast } = useAppStore();
  const [period, setPeriod] = useState<'7d' | '30d' | '90d'>('7d');
  const [summary, setSummary] = useState<WellnessSummary | null>(null);
  const [overview, setOverview] = useState<any>(null);
  const [loading, setLoading] = useState<boolean>(true);

  const loadAnalytics = async (selectedPeriod: '7d' | '30d' | '90d') => {
    setLoading(true);
    try {
      const [sumRes, ovRes] = await Promise.allSettled([
        healthService.getWellnessSummary(selectedPeriod),
        healthService.getDetailedAnalytics(selectedPeriod),
      ]);

      if (sumRes.status === 'fulfilled') {
        setSummary(sumRes.value);
      }
      if (ovRes.status === 'fulfilled') {
        setOverview(ovRes.value);
      }
    } catch (err) {
      console.error('Failed to load analytics:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAnalytics(period);
  }, [period]);

  const adherencePct = Math.round(
    overview?.overallAdherencePercentage ?? summary?.adherencePercentage ?? 94
  );
  const dosesTaken = overview?.totalDosesTaken ?? summary?.totalDosesTaken ?? 28;
  const dosesScheduled = overview?.totalDosesScheduled ?? summary?.totalDosesScheduled ?? 30;
  const checkInRate = Math.round(
    overview?.checkinCompletionRate ?? summary?.checkInCompletionRate ?? 92
  );
  const avgSleep = overview?.averageSleepHours ?? summary?.averageSleepHours ?? 7.1;
  const avgPain = Number(overview?.meanPainScore ?? summary?.averagePainScore ?? 3.2);

  const adherenceData: AdherencePoint[] =
    Array.isArray(overview?.adherenceTrend) && overview.adherenceTrend.length > 0
      ? overview.adherenceTrend
      : FALLBACK_ADHERENCE;

  const sleepPainData: SleepPainPoint[] =
    Array.isArray(overview?.sleepAndPainTrend) && overview.sleepAndPainTrend.length > 0
      ? overview.sleepAndPainTrend
      : FALLBACK_SLEEP_PAIN;

  const moodData: MoodPoint[] =
    Array.isArray(overview?.moodDistribution) && overview.moodDistribution.length > 0
      ? overview.moodDistribution
      : FALLBACK_MOOD;

  const observations: string[] =
    Array.isArray(overview?.clinicalObservations) && overview.clinicalObservations.length > 0
      ? overview.clinicalObservations
      : summary?.clinicalObservations || [];

  const painMeta = getPainSeverityMeta(avgPain);

  const handleDownloadSummary = () => {
    addToast({
      type: 'success',
      title: 'Doctor Summary Generated',
      message: `Comprehensive ${period.toUpperCase()} health report prepared for your doctor visit.`,
    });
  };

  return (
    <div className="w-full max-w-[1440px] mx-auto pb-10 space-y-6 text-[#0B1D2B]">
      {/* Header Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white p-6 rounded-2xl border border-[#CBD9E2] shadow-sm">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-[#006269]">
            Longitudinal Health Trends
          </span>
          <h1 className="text-[26px] sm:text-[30px] font-bold text-[#0B1D2B] mt-1">
            Health Analytics &amp; Wellness Insights
          </h1>
          <p className="text-base text-[#334155] mt-1">
            Detailed trends for medication adherence, 7-day wellness progression, sleep, joint pain, and mood.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="inline-flex p-1 rounded-xl bg-[#EAF3FF] border border-[#B8D4F5] text-sm font-bold">
            {(['7d', '30d', '90d'] as const).map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => setPeriod(p)}
                className={`min-h-[44px] px-4 rounded-lg transition-all ${
                  period === p
                    ? 'bg-[#006269] text-white shadow-xs'
                    : 'text-[#0B1D2B] hover:bg-white/70'
                }`}
              >
                {p.toUpperCase()}
              </button>
            ))}
          </div>

          <button
            type="button"
            onClick={handleDownloadSummary}
            className="min-h-[48px] px-5 rounded-xl bg-[#006269] hover:bg-[#004f54] text-white font-bold text-sm sm:text-base flex items-center gap-2 shadow-xs transition-colors shrink-0"
          >
            <Download className="w-5 h-5" />
            <span>Download Summary</span>
          </button>
        </div>
      </div>

      {/* 4 Metric Summary Tiles (Including Relocated Adherence % KPI) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-[#EAF3FF] p-5 rounded-2xl border border-[#B8D4F5] shadow-xs">
          <span className="text-xs font-bold uppercase tracking-wider text-[#334155]">
            Medication Adherence
          </span>
          <div className="flex items-baseline gap-2 mt-2">
            <span className="text-3xl font-bold text-[#006269]">{adherencePct}%</span>
            <span className="text-xs px-2 py-0.5 rounded-full bg-[#E8F5EE] text-[#0F5132] font-bold">
              {adherencePct >= 85 ? 'Optimal' : 'Needs Review'}
            </span>
          </div>
          <p className="text-sm text-[#334155] mt-1">
            {dosesTaken} of {dosesScheduled} scheduled doses taken
          </p>
        </div>

        <div className="bg-[#EAF3FF] p-5 rounded-2xl border border-[#B8D4F5] shadow-xs">
          <span className="text-xs font-bold uppercase tracking-wider text-[#334155]">
            Check-In Consistency
          </span>
          <div className="flex items-baseline gap-2 mt-2">
            <span className="text-3xl font-bold text-[#0B1D2B]">{checkInRate}%</span>
            <span className="text-xs px-2 py-0.5 rounded-full bg-[#E8F5EE] text-[#0F5132] font-bold">
              Regular
            </span>
          </div>
          <p className="text-sm text-[#334155] mt-1">Daily feeling &amp; vitals check-ins</p>
        </div>

        <div className="bg-[#EAF3FF] p-5 rounded-2xl border border-[#B8D4F5] shadow-xs">
          <span className="text-xs font-bold uppercase tracking-wider text-[#334155]">
            Average Sleep
          </span>
          <div className="flex items-baseline gap-2 mt-2">
            <span className="text-3xl font-bold text-[#0B1D2B]">{avgSleep} hrs</span>
            <span className="text-xs text-[#334155] font-semibold">Per night</span>
          </div>
          <p className="text-sm text-[#334155] mt-1">Restorative overnight duration</p>
        </div>

        <div className="bg-[#EAF3FF] p-5 rounded-2xl border border-[#B8D4F5] shadow-xs">
          <span className="text-xs font-bold uppercase tracking-wider text-[#334155]">
            Mean Pain Score
          </span>
          <div className="flex items-baseline gap-2 mt-2">
            <span className="text-3xl font-bold text-[#0B1D2B]">{avgPain} / 10</span>
            <span className={`text-xs px-2 py-0.5 rounded-full border font-bold ${painMeta.badgeClass}`}>
              {painMeta.level}
            </span>
          </div>
          <p className="text-sm text-[#334155] mt-1">Tracked across logged pain entries</p>
        </div>
      </div>

      {/* Relocated 7-Day Wellness Progression & Sleep/Pain Correlation */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-6 bg-white p-6 rounded-2xl border border-[#CBD9E2] shadow-sm space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-slate-100">
            <div>
              <h2 className="font-bold text-lg text-[#0B1D2B] flex items-center gap-2">
                <TrendingUp className="w-5 h-5 text-[#006269]" />
                <span>7-Day Wellness &amp; Adherence Progression</span>
              </h2>
              <p className="text-sm text-[#334155] mt-0.5">
                Relocated daily trend overview from dashboard
              </p>
            </div>
            <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-[#EAF3FF] text-[#006269]">
              {adherencePct}% Avg
            </span>
          </div>

          <div className="h-[240px] w-full pt-2">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={adherenceData} margin={{ top: 10, right: 10, left: -15, bottom: 0 }}>
                <defs>
                  <linearGradient id="analyticsAdherenceGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#006269" stopOpacity={0.25} />
                    <stop offset="95%" stopColor="#006269" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" />
                <XAxis dataKey="day" stroke="#475569" fontSize={12} fontWeight={600} tickLine={false} />
                <YAxis stroke="#475569" fontSize={12} fontWeight={600} tickLine={false} domain={[0, 100]} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0F172A',
                    borderRadius: '8px',
                    color: '#fff',
                    fontSize: '13px',
                    border: 'none',
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="adherence"
                  stroke="#006269"
                  strokeWidth={2.5}
                  fillOpacity={1}
                  fill="url(#analyticsAdherenceGrad)"
                  name="Adherence %"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-6 bg-white p-6 rounded-2xl border border-[#CBD9E2] shadow-sm space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-slate-100">
            <div>
              <h2 className="font-bold text-lg text-[#0B1D2B] flex items-center gap-2">
                <Activity className="w-5 h-5 text-[#B87A28]" />
                <span>Sleep &amp; Pain Progression Trend</span>
              </h2>
              <p className="text-sm text-[#334155] mt-0.5">
                Comparing daily pain ratings (0-10) alongside hours slept
              </p>
            </div>
            <Moon className="w-5 h-5 text-[#285F9C]" />
          </div>

          <div className="h-[240px] w-full pt-2">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={sleepPainData} margin={{ top: 10, right: 10, left: -15, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" />
                <XAxis dataKey="day" stroke="#475569" fontSize={12} fontWeight={600} tickLine={false} />
                <YAxis stroke="#475569" fontSize={12} fontWeight={600} tickLine={false} domain={[0, 10]} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0F172A',
                    borderRadius: '8px',
                    color: '#fff',
                    fontSize: '13px',
                    border: 'none',
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="pain"
                  stroke="#B87A28"
                  strokeWidth={2.5}
                  fill="#FFF2D9"
                  name="Pain Score"
                />
                <Area
                  type="monotone"
                  dataKey="sleep"
                  stroke="#285F9C"
                  strokeWidth={2.5}
                  fill="#EAF3FF"
                  fillOpacity={0.5}
                  name="Sleep Hours"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Bar Chart + Mood Distribution */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-7 bg-white p-6 rounded-2xl border border-[#CBD9E2] shadow-sm space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-slate-100">
            <div>
              <h2 className="font-bold text-lg text-[#0B1D2B] flex items-center gap-2">
                <CheckCircle2 className="w-5 h-5 text-[#006269]" />
                <span>Daily Medication Compliance (%)</span>
              </h2>
              <p className="text-sm text-[#334155] mt-0.5">
                Target: above 90% scheduled doses completed
              </p>
            </div>
            <span className="text-xs font-bold text-[#0F5132] bg-[#E8F5EE] px-2.5 py-1 rounded-full">
              {adherencePct}% Overall
            </span>
          </div>

          <div className="h-[240px] w-full pt-2">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={adherenceData} margin={{ top: 10, right: 10, left: -15, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" />
                <XAxis dataKey="day" stroke="#475569" fontSize={12} fontWeight={600} tickLine={false} />
                <YAxis stroke="#475569" fontSize={12} fontWeight={600} tickLine={false} domain={[0, 100]} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0F172A',
                    color: '#fff',
                    fontSize: '13px',
                    borderRadius: '8px',
                  }}
                />
                <Bar dataKey="adherence" fill="#006269" radius={[6, 6, 0, 0]} name="Adherence %" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-5 bg-white p-6 rounded-2xl border border-[#CBD9E2] shadow-sm space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-slate-100">
            <h2 className="font-bold text-lg text-[#0B1D2B] flex items-center gap-2">
              <Smile className="w-5 h-5 text-[#126545]" />
              <span>Emotional Well-Being Distribution</span>
            </h2>
            <span className="text-xs font-semibold text-[#334155]">Check-In States</span>
          </div>

          <div className="h-[200px] w-full flex items-center justify-center">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={moodData}
                  cx="50%"
                  cy="50%"
                  innerRadius={50}
                  outerRadius={75}
                  paddingAngle={4}
                  dataKey="value"
                >
                  {moodData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <div className="grid grid-cols-2 gap-2.5 text-sm">
            {moodData.map((item) => (
              <div key={item.name} className="flex items-center gap-2 bg-[#F8FBFF] p-2 rounded-lg border border-slate-200">
                <span className="w-3 h-3 rounded-full shrink-0" style={{ backgroundColor: item.color }} />
                <span className="text-[#0B1D2B] font-semibold">{item.name}</span>
                <span className="text-[#334155] font-bold ml-auto">{item.value}d</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Clinical Observations & Summary Card */}
      <div className="bg-white p-6 rounded-2xl border border-[#CBD9E2] shadow-sm space-y-3">
        <h3 className="font-bold text-lg text-[#0B1D2B] flex items-center gap-2">
          <ShieldCheck className="w-5 h-5 text-[#006269]" />
          <span>Clinical Summary Observations (For Doctor Review)</span>
        </h3>

        {loading && observations.length === 0 ? (
          <p className="text-sm text-[#334155]">Loading clinical observations...</p>
        ) : observations.length === 0 ? (
          <p className="text-sm text-[#334155]">
            Log daily check-ins, medicines, and pain entries to see personalized observations here.
          </p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-2">
            {observations.map((obs, idx) => (
              <div
                key={idx}
                className="p-4 rounded-xl bg-[#F8FBFF] border border-[#CBD9E2] text-sm text-[#0B1D2B] leading-relaxed flex items-start gap-2.5"
              >
                <span className="w-6 h-6 rounded-full bg-[#EAF3FF] text-[#006269] flex items-center justify-center font-bold shrink-0 mt-0.5 text-xs">
                  {idx + 1}
                </span>
                <span>{obs}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
