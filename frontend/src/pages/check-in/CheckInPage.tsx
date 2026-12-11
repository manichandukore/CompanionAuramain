import React, { useState, useEffect } from 'react';
import { useAppStore } from '../../store';
import { healthService } from '../../services/health.service';
import { HealthCheckIn, MoodType, SleepQuality, EnergyLevel } from '../../types';
import {
  ClipboardCheck,
  Smile,
  Meh,
  Frown,
  Moon,
  Zap,
  Activity,
  Heart,
  Droplet,
  Check,
  Save,
  Clock,
  Sparkles,
} from 'lucide-react';

export const CheckInPage: React.FC = () => {
  const { addToast } = useAppStore();

  const [history, setHistory] = useState<HealthCheckIn[]>([]);
  const [loading, setLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Form states
  const todayStr = new Date().toISOString().split('T')[0];
  const [mood, setMood] = useState<MoodType>('good');
  const [sleepHours, setSleepHours] = useState<number>(7);
  const [sleepQuality, setSleepQuality] = useState<SleepQuality>('sound');
  const [energyLevel, setEnergyLevel] = useState<EnergyLevel>('normal');
  const [painScore, setPainScore] = useState<number>(3);
  const [painLocation, setPainLocation] = useState<string>('Right Knee');
  const [systolicBP, setSystolicBP] = useState<number>(128);
  const [diastolicBP, setDiastolicBP] = useState<number>(82);
  const [bloodSugar, setBloodSugar] = useState<number>(118);
  const [sugarType, setSugarType] = useState<'fasting' | 'post-prandial'>('fasting');
  const [waterGlasses, setWaterGlasses] = useState<number>(6);
  const [medsTaken, setMedsTaken] = useState<boolean>(true);
  const [notes, setNotes] = useState<string>('Feeling energetic after morning breakfast; mild right knee stiffness on stairs.');

  const loadData = async () => {
    try {
      const records = await healthService.getCheckIns();
      setHistory(records);
      const todayExisting = records.find((r) => r.date === todayStr);
      if (todayExisting) {
        setMood(todayExisting.mood);
        setSleepHours(todayExisting.sleepHours);
        setSleepQuality(todayExisting.sleepQuality);
        setEnergyLevel(todayExisting.energyLevel);
        setPainScore(todayExisting.painScore);
        setPainLocation(todayExisting.painLocation || 'Right Knee');
        setSystolicBP(todayExisting.systolicBP || 128);
        setDiastolicBP(todayExisting.diastolicBP || 82);
        setBloodSugar(todayExisting.bloodSugar || 118);
        setWaterGlasses(todayExisting.waterGlasses || 6);
        setMedsTaken(todayExisting.medsTakenConfirmed);
        setNotes(todayExisting.symptomNotes || '');
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);

    try {
      const saved = await healthService.saveCheckIn({
        date: todayStr,
        timeOfDay: 'morning',
        mood,
        sleepHours,
        sleepQuality,
        energyLevel,
        painScore,
        painLocation,
        systolicBP,
        diastolicBP,
        bloodSugar,
        bloodSugarType: sugarType,
        medsTakenConfirmed: medsTaken,
        waterGlasses,
        symptomNotes: notes,
      });

      setHistory((prev) => {
        const withoutToday = prev.filter((r) => r.date !== todayStr);
        return [saved, ...withoutToday];
      });

      addToast({
        type: 'success',
        title: 'Check-In Logged Successfully',
        message: 'Today’s daily check-in and vitals have been synchronized.',
      });
    } catch {
      addToast({
        type: 'error',
        title: 'Save Failed',
        message: 'Could not record check-in.',
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="w-full max-w-[1520px] mx-auto pb-10 space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-white p-6 rounded-2xl border-2 border-[#006269]/35 hover:border-[#006269] shadow-md transition-all">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs font-bold uppercase tracking-wider text-primary">Daily Health Routine</span>
            <span className="w-1.5 h-1.5 rounded-full bg-outline-variant" />
            <span className="text-xs text-secondary">Step 1 of 3</span>
          </div>
          <h1 className="text-2xl font-bold text-on-surface mt-1">Daily Health Check-In</h1>
          <p className="text-sm text-secondary mt-0.5">
            Record your morning vitals, mood, pain rating, and medication confirmation in under 2 minutes.
          </p>
        </div>

        <div className="flex items-center gap-2 text-xs bg-surface-container-low px-4 py-2 rounded-xl border border-outline-variant/30">
          <Clock className="w-4 h-4 text-primary" />
          <span>Date: <strong>Today ({todayStr})</strong></span>
        </div>
      </div>

      {/* 2-Column Layout: Check-In Form (8 cols) + History & Vitals Trend (4 cols) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Main Check-In Form */}
        <div className="lg:col-span-8 bg-white p-6 sm:p-8 rounded-2xl border-2 border-[#006269]/35 hover:border-[#006269] shadow-md transition-all">
          <form onSubmit={handleSubmit} className="space-y-6">
            {/* 1. Mood Selection */}
            <div>
              <label className="block text-sm font-bold text-on-surface mb-2">
                1. How are you feeling overall this morning?
              </label>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                {[
                  { type: 'great', label: 'Great', icon: Sparkles, color: 'text-[#126545] bg-[#EBF4EF]' },
                  { type: 'good', label: 'Good', icon: Smile, color: 'text-primary bg-[#EFF5FB]' },
                  { type: 'neutral', label: 'Neutral', icon: Meh, color: 'text-[#B87A28] bg-[#FFF8ED]' },
                  { type: 'low', label: 'Low / Unwell', icon: Frown, color: 'text-[#A83B3B] bg-[#FCEEEE]' },
                ].map((item) => (
                  <button
                    key={item.type}
                    type="button"
                    onClick={() => setMood(item.type as MoodType)}
                    className={`min-h-[56px] p-3 rounded-xl border flex items-center justify-center gap-2 text-sm font-semibold transition-all ${
                      mood === item.type
                        ? `${item.color} border-current ring-2 ring-primary/40 shadow-xs font-bold`
                        : 'border-outline-variant/40 bg-surface hover:bg-slate-50 text-slate-700'
                    }`}
                  >
                    <item.icon className="w-5 h-5 shrink-0" />
                    <span>{item.label}</span>
                  </button>
                ))}
              </div>
            </div>

            {/* 2. Sleep Hours & Quality */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-4 border-t border-slate-100">
              <div>
                <label className="block text-sm font-bold text-on-surface mb-1 flex items-center gap-1.5">
                  <Moon className="w-4 h-4 text-primary" />
                  <span>2. Hours of Sleep Last Night:</span>
                  <span className="text-primary font-bold ml-auto">{sleepHours} hrs</span>
                </label>
                <input
                  type="range"
                  min="3"
                  max="12"
                  step="0.5"
                  value={sleepHours}
                  onChange={(e) => setSleepHours(Number(e.target.value))}
                  className="w-full accent-primary h-2 bg-slate-200 rounded-lg cursor-pointer mt-2"
                />
                <div className="flex justify-between text-[11px] text-secondary mt-1">
                  <span>3 hrs</span>
                  <span>7-8 hrs (Recommended)</span>
                  <span>12 hrs</span>
                </div>
              </div>

              <div>
                <label className="block text-sm font-bold text-on-surface mb-2">Sleep Quality</label>
                <div className="grid grid-cols-2 gap-2">
                  {(['sound', 'interrupted', 'restless', 'insomnia'] as SleepQuality[]).map((sq) => (
                    <button
                      key={sq}
                      type="button"
                      onClick={() => setSleepQuality(sq)}
                      className={`h-10 rounded-lg border text-xs font-semibold capitalize transition-all ${
                        sleepQuality === sq
                          ? 'bg-primary text-white border-primary shadow-xs'
                          : 'border-outline-variant/40 bg-surface hover:bg-slate-50 text-slate-700'
                      }`}
                    >
                      {sq}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            {/* 3. Pain Score (0 - 10) & Location */}
            <div className="pt-4 border-t border-slate-100">
              <div className="flex items-center justify-between mb-2">
                <label className="text-sm font-bold text-on-surface flex items-center gap-1.5">
                  <Activity className="w-4 h-4 text-[#A83B3B]" />
                  <span>3. Discomfort / Pain Rating (0 to 10)</span>
                </label>
                <span
                  className={`px-3 py-1 rounded-full text-xs font-bold ${
                    painScore >= 7
                      ? 'bg-[#FCEEEE] text-[#A83B3B]'
                      : painScore >= 4
                      ? 'bg-[#FFF8ED] text-[#B87A28]'
                      : 'bg-[#EBF4EF] text-[#3B8664]'
                  }`}
                >
                  Score: {painScore} / 10 ({painScore === 0 ? 'No Pain' : painScore <= 3 ? 'Mild' : painScore <= 6 ? 'Moderate' : 'Severe'})
                </span>
              </div>

              <input
                type="range"
                min="0"
                max="10"
                value={painScore}
                onChange={(e) => setPainScore(Number(e.target.value))}
                className="w-full accent-primary h-2 bg-slate-200 rounded-lg cursor-pointer"
              />
              <div className="flex justify-between text-[11px] text-secondary mt-1">
                <span>0 (None)</span>
                <span>5 (Moderate)</span>
                <span>10 (Severe)</span>
              </div>

              {painScore > 0 && (
                <div className="mt-3">
                  <label className="block text-xs font-semibold text-secondary mb-1">
                    Primary Region / Site of Pain
                  </label>
                  <input
                    type="text"
                    value={painLocation}
                    onChange={(e) => setPainLocation(e.target.value)}
                    placeholder="e.g. Right Knee, Lower Back, Left Shoulder"
                    className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                  />
                </div>
              )}
            </div>

            {/* 4. Daily Vitals (BP & Fasting Sugar) */}
            <div className="pt-4 border-t border-slate-100 space-y-3">
              <label className="block text-sm font-bold text-on-surface flex items-center gap-1.5">
                <Heart className="w-4 h-4 text-primary" />
                <span>4. Today's Clinical Vitals (Optional / As Measured)</span>
              </label>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {/* BP */}
                <div className="p-3 rounded-xl bg-surface border border-outline-variant/30 flex flex-col gap-2">
                  <span className="text-xs font-semibold text-secondary">Blood Pressure (mmHg)</span>
                  <div className="flex items-center gap-2">
                    <input
                      type="number"
                      value={systolicBP}
                      onChange={(e) => setSystolicBP(Number(e.target.value))}
                      placeholder="Systolic"
                      className="w-20 h-10 px-2 rounded-lg bg-white border border-outline-variant/40 text-center font-bold text-sm"
                    />
                    <span className="text-slate-400">/</span>
                    <input
                      type="number"
                      value={diastolicBP}
                      onChange={(e) => setDiastolicBP(Number(e.target.value))}
                      placeholder="Diastolic"
                      className="w-20 h-10 px-2 rounded-lg bg-white border border-outline-variant/40 text-center font-bold text-sm"
                    />
                    <span className="text-xs text-secondary font-medium">mmHg</span>
                  </div>
                  <span className="text-[11px] text-tertiary font-semibold">Standard target &lt; 130/80</span>
                </div>

                {/* Blood Sugar */}
                <div className="p-3 rounded-xl bg-surface border border-outline-variant/30 flex flex-col gap-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-secondary">Blood Sugar (mg/dL)</span>
                    <select
                      value={sugarType}
                      onChange={(e) => setSugarType(e.target.value as any)}
                      className="text-xs border border-outline-variant/40 rounded px-1.5 py-0.5 bg-white"
                    >
                      <option value="fasting">Fasting</option>
                      <option value="post-prandial">Post-Meal</option>
                    </select>
                  </div>
                  <div className="flex items-center gap-2">
                    <input
                      type="number"
                      value={bloodSugar}
                      onChange={(e) => setBloodSugar(Number(e.target.value))}
                      className="w-24 h-10 px-2 rounded-lg bg-white border border-outline-variant/40 text-center font-bold text-sm"
                    />
                    <span className="text-xs text-secondary font-medium">mg/dL</span>
                  </div>
                  <span className="text-[11px] text-tertiary font-semibold">Fasting Target 80 - 130</span>
                </div>
              </div>
            </div>

            {/* 5. Medication Confirmation & Hydration */}
            <div className="pt-4 border-t border-slate-100 grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="p-4 rounded-xl bg-surface-container-low border border-outline-variant/30 flex items-center justify-between">
                <div>
                  <span className="text-xs font-bold text-on-surface block">Medications Taken</span>
                  <span className="text-[11px] text-secondary">Confirm today's morning doses</span>
                </div>
                <input
                  type="checkbox"
                  checked={medsTaken}
                  onChange={(e) => setMedsTaken(e.target.checked)}
                  className="w-5 h-5 rounded text-primary focus:ring-primary cursor-pointer"
                />
              </div>

              <div className="p-4 rounded-xl bg-surface-container-low border border-outline-variant/30 flex items-center justify-between">
                <div>
                  <span className="text-xs font-bold text-on-surface block">Water Glasses</span>
                  <span className="text-[11px] text-secondary">Goal: 6 - 8 glasses daily</span>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => setWaterGlasses(Math.max(1, waterGlasses - 1))}
                    className="w-7 h-7 rounded bg-white border text-sm font-bold"
                  >
                    -
                  </button>
                  <span className="font-bold text-primary text-sm">{waterGlasses}</span>
                  <button
                    type="button"
                    onClick={() => setWaterGlasses(waterGlasses + 1)}
                    className="w-7 h-7 rounded bg-white border text-sm font-bold"
                  >
                    +
                  </button>
                </div>
              </div>
            </div>

            {/* 6. Notes */}
            <div className="pt-4 border-t border-slate-100">
              <label className="block text-sm font-bold text-on-surface mb-1">
                Additional Notes or Observations
              </label>
              <textarea
                rows={3}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Mention any dizziness, digestion concerns, or details for your caregiver and doctor..."
                className="w-full p-3 rounded-xl bg-surface border border-outline-variant/40 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
              />
            </div>

            {/* Submit CTA */}
            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full min-h-[50px] rounded-xl bg-primary hover:bg-primary-container text-white font-bold text-sm sm:text-base flex items-center justify-center gap-2 transition-all shadow-sm"
            >
              <Save className="w-5 h-5" />
              <span>{isSubmitting ? 'Saving Daily Log...' : 'Save & Synchronize Daily Check-In'}</span>
            </button>
          </form>
        </div>

        {/* Right Column: Historical Check-Ins & Trends */}
        <div className="lg:col-span-4 space-y-4">
          <div className="bg-white p-5 rounded-2xl border-2 border-[#006269]/35 hover:border-[#006269] shadow-md transition-all flex flex-col gap-3">
            <h3 className="font-bold text-base text-on-surface flex items-center gap-2">
              <ClipboardCheck className="w-5 h-5 text-primary" />
              <span>Recent Daily Logs</span>
            </h3>

            <div className="space-y-3">
              {history.map((record) => (
                <div
                  key={record.id}
                  className="p-3.5 rounded-xl border border-outline-variant/30 bg-surface flex flex-col gap-1.5"
                >
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-bold text-on-surface">{record.date}</span>
                    <span className="capitalize px-2 py-0.5 rounded-full bg-surface-container text-primary font-semibold">
                      Mood: {record.mood}
                    </span>
                  </div>

                  <div className="grid grid-cols-3 gap-1 text-[11px] text-secondary pt-1 border-t border-slate-200">
                    <div>
                      <span>Sleep:</span>
                      <strong className="text-on-surface block">{record.sleepHours}h ({record.sleepQuality})</strong>
                    </div>
                    <div>
                      <span>Pain:</span>
                      <strong className="text-on-surface block">{record.painScore}/10</strong>
                    </div>
                    <div>
                      <span>BP:</span>
                      <strong className="text-on-surface block">{record.systolicBP || 128}/{record.diastolicBP || 82}</strong>
                    </div>
                  </div>

                  {record.symptomNotes && (
                    <p className="text-[11px] text-secondary italic mt-1 truncate">
                      "{record.symptomNotes}"
                    </p>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

