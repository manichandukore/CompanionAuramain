import React, { useState } from 'react';
import { CheckCircle2, Pencil, Sparkles, X } from 'lucide-react';
import type { ChatMessage } from '../../types';

export const CANONICAL_BODY_REGIONS = [
  { code: 'head', label: 'Head & Cranium' },
  { code: 'neck', label: 'Cervical Neck' },
  { code: 'shoulder-r', label: 'Right Shoulder' },
  { code: 'shoulder-l', label: 'Left Shoulder' },
  { code: 'chest', label: 'Chest / Thoracic Anterior' },
  { code: 'abdomen', label: 'Abdomen / Stomach' },
  { code: 'pelvis', label: 'Pelvis & Hips' },
  { code: 'thoracic', label: 'Upper Back / Thoracic Spine' },
  { code: 'lumbar', label: 'Lower Back / Lumbar Spine' },
  { code: 'glutes', label: 'Gluteal Region / Sacrum' },
  { code: 'arm-upper-r', label: 'Right Upper Arm' },
  { code: 'elbow-r', label: 'Right Elbow' },
  { code: 'forearm-r', label: 'Right Forearm' },
  { code: 'hand-r', label: 'Right Wrist & Hand' },
  { code: 'arm-upper-l', label: 'Left Upper Arm' },
  { code: 'elbow-l', label: 'Left Elbow' },
  { code: 'forearm-l', label: 'Left Forearm' },
  { code: 'hand-l', label: 'Left Wrist & Hand' },
  { code: 'thigh-r', label: 'Right Thigh' },
  { code: 'thigh-l', label: 'Left Thigh' },
  { code: 'knee-r', label: 'Right Knee' },
  { code: 'knee-l', label: 'Left Knee' },
  { code: 'shin-r', label: 'Right Shin / Lower Leg' },
  { code: 'shin-l', label: 'Left Shin / Lower Leg' },
  { code: 'foot-r', label: 'Right Ankle & Foot' },
  { code: 'foot-l', label: 'Left Ankle & Foot' },
];

const PAIN_TYPE_OPTIONS = [
  { value: 'dull-ache', label: 'Dull Ache' },
  { value: 'throbbing', label: 'Throbbing' },
  { value: 'sharp', label: 'Sharp' },
  { value: 'burning', label: 'Burning' },
  { value: 'stiffness', label: 'Stiffness' },
  { value: 'tingling', label: 'Tingling' },
];

const FREQUENCY_OPTIONS = [
  { value: 'once_daily', label: 'Once daily' },
  { value: 'twice_daily', label: 'Twice daily' },
  { value: 'thrice_daily', label: 'Thrice daily' },
  { value: 'as_needed', label: 'As needed' },
  { value: 'custom', label: 'Custom' },
];

const INSTRUCTION_OPTIONS = [
  { value: 'after_meal', label: 'After meal' },
  { value: 'before_meal', label: 'Before meal' },
  { value: 'with_meal', label: 'With meal' },
  { value: 'empty_stomach', label: 'Empty stomach' },
];

interface AuraDraftEditorCardProps {
  messageId: string;
  draft: NonNullable<ChatMessage['structuredDraft']>;
  language?: 'en' | 'te' | 'hi';
  compact?: boolean;
  onConfirm: (
    messageId: string,
    actionId: string | undefined,
    draftType: string,
    updates?: Record<string, any>
  ) => Promise<void> | void;
  onDiscard: (messageId: string, actionId?: string) => Promise<void> | void;
}

const TITLE_MAP: Record<string, { en: string; te: string; hi: string }> = {
  symptom: {
    en: 'Symptom Draft (Body Map Sync)',
    te: 'లక్షణాల డ్రాఫ్ట్ (బాడీ మ్యాప్)',
    hi: 'लक्षण ड्राफ्ट (बॉडी मैप सिंक)',
  },
  medication: {
    en: 'Medication Draft Card',
    te: 'మందుల జాబితా డ్రాఫ్ట్',
    hi: 'दवाई ड्राफ्ट कार्ड',
  },
  appointment: {
    en: 'Doctor Appointment Draft',
    te: 'డాక్టర్ అపాయింట్‌మెంట్ డ్రాఫ్ట్',
    hi: 'डॉक्टर अपॉइंटमेंट ड्राफ्ट',
  },
  dose: {
    en: 'Dose Adherence Update',
    te: 'మందు మోతాదు అప్‌డేట్',
    hi: 'दवाई खुराक अपडेट',
  },
  check_in: {
    en: 'Daily Wellness Check-In Draft',
    te: 'రోజువారీ చెక్-ఇన్ డ్రాఫ్ట్',
    hi: 'दैनिक स्वास्थ्य चेक-इन ड्राफ्ट',
  },
  emergency_contact: {
    en: 'Emergency Contact Draft',
    te: 'అత్యవసర కాంటాక్ట్ డ్రాఫ్ట్',
    hi: 'आपातकालीन संपर्क ड्राफ्ट',
  },
};

export const AuraDraftEditorCard: React.FC<AuraDraftEditorCardProps> = ({
  messageId,
  draft,
  language = 'en',
  compact = false,
  onConfirm,
  onDiscard,
}) => {
  const actionId = draft.actionId || (draft.data?.actionId as string | undefined);
  const data = draft.data || {};
  const isConfirmed = Boolean(draft.confirmed || draft.status === 'confirmed');
  const isDiscarded = draft.status === 'discarded';
  const isEditableType = ['symptom', 'medication', 'appointment', 'check_in'].includes(draft.type);

  const [isEditing, setIsEditing] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Symptom edit state
  const [symName, setSymName] = useState(String(data.symptomName || data.regionName || ''));
  const [regionCode, setRegionCode] = useState(String(data.bodyRegionCode || data.regionId || 'lumbar'));
  const [severity, setSeverity] = useState(Number(data.severity ?? data.painScore ?? 5));
  const [painType, setPainType] = useState(String(data.painType || 'dull-ache'));
  const [onsetDuration, setOnsetDuration] = useState(String(data.onsetDuration || data.duration || 'Today'));
  const [symNotes, setSymNotes] = useState(String(data.notes || ''));

  // Medication edit state
  const [medName, setMedName] = useState(String(data.medicineName || data.name || ''));
  const [dosage, setDosage] = useState(String(data.dosage || '500mg'));
  const [frequency, setFrequency] = useState(String(data.frequency || 'once_daily'));
  const [timesText, setTimesText] = useState(
    Array.isArray(data.scheduledTimes) ? data.scheduledTimes.join(', ') : String(data.scheduledTimes || '09:00')
  );
  const [instructions, setInstructions] = useState(String(data.instructions || 'after_meal'));
  const [currentStock, setCurrentStock] = useState(Number(data.currentStock ?? 30));
  const [todayOnly, setTodayOnly] = useState(Boolean(data.endDate));
  const [purpose, setPurpose] = useState(String(data.purpose || ''));

  // Appointment edit state
  const [doctorName, setDoctorName] = useState(String(data.doctorName || ''));
  const [specialty, setSpecialty] = useState(String(data.specialty || 'General Medicine'));
  const [clinicHospital, setClinicHospital] = useState(String(data.clinicHospital || ''));
  const [dateTimeText, setDateTimeText] = useState(String(data.dateTime || ''));
  const [apptPurpose, setApptPurpose] = useState(String(data.purpose || ''));

  // Check-in edit state
  const [mood, setMood] = useState(String(data.mood || 'good'));
  const [sleepHours, setSleepHours] = useState(Number(data.sleepHours ?? 7));
  const [painLevel, setPainLevel] = useState(Number(data.painLevel ?? 0));

  const titleObj = TITLE_MAP[draft.type] || {
    en: `${draft.type.replace(/_/g, ' ')} Proposal`,
    te: `${draft.type.replace(/_/g, ' ')} డ్రాఫ్ట్`,
    hi: `${draft.type.replace(/_/g, ' ')} ड्राफ्ट`,
  };

  const regionLabel =
    CANONICAL_BODY_REGIONS.find((r) => r.code === (data.bodyRegionCode || data.regionId))?.label ||
    data.bodyRegion ||
    data.bodyRegionCode ||
    data.regionId ||
    'Selected Region';

  const handleConfirmClick = async () => {
    setIsSubmitting(true);
    try {
      let updates: Record<string, any> | undefined;
      if (isEditing) {
        if (draft.type === 'symptom') {
          updates = {
            symptomName: symName,
            bodyRegionCode: regionCode,
            severity: Number(severity),
            painType,
            onsetDuration,
            notes: symNotes,
          };
        } else if (draft.type === 'medication') {
          const todayIso = new Date().toISOString().slice(0, 10);
          updates = {
            medicineName: medName,
            dosage,
            frequency,
            scheduledTimes: timesText
              .split(',')
              .map((t: string) => t.trim())
              .filter(Boolean),
            instructions,
            currentStock: Number(currentStock),
            endDate: todayOnly ? String(data.startDate || todayIso) : null,
            purpose,
          };
        } else if (draft.type === 'appointment') {
          updates = {
            doctorName,
            specialty,
            clinicHospital,
            dateTime: dateTimeText,
            purpose: apptPurpose,
          };
        } else if (draft.type === 'check_in') {
          updates = {
            mood,
            sleepHours: Number(sleepHours),
            painLevel: Number(painLevel),
          };
        }
      }
      await onConfirm(messageId, actionId, draft.type, updates);
      setIsEditing(false);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div
      className={`mt-3 w-full rounded-xl border border-primary/25 bg-[#F8FAFC] text-on-surface shadow-xs ${
        compact ? 'p-3' : 'p-4'
      }`}
    >
      <div className="flex items-center justify-between gap-2 pb-2 mb-2 border-b border-slate-200/80">
        <div className="flex items-center gap-1.5 text-xs font-bold text-primary min-w-0">
          <Sparkles className="w-4 h-4 shrink-0" />
          <span className="truncate">
            {language === 'te' ? titleObj.te : language === 'hi' ? titleObj.hi : titleObj.en}
          </span>
        </div>
        {!isConfirmed && !isDiscarded && isEditableType && (
          <button
            type="button"
            onClick={() => setIsEditing((v) => !v)}
            className="px-2 py-1 rounded-md text-[11px] font-bold text-primary hover:bg-primary/10 flex items-center gap-1 shrink-0 transition-colors"
          >
            <Pencil className="w-3 h-3" />
            <span>
              {isEditing
                ? language === 'te'
                  ? 'పూర్తయింది'
                  : language === 'hi'
                  ? 'हो गया'
                  : 'Done Editing'
                : language === 'te'
                ? 'మార్చండి (Edit)'
                : language === 'hi'
                ? 'बदलें (Edit)'
                : 'Edit Details'}
            </span>
          </button>
        )}
      </div>

      {isEditing ? (
        <div className="space-y-2.5 text-xs mb-3">
          {draft.type === 'symptom' && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              <label className="block">
                <span className="text-[11px] font-semibold text-secondary block mb-1">Symptom Name</span>
                <input
                  type="text"
                  value={symName}
                  onChange={(e) => setSymName(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                />
              </label>
              <label className="block">
                <span className="text-[11px] font-semibold text-secondary block mb-1">Body Region</span>
                <select
                  value={regionCode}
                  onChange={(e) => setRegionCode(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                >
                  {CANONICAL_BODY_REGIONS.map((r) => (
                    <option key={r.code} value={r.code}>
                      {r.label} ({r.code})
                    </option>
                  ))}
                </select>
              </label>
              <label className="block">
                <span className="text-[11px] font-semibold text-secondary block mb-1">
                  Pain Severity: <strong className="text-red-600">{severity}/10</strong>
                </span>
                <input
                  type="range"
                  min={0}
                  max={10}
                  value={severity}
                  onChange={(e) => setSeverity(Number(e.target.value))}
                  className="w-full accent-primary"
                />
              </label>
              <label className="block">
                <span className="text-[11px] font-semibold text-secondary block mb-1">Pain Quality</span>
                <select
                  value={painType}
                  onChange={(e) => setPainType(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                >
                  {PAIN_TYPE_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </label>
              <label className="block">
                <span className="text-[11px] font-semibold text-secondary block mb-1">Onset / Duration</span>
                <input
                  type="text"
                  value={onsetDuration}
                  onChange={(e) => setOnsetDuration(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                />
              </label>
              <label className="block">
                <span className="text-[11px] font-semibold text-secondary block mb-1">Notes</span>
                <input
                  type="text"
                  value={symNotes}
                  onChange={(e) => setSymNotes(e.target.value)}
                  placeholder="Optional symptom notes"
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                />
              </label>
            </div>
          )}

          {draft.type === 'medication' && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              <label className="block">
                <span className="text-[11px] font-semibold text-secondary block mb-1">Medicine Name</span>
                <input
                  type="text"
                  value={medName}
                  onChange={(e) => setMedName(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                />
              </label>
              <label className="block">
                <span className="text-[11px] font-semibold text-secondary block mb-1">Dosage</span>
                <input
                  type="text"
                  value={dosage}
                  onChange={(e) => setDosage(e.target.value)}
                  placeholder="e.g., 650mg"
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                />
              </label>
              <label className="block">
                <span className="text-[11px] font-semibold text-secondary block mb-1">Frequency</span>
                <select
                  value={frequency}
                  onChange={(e) => setFrequency(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                >
                  {FREQUENCY_OPTIONS.map((f) => (
                    <option key={f.value} value={f.value}>
                      {f.label}
                    </option>
                  ))}
                </select>
              </label>
              <label className="block">
                <span className="text-[11px] font-semibold text-secondary block mb-1">Time(s) (24h, e.g. 21:00)</span>
                <input
                  type="text"
                  value={timesText}
                  onChange={(e) => setTimesText(e.target.value)}
                  placeholder="09:00 or 21:00"
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                />
              </label>
              <label className="block">
                <span className="text-[11px] font-semibold text-secondary block mb-1">Food Instructions</span>
                <select
                  value={instructions}
                  onChange={(e) => setInstructions(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                >
                  {INSTRUCTION_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </label>
              <label className="block">
                <span className="text-[11px] font-semibold text-secondary block mb-1">Current Stock (tablets)</span>
                <input
                  type="number"
                  min={0}
                  value={currentStock}
                  onChange={(e) => setCurrentStock(Number(e.target.value))}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                />
              </label>
              <label className="block sm:col-span-2">
                <span className="text-[11px] font-semibold text-secondary block mb-1">Purpose</span>
                <input
                  type="text"
                  value={purpose}
                  onChange={(e) => setPurpose(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                />
              </label>
              <label className="flex items-center gap-2 sm:col-span-2 cursor-pointer pt-0.5">
                <input
                  type="checkbox"
                  checked={todayOnly}
                  onChange={(e) => setTodayOnly(e.target.checked)}
                  className="rounded border-slate-300 accent-primary"
                />
                <span className="text-xs font-medium text-slate-700">Today only (set end date to today)</span>
              </label>
            </div>
          )}

          {draft.type === 'appointment' && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              <label className="block">
                <span className="text-[11px] font-semibold text-secondary block mb-1">Doctor Name</span>
                <input
                  type="text"
                  value={doctorName}
                  onChange={(e) => setDoctorName(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                />
              </label>
              <label className="block">
                <span className="text-[11px] font-semibold text-secondary block mb-1">Clinic / Hospital</span>
                <input
                  type="text"
                  value={clinicHospital}
                  onChange={(e) => setClinicHospital(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                />
              </label>
              <label className="block">
                <span className="text-[11px] font-semibold text-secondary block mb-1">Specialty</span>
                <input
                  type="text"
                  value={specialty}
                  onChange={(e) => setSpecialty(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                />
              </label>
              <label className="block">
                <span className="text-[11px] font-semibold text-secondary block mb-1">Date &amp; Time</span>
                <input
                  type="text"
                  value={dateTimeText}
                  onChange={(e) => setDateTimeText(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                />
              </label>
              <label className="block sm:col-span-2">
                <span className="text-[11px] font-semibold text-secondary block mb-1">Purpose</span>
                <input
                  type="text"
                  value={apptPurpose}
                  onChange={(e) => setApptPurpose(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                />
              </label>
            </div>
          )}

          {draft.type === 'check_in' && (
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
              <label className="block">
                <span className="text-[11px] font-semibold text-secondary block mb-1">Mood</span>
                <select
                  value={mood}
                  onChange={(e) => setMood(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                >
                  <option value="happy">Happy</option>
                  <option value="good">Good</option>
                  <option value="neutral">Neutral</option>
                  <option value="tired">Tired</option>
                  <option value="anxious">Anxious</option>
                  <option value="unwell">Unwell</option>
                </select>
              </label>
              <label className="block">
                <span className="text-[11px] font-semibold text-secondary block mb-1">Sleep (hrs)</span>
                <input
                  type="number"
                  step="0.5"
                  min={0}
                  max={24}
                  value={sleepHours}
                  onChange={(e) => setSleepHours(Number(e.target.value))}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                />
              </label>
              <label className="block">
                <span className="text-[11px] font-semibold text-secondary block mb-1">Pain (0-10)</span>
                <input
                  type="number"
                  min={0}
                  max={10}
                  value={painLevel}
                  onChange={(e) => setPainLevel(Number(e.target.value))}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                />
              </label>
            </div>
          )}
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-2 text-xs mb-3">
          {draft.type === 'symptom' && (
            <>
              <div>
                <span className="text-secondary text-[11px] block">Symptom:</span>
                <span className="font-bold">{data.symptomName || regionLabel}</span>
              </div>
              <div>
                <span className="text-secondary text-[11px] block">Body Region:</span>
                <span className="font-bold">{regionLabel} ({data.bodyRegionCode || data.regionId || 'lumbar'})</span>
              </div>
              <div>
                <span className="text-secondary text-[11px] block">Severity Score:</span>
                <span className="font-bold text-red-600">{data.severity ?? data.painScore ?? 5}/10</span>
              </div>
              <div>
                <span className="text-secondary text-[11px] block">Pain Quality:</span>
                <span className="font-bold capitalize">{String(data.painType || 'dull-ache').replace('-', ' ')}</span>
              </div>
              <div>
                <span className="text-secondary text-[11px] block">Onset / Duration:</span>
                <span className="font-medium">{data.onsetDuration || data.duration || 'Today'}</span>
              </div>
              <div>
                <span className="text-secondary text-[11px] block">Notes:</span>
                <span className="font-medium text-slate-700">{data.notes || 'Reported during chat'}</span>
              </div>
            </>
          )}

          {draft.type === 'medication' && (
            <>
              <div>
                <span className="text-secondary text-[11px] block">Medicine:</span>
                <span className="font-bold">{data.medicineName || data.name || 'Medication'}</span>
              </div>
              <div>
                <span className="text-secondary text-[11px] block">Dosage:</span>
                <span className="font-bold">{data.dosage || 'As directed'}</span>
              </div>
              <div>
                <span className="text-secondary text-[11px] block">Schedule &amp; Timing:</span>
                <span className="font-semibold">
                  {String(data.frequency || 'once_daily').replace(/_/g, ' ')}
                  {Array.isArray(data.scheduledTimes) && data.scheduledTimes.length > 0
                    ? ` @ ${data.scheduledTimes.join(', ')}`
                    : ''}
                </span>
              </div>
              <div>
                <span className="text-secondary text-[11px] block">Food Instruction:</span>
                <span className="font-semibold capitalize">{String(data.instructions || 'after_meal').replace(/_/g, ' ')}</span>
              </div>
              <div>
                <span className="text-secondary text-[11px] block">Duration / Stock:</span>
                <span className="font-medium">
                  {data.endDate ? `Today only (${data.endDate})` : 'Ongoing'} • {data.currentStock ?? 30} tablets
                </span>
              </div>
              <div>
                <span className="text-secondary text-[11px] block">Prescribed By:</span>
                <span className="font-medium text-slate-700">{data.prescribedBy || 'Primary Doctor'}</span>
              </div>
            </>
          )}

          {draft.type === 'appointment' && (
            <>
              <div>
                <span className="text-secondary text-[11px] block">Doctor:</span>
                <span className="font-bold">{data.doctorName || 'Doctor'}</span>
              </div>
              <div>
                <span className="text-secondary text-[11px] block">Action:</span>
                <span className="font-bold">
                  {data.actionSubtype === 'cancel_appointment' ? 'Cancel Visit' : (data.specialty || 'Consultation')}
                </span>
              </div>
              {data.dateTime && (
                <div>
                  <span className="text-secondary text-[11px] block">Date &amp; Time:</span>
                  <span className="font-semibold">{String(data.dateTime)}</span>
                </div>
              )}
              {data.clinicHospital && (
                <div>
                  <span className="text-secondary text-[11px] block">Clinic:</span>
                  <span className="font-medium">{String(data.clinicHospital)}</span>
                </div>
              )}
              {data.purpose && (
                <div className="col-span-2">
                  <span className="text-secondary text-[11px] block">Purpose:</span>
                  <span className="font-medium text-slate-700">{String(data.purpose)}</span>
                </div>
              )}
            </>
          )}

          {draft.type === 'dose' && (
            <>
              <div>
                <span className="text-secondary text-[11px] block">Medicine:</span>
                <span className="font-bold">{data.medicationName || 'Prescribed Tablet'}</span>
              </div>
              <div>
                <span className="text-secondary text-[11px] block">Status Update:</span>
                <span className="font-bold capitalize">{String(data.newStatus || 'taken')}</span>
              </div>
            </>
          )}

          {draft.type === 'check_in' && (
            <>
              <div>
                <span className="text-secondary text-[11px] block">Mood:</span>
                <span className="font-bold capitalize">{String(data.mood || 'good')}</span>
              </div>
              <div>
                <span className="text-secondary text-[11px] block">Sleep &amp; Pain:</span>
                <span className="font-bold">{data.sleepHours ?? 7} hrs • Pain {data.painLevel ?? 0}/10</span>
              </div>
            </>
          )}

          {!['symptom', 'medication', 'appointment', 'dose', 'check_in'].includes(draft.type) && (
            <>
              {Object.entries(data)
                .filter(([k]) => !['actionId', 'actionSubtype'].includes(k))
                .slice(0, 6)
                .map(([k, v]) => (
                  <div key={k}>
                    <span className="text-secondary text-[11px] block capitalize">{k}:</span>
                    <span className="font-semibold break-words">{Array.isArray(v) ? v.join(', ') : String(v ?? '')}</span>
                  </div>
                ))}
            </>
          )}
        </div>
      )}

      <div className="pt-2 border-t border-slate-200/70 flex flex-wrap items-center gap-2">
        {isConfirmed ? (
          <span className="text-xs font-bold text-tertiary flex items-center gap-1">
            <CheckCircle2 className="w-4 h-4" />
            <span>
              {language === 'te'
                ? 'సేవ్ చేయబడింది మరియు పోర్టల్‌కు సమకాలీకరించబడింది'
                : language === 'hi'
                ? 'स्वास्थ्य पोर्टल में सहेजा और सिंक किया गया'
                : 'Saved & synchronized to health portal'}
            </span>
          </span>
        ) : isDiscarded ? (
          <span className="text-xs font-medium text-slate-500">
            {language === 'te'
              ? 'డ్రాఫ్ట్ రద్దు చేయబడింది'
              : language === 'hi'
              ? 'ड्राफ्ट रद्द किया गया'
              : 'Draft discarded'}
          </span>
        ) : (
          <>
            <button
              type="button"
              disabled={isSubmitting}
              onClick={handleConfirmClick}
              className="h-8 px-3 rounded-lg bg-primary hover:bg-primary-container disabled:opacity-60 text-white text-xs font-bold flex items-center gap-1.5 transition-colors shadow-xs"
            >
              <CheckCircle2 className="w-3.5 h-3.5" />
              <span>
                {isSubmitting
                  ? language === 'te'
                    ? 'సేవ్ చేస్తోంది...'
                    : language === 'hi'
                    ? 'सहेजा जा रहा है...'
                    : 'Saving...'
                  : language === 'te'
                  ? 'Confirm & Save (నిర్ధారించండి)'
                  : language === 'hi'
                  ? 'Confirm & Save (पुष्टि करें)'
                  : 'Confirm & Save'}
              </span>
            </button>
            <button
              type="button"
              disabled={isSubmitting}
              onClick={() => onDiscard(messageId, actionId)}
              className="h-8 px-3 rounded-lg bg-white hover:bg-slate-100 text-secondary border border-slate-200 text-xs font-semibold flex items-center gap-1 transition-colors"
            >
              <X className="w-3.5 h-3.5" />
              <span>
                {language === 'te' ? 'రద్దు చేయండి' : language === 'hi' ? 'रद्द करें' : 'Discard'}
              </span>
            </button>
          </>
        )}
      </div>
    </div>
  );
};

export default AuraDraftEditorCard;
