import React, { useEffect, useMemo, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useAppStore } from '../../store';
import { healthService } from '../../services/health.service';
import { Symptom, SymptomStatus } from '../../types';
import { mockDb } from '../../mocks/mockDb';
import { ANATOMICAL_REGIONS, BodyMapSvg } from '../../components/body-map/BodyMapSvg';
import { BilingualVoiceController, isVoiceInputSupported } from '../../utils/auraVoice';
import { formatReadableDate, getPainSeverityMeta } from '../../utils/healthUiHelpers';
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Edit2,
  FileDown,
  Mic,
  MicOff,
  Minus,
  Plus,
  RotateCcw,
  ShieldAlert,
  Smile,
  Trash2,
  ZoomIn,
  ZoomOut,
} from 'lucide-react';

const COMMON_ANTERIOR_IDS = [
  'head',
  'neck',
  'shoulder-r',
  'shoulder-l',
  'chest',
  'abdomen',
  'knee-r',
  'knee-l',
  'foot-r',
  'foot-l',
];

const COMMON_POSTERIOR_IDS = [
  'head',
  'neck',
  'thoracic',
  'lumbar',
  'glutes',
  'shoulder-r',
  'shoulder-l',
  'knee-r',
  'knee-l',
];

const POSTERIOR_ONLY_IDS = new Set(['thoracic', 'lumbar', 'glutes']);

const getSymptomStatusBadge = (status: SymptomStatus) => {
  if (status === 'attention') {
    return {
      label: 'Needs Attention',
      className: 'bg-[#FCE8E8] text-[#991B1B] border-[#F5B8B8]',
      Icon: AlertTriangle,
    };
  }
  if (status === 'resolved') {
    return {
      label: 'Healed / Resolved',
      className: 'bg-[#E8F5EE] text-[#0F5132] border-[#A7DFC2]',
      Icon: CheckCircle2,
    };
  }
  return {
    label: 'Monitoring',
    className: 'bg-[#FFF2D9] text-[#92400E] border-[#F3D08A]',
    Icon: Activity,
  };
};

export const BodyMapPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const { addToast } = useAppStore();

  const [view, setView] = useState<'anterior' | 'posterior'>('anterior');
  const [symptoms, setSymptoms] = useState<Symptom[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [isSaving, setIsSaving] = useState<boolean>(false);

  // Selection & form states
  const [selectedRegionId, setSelectedRegionId] = useState<string>('knee-r');
  const [selectedRegionName, setSelectedRegionName] = useState<string>('Right Knee');
  const [selectedSide, setSelectedSide] = useState<'left' | 'right' | 'midline'>('right');

  const [painScore, setPainScore] = useState<number>(5);
  const [painType, setPainType] = useState<Symptom['painType']>('dull-ache');
  const [duration, setDuration] = useState<string>('Started today');
  const [frequency, setFrequency] = useState<Symptom['frequency']>('on-movement');
  const [status, setStatus] = useState<SymptomStatus>('monitoring');
  const [aggravating, setAggravating] = useState<string>('');
  const [relieving, setRelieving] = useState<string>('');
  const [notes, setNotes] = useState<string>('');
  const [editingSymptomId, setEditingSymptomId] = useState<string | null>(null);

  // Accessibility UI toggles
  const [zoomLevel, setZoomLevel] = useState<number>(100);
  const [showAllRegions, setShowAllRegions] = useState<boolean>(false);
  const [showClinicalExtras, setShowClinicalExtras] = useState<boolean>(false);

  // Optional Voice Input for Pain Description
  const voiceControllerRef = useRef<BilingualVoiceController>(new BilingualVoiceController());
  const [isListening, setIsListening] = useState<boolean>(false);
  const [isTranscribing, setIsTranscribing] = useState<boolean>(false);

  useEffect(() => {
    return () => {
      voiceControllerRef.current.abort();
    };
  }, []);

  const populateFormFromSymptom = (sym: Symptom) => {
    setSelectedRegionId(sym.regionId);
    setSelectedRegionName(sym.regionName);
    setSelectedSide((sym.anatomicalSide as 'left' | 'right' | 'midline') || 'right');
    setPainScore(sym.painScore);
    setPainType(sym.painType);
    setDuration(sym.onsetDuration || 'Started today');
    setFrequency(sym.frequency);
    setStatus(sym.status);
    setAggravating(sym.aggravatingFactors || '');
    setRelieving(sym.relievingFactors || '');
    setNotes(sym.notes || '');
    setEditingSymptomId(sym.id);
    if (POSTERIOR_ONLY_IDS.has(sym.regionId)) {
      setView('posterior');
    }
  };

  const resetForNewReport = (regionId = 'knee-r', regionName = 'Right Knee', side: 'left' | 'right' | 'midline' = 'right') => {
    setSelectedRegionId(regionId);
    setSelectedRegionName(regionName);
    setSelectedSide(side);
    setEditingSymptomId(null);
    setPainScore(5);
    setPainType('dull-ache');
    setDuration('Started today');
    setFrequency('on-movement');
    setStatus('monitoring');
    setAggravating('');
    setRelieving('');
    setNotes('');
  };

  const loadSymptoms = async () => {
    const requestedRegion = searchParams.get('region');
    const wantsNew = searchParams.get('new') === '1';

    try {
      let data = await healthService.getSymptoms();
      if (!data || data.length === 0) {
        data = mockDb.getSymptoms();
      }
      setSymptoms(data);

      if (wantsNew) {
        resetForNewReport();
        return;
      }

      if (requestedRegion) {
        const matchedSymptom = data.find((s) => s.regionId === requestedRegion);
        if (matchedSymptom) {
          populateFormFromSymptom(matchedSymptom);
          return;
        }
        const matchedDef = ANATOMICAL_REGIONS.find((r) => r.id === requestedRegion);
        if (matchedDef) {
          resetForNewReport(matchedDef.id, matchedDef.name, matchedDef.side || 'midline');
          if (matchedDef.view === 'posterior') setView('posterior');
          return;
        }
      }

      const firstActive = data.find((s) => s.status !== 'resolved');
      if (firstActive) {
        populateFormFromSymptom(firstActive);
      } else {
        resetForNewReport();
      }
    } catch (err) {
      console.warn('Failed to load symptoms from API, using local fallback:', err);
      const fallback = mockDb.getSymptoms();
      setSymptoms(fallback);
      if (wantsNew) {
        resetForNewReport();
      } else {
        const firstActive = fallback.find((s) => s.status !== 'resolved');
        if (firstActive) populateFormFromSymptom(firstActive);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSymptoms();
  }, [searchParams]);

  const handleSelectRegion = (
    regionId: string,
    regionName: string,
    side?: 'left' | 'right' | 'midline'
  ) => {
    if (POSTERIOR_ONLY_IDS.has(regionId)) {
      setView('posterior');
    }

    const existing = symptoms.find((s) => s.regionId === regionId && s.status !== 'resolved')
      || symptoms.find((s) => s.regionId === regionId);

    if (existing) {
      populateFormFromSymptom(existing);
    } else {
      resetForNewReport(regionId, regionName, side || 'midline');
    }
  };

  const handlePainScoreChange = (nextScore: number) => {
    const clamped = Math.max(0, Math.min(10, nextScore));
    setPainScore(clamped);
    // Automatically align tracking priority if creating a new entry
    if (!editingSymptomId) {
      setStatus(clamped >= 7 ? 'attention' : 'monitoring');
    }
  };

  const handleVoiceToggle = () => {
    if (isListening) {
      voiceControllerRef.current.stop();
      return;
    }

    if (!isVoiceInputSupported()) {
      addToast({
        type: 'warning',
        title: 'Voice Input Not Available',
        message: 'Your browser does not support microphone recording. Please type your pain description.',
      });
      return;
    }

    voiceControllerRef.current.start({
      onListeningChange: setIsListening,
      onTranscribingChange: setIsTranscribing,
      onTranscript: (transcript) => {
        setNotes((prev) => (prev.trim() ? `${prev.trim()} ${transcript}` : transcript));
      },
      onError: (title, message, type = 'warning') => {
        addToast({ type, title, message });
      },
    });
  };

  const handleSaveSymptom = async (e: React.FormEvent) => {
    e.preventDefault();
    if (isSaving) return;
    setIsSaving(true);

    const effectiveStatus: SymptomStatus =
      painScore >= 7 && status === 'monitoring' ? 'attention' : status;

    try {
      if (editingSymptomId) {
        const updated = await healthService.updateSymptom(editingSymptomId, {
          painScore,
          painType,
          onsetDuration: duration.trim() || 'Ongoing',
          frequency,
          status: effectiveStatus,
          aggravatingFactors: aggravating,
          relievingFactors: relieving,
          notes,
        });
        setSymptoms((prev) => prev.map((s) => (s.id === editingSymptomId ? updated : s)));
        setStatus(updated.status);
        addToast({
          type: 'success',
          title: 'Pain Report Updated',
          message: `Saved ${selectedRegionName} pain report (${painScore}/10).`,
        });
      } else {
        const created = await healthService.addSymptom({
          regionId: selectedRegionId,
          regionName: selectedRegionName,
          anatomicalSide: selectedSide,
          symptomName: `${selectedRegionName} Pain`,
          painScore,
          painType,
          onsetDuration: duration.trim() || 'Started today',
          frequency,
          status: effectiveStatus,
          aggravatingFactors: aggravating,
          relievingFactors: relieving,
          notes,
          source: 'manual_entry',
          verifiedByPatient: true,
        });
        setSymptoms((prev) => [created, ...prev]);
        setEditingSymptomId(created.id);
        setStatus(created.status);
        addToast({
          type: 'success',
          title: 'Pain Report Saved',
          message: `${selectedRegionName} discomfort (${painScore}/10) added to your Body Map.`,
        });
      }
    } catch {
      addToast({
        type: 'error',
        title: 'Could Not Save Pain Report',
        message: 'Please check your connection and try again.',
      });
    } finally {
      setIsSaving(false);
    }
  };

  const handleResolveSymptom = async (symptomId: string) => {
    try {
      const resolved = await healthService.resolveSymptom(symptomId);
      setSymptoms((prev) => prev.map((s) => (s.id === symptomId ? resolved : s)));
      if (editingSymptomId === symptomId) {
        setStatus('resolved');
      }
      addToast({
        type: 'success',
        title: 'Marked as Healed',
        message: 'This pain report is now marked as resolved.',
      });
    } catch {
      addToast({
        type: 'error',
        title: 'Error',
        message: 'Could not update report status.',
      });
    }
  };

  const handleDeleteSymptom = async (symptomId: string) => {
    try {
      await healthService.deleteSymptom(symptomId);
      setSymptoms((prev) => prev.filter((s) => s.id !== symptomId));
      resetForNewReport();
      addToast({
        type: 'info',
        title: 'Report Deleted',
        message: 'Pain report removed from your history.',
      });
    } catch {
      addToast({
        type: 'error',
        title: 'Error',
        message: 'Could not delete pain report.',
      });
    }
  };

  const viewRegions = useMemo(
    () => ANATOMICAL_REGIONS.filter((r) => r.view === 'both' || r.view === view),
    [view]
  );

  const visibleQuickRegions = useMemo(() => {
    if (showAllRegions) return viewRegions;
    const priorityIds = view === 'anterior' ? COMMON_ANTERIOR_IDS : COMMON_POSTERIOR_IDS;
    const prioritySet = new Set(priorityIds);
    const filtered = viewRegions.filter((r) => prioritySet.has(r.id));
    // Always ensure the currently selected region is visible
    if (!filtered.some((r) => r.id === selectedRegionId)) {
      const selectedDef = viewRegions.find((r) => r.id === selectedRegionId);
      if (selectedDef) return [selectedDef, ...filtered];
    }
    return filtered;
  }, [showAllRegions, view, viewRegions, selectedRegionId]);

  const sortedSymptoms = useMemo(
    () =>
      [...symptoms].sort(
        (a, b) => new Date(b.loggedAt || 0).getTime() - new Date(a.loggedAt || 0).getTime()
      ),
    [symptoms]
  );

  const severityMeta = getPainSeverityMeta(painScore);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[420px]">
        <div className="flex flex-col items-center gap-4">
          <div className="w-12 h-12 border-4 border-[#006269] border-t-transparent rounded-full animate-spin" />
          <span className="text-[19px] font-semibold text-[#0B1D2B]">
            Loading Body Map...
          </span>
        </div>
      </div>
    );
  }

  return (
    <div className="w-full max-w-[1440px] mx-auto pb-12 space-y-6 text-[#0B1D2B]">
      {/* Page Header */}
      <header className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 bg-white p-6 sm:p-7 rounded-2xl border border-[#CBD9E2] shadow-sm">
        <div className="space-y-1.5">
          <h1 className="text-[28px] sm:text-[32px] leading-tight font-bold text-[#0B1D2B]">
            Body Pain Tracker
          </h1>
          <p className="text-[18px] sm:text-[19px] text-[#334155]">
            Tap where it hurts on the picture or choose a body area button, set how strong the pain feels, and tap Save.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3 shrink-0">
          <button
            type="button"
            onClick={() =>
              addToast({
                type: 'info',
                title: 'Summary Ready',
                message: 'Your doctor pain summary has been prepared for your next visit.',
              })
            }
            className="min-h-[50px] px-5 rounded-xl bg-white hover:bg-slate-50 border-2 border-[#CBD9E2] text-[#0B1D2B] text-[18px] font-bold flex items-center gap-2 transition-colors"
          >
            <FileDown className="w-5 h-5 text-[#006269]" />
            <span>Download Summary</span>
          </button>

          <button
            type="button"
            onClick={() => resetForNewReport(selectedRegionId, selectedRegionName, selectedSide)}
            className="min-h-[50px] px-5 rounded-xl bg-[#006269] hover:bg-[#004f54] text-white text-[18px] font-bold flex items-center gap-2 shadow-xs transition-colors"
          >
            <Plus className="w-5 h-5" />
            <span>Report New Pain</span>
          </button>
        </div>
      </header>

      {/* Main 2-Column Accessible Layout */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
        {/* ================================================================= */}
        {/* LEFT COLUMN: Large Front & Back Body Map + Easy Region Buttons    */}
        {/* ================================================================= */}
        <section
          aria-labelledby="body-picture-heading"
          className="xl:col-span-6 bg-white rounded-2xl border-2 border-[#006269]/30 shadow-sm p-5 sm:p-7 space-y-5"
        >
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-200">
            <h2 id="body-picture-heading" className="text-[26px] font-bold text-[#0B1D2B]">
              1. Pick Where It Hurts
            </h2>

            {/* Front / Back Switcher */}
            <div className="inline-flex p-1.5 rounded-xl bg-[#EAF3FF] border border-[#B8D4F5]" role="tablist">
              <button
                type="button"
                role="tab"
                aria-selected={view === 'anterior'}
                onClick={() => setView('anterior')}
                className={`min-h-[48px] px-5 rounded-lg text-[18px] font-bold transition-all ${
                  view === 'anterior'
                    ? 'bg-[#006269] text-white shadow-xs'
                    : 'text-[#0B1D2B] hover:bg-white/70'
                }`}
              >
                Front View
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={view === 'posterior'}
                onClick={() => setView('posterior')}
                className={`min-h-[48px] px-5 rounded-lg text-[18px] font-bold transition-all ${
                  view === 'posterior'
                    ? 'bg-[#006269] text-white shadow-xs'
                    : 'text-[#0B1D2B] hover:bg-white/70'
                }`}
              >
                Back View
              </button>
            </div>
          </div>

          {/* Zoom Controls Row */}
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-[18px] font-semibold text-[#334155]">
              Showing: <strong className="text-[#0B1D2B]">{view === 'anterior' ? 'Front of Body' : 'Back of Body'}</strong>
            </p>

            <div className="flex items-center gap-2 bg-[#F8FBFF] p-1.5 rounded-xl border border-[#CBD9E2]">
              <button
                type="button"
                onClick={() => setZoomLevel(Math.max(85, zoomLevel - 15))}
                className="min-h-[48px] min-w-[48px] rounded-lg bg-white hover:bg-[#EAF3FF] border border-[#CBD9E2] text-[#0B1D2B] flex items-center justify-center"
                aria-label="Zoom out body picture"
                title="Zoom Out"
              >
                <ZoomOut className="w-5 h-5" />
              </button>
              <span className="text-[18px] font-bold text-[#0B1D2B] px-2 min-w-[64px] text-center">
                {zoomLevel}%
              </span>
              <button
                type="button"
                onClick={() => setZoomLevel(Math.min(130, zoomLevel + 15))}
                className="min-h-[48px] min-w-[48px] rounded-lg bg-white hover:bg-[#EAF3FF] border border-[#CBD9E2] text-[#0B1D2B] flex items-center justify-center"
                aria-label="Zoom in body picture"
                title="Zoom In"
              >
                <ZoomIn className="w-5 h-5" />
              </button>
              <button
                type="button"
                onClick={() => setZoomLevel(100)}
                className="min-h-[48px] px-3 rounded-lg bg-white hover:bg-[#EAF3FF] border border-[#CBD9E2] text-[#0B1D2B] text-[16px] sm:text-[18px] font-bold flex items-center gap-1.5"
                title="Reset zoom"
              >
                <RotateCcw className="w-4 h-4" />
                <span>Reset</span>
              </button>
            </div>
          </div>

          {/* Large Anatomical Illustration on .body-map-grid */}
          <div className="body-map-grid rounded-2xl border-2 border-[#CBD9E2] overflow-auto shadow-xs p-2">
            <div
              style={{ transform: `scale(${zoomLevel / 100})`, transformOrigin: 'top center' }}
              className="transition-transform duration-200"
            >
              <BodyMapSvg
                view={view}
                selectedRegionId={selectedRegionId}
                onSelectRegion={handleSelectRegion}
                symptoms={symptoms}
              />
            </div>
          </div>

          {/* Status Guide (Never Color Alone) */}
          <div className="bg-[#F8FBFF] border border-[#CBD9E2] rounded-xl p-4">
            <p className="text-[18px] font-bold text-[#0B1D2B] mb-2">Map Symbols Meaning</p>
            <div className="flex flex-wrap gap-4 text-[18px] font-semibold">
              <span className="inline-flex items-center gap-2 text-[#92400E]">
                <Activity className="w-5 h-5 text-[#D97706]" />
                <span>Number Pin = Monitoring Pain</span>
              </span>
              <span className="inline-flex items-center gap-2 text-[#991B1B]">
                <AlertTriangle className="w-5 h-5 text-[#DC2626]" />
                <span>! Pin = Needs Attention</span>
              </span>
              <span className="inline-flex items-center gap-2 text-[#0F5132]">
                <CheckCircle2 className="w-5 h-5 text-[#126545]" />
                <span>Check = Healed</span>
              </span>
            </div>
          </div>

          {/* Easy-to-Tap Body Region Buttons */}
          <div className="bg-[#EAF3FF] border border-[#B8D4F5] rounded-2xl p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-[20px] font-bold text-[#0B1D2B]">
                Or Tap a Body Part Button
              </h3>
              <button
                type="button"
                onClick={() => setShowAllRegions((prev) => !prev)}
                className="min-h-[48px] px-4 rounded-xl bg-white hover:bg-slate-50 border border-[#B8D4F5] text-[#006269] text-[18px] font-bold flex items-center gap-1.5"
              >
                <span>{showAllRegions ? 'Fewer Areas' : 'All Body Areas'}</span>
                {showAllRegions ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
              </button>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              {visibleQuickRegions.map((reg) => {
                const isSelected = reg.id === selectedRegionId;
                return (
                  <button
                    key={reg.id}
                    type="button"
                    onClick={() => handleSelectRegion(reg.id, reg.name, reg.side)}
                    aria-pressed={isSelected}
                    className={`min-h-[50px] px-4 py-2.5 rounded-xl border-2 text-left text-[18px] font-bold flex items-center justify-between gap-2 transition-colors ${
                      isSelected
                        ? 'bg-[#006269] border-[#006269] text-white'
                        : 'bg-white hover:bg-[#F8FBFF] border-[#CBD9E2] text-[#0B1D2B]'
                    }`}
                  >
                    <span>{reg.name}</span>
                    {isSelected && <CheckCircle2 className="w-5 h-5 shrink-0" />}
                  </button>
                );
              })}
            </div>
          </div>
        </section>

        {/* ================================================================= */}
        {/* RIGHT COLUMN: Simple Elderly Pain Entry Form + Previous Reports   */}
        {/* ================================================================= */}
        <div className="xl:col-span-6 flex flex-col gap-6">
          {/* Pain Entry Form Card */}
          <section
            aria-labelledby="pain-form-heading"
            className="bg-white rounded-2xl border-2 border-[#006269]/30 shadow-sm p-6 sm:p-7 space-y-6"
          >
            <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-200">
              <div>
                <p className="text-[18px] font-semibold text-[#006269]">
                  {editingSymptomId ? 'Updating Saved Pain Report' : '2. Tell Us About Your Pain'}
                </p>
                <h2 id="pain-form-heading" className="text-[28px] font-bold text-[#0B1D2B] mt-0.5">
                  {selectedRegionName}
                </h2>
              </div>

              <span className="px-4 py-2 rounded-xl bg-[#EAF3FF] border border-[#B8D4F5] text-[18px] font-bold text-[#0B1D2B]">
                Side: {selectedSide.charAt(0).toUpperCase() + selectedSide.slice(1)}
              </span>
            </div>

            <form onSubmit={handleSaveSymptom} className="space-y-6">
              {/* Large Pain Intensity Slider + Stepper + Mild/Moderate/Severe Buttons */}
              <div className="bg-[#F8FBFF] border border-[#CBD9E2] rounded-2xl p-5 space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <label htmlFor="pain-intensity-slider" className="text-[20px] font-bold text-[#0B1D2B]">
                    How strong is the pain? (0 to 10)
                  </label>
                  <span
                    className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl border text-[19px] font-bold ${severityMeta.badgeClass}`}
                  >
                    {painScore >= 7 ? (
                      <AlertTriangle className="w-5 h-5 shrink-0" />
                    ) : painScore >= 4 ? (
                      <Activity className="w-5 h-5 shrink-0" />
                    ) : (
                      <Smile className="w-5 h-5 shrink-0" />
                    )}
                    <span>
                      {painScore} / 10 — {severityMeta.level}
                    </span>
                  </span>
                </div>

                {/* Big Slider + Minus / Plus Stepper Buttons */}
                <div className="flex items-center gap-3">
                  <button
                    type="button"
                    onClick={() => handlePainScoreChange(painScore - 1)}
                    aria-label="Decrease pain level"
                    className="min-h-[48px] min-w-[48px] rounded-xl bg-white hover:bg-[#EAF3FF] border-2 border-[#CBD9E2] text-[#0B1D2B] flex items-center justify-center shrink-0"
                  >
                    <Minus className="w-6 h-6" />
                  </button>

                  <input
                    id="pain-intensity-slider"
                    type="range"
                    min="0"
                    max="10"
                    step="1"
                    value={painScore}
                    onChange={(e) => handlePainScoreChange(Number(e.target.value))}
                    className="w-full h-4 accent-[#006269] bg-slate-200 rounded-full cursor-pointer"
                  />

                  <button
                    type="button"
                    onClick={() => handlePainScoreChange(painScore + 1)}
                    aria-label="Increase pain level"
                    className="min-h-[48px] min-w-[48px] rounded-xl bg-white hover:bg-[#EAF3FF] border-2 border-[#CBD9E2] text-[#0B1D2B] flex items-center justify-center shrink-0"
                  >
                    <Plus className="w-6 h-6" />
                  </button>
                </div>

                {/* Descriptive Level Quick Buttons: Mild, Moderate, Severe */}
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <button
                    type="button"
                    onClick={() => handlePainScoreChange(2)}
                    aria-pressed={painScore <= 3}
                    className={`min-h-[56px] px-4 py-2.5 rounded-xl border-2 text-[18px] font-bold flex flex-col items-center justify-center transition-all ${
                      painScore <= 3
                        ? 'bg-[#E8F5EE] border-[#126545] text-[#0F5132] ring-2 ring-[#126545]/25'
                        : 'bg-white hover:bg-[#E8F5EE]/50 border-[#CBD9E2] text-[#0B1D2B]'
                    }`}
                  >
                    <span>Mild</span>
                    <span className="text-[16px] font-medium">1 to 3</span>
                  </button>

                  <button
                    type="button"
                    onClick={() => handlePainScoreChange(5)}
                    aria-pressed={painScore >= 4 && painScore <= 6}
                    className={`min-h-[56px] px-4 py-2.5 rounded-xl border-2 text-[18px] font-bold flex flex-col items-center justify-center transition-all ${
                      painScore >= 4 && painScore <= 6
                        ? 'bg-[#FFF2D9] border-[#B87A28] text-[#92400E] ring-2 ring-[#B87A28]/25'
                        : 'bg-white hover:bg-[#FFF2D9]/50 border-[#CBD9E2] text-[#0B1D2B]'
                    }`}
                  >
                    <span>Moderate</span>
                    <span className="text-[16px] font-medium">4 to 6</span>
                  </button>

                  <button
                    type="button"
                    onClick={() => handlePainScoreChange(8)}
                    aria-pressed={painScore >= 7}
                    className={`min-h-[56px] px-4 py-2.5 rounded-xl border-2 text-[18px] font-bold flex flex-col items-center justify-center transition-all ${
                      painScore >= 7
                        ? 'bg-[#FCE8E8] border-[#C53030] text-[#991B1B] ring-2 ring-[#C53030]/25'
                        : 'bg-white hover:bg-[#FCE8E8]/50 border-[#CBD9E2] text-[#0B1D2B]'
                    }`}
                  >
                    <span>Severe</span>
                    <span className="text-[16px] font-medium">7 to 10</span>
                  </button>
                </div>

                <p className="text-[18px] text-[#334155] font-medium">{severityMeta.description}</p>
              </div>

              {/* Simple Pain Description Input + Optional Voice Input */}
              <div className="space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <label htmlFor="pain-description-input" className="text-[20px] font-bold text-[#0B1D2B]">
                    Describe Your Pain
                  </label>

                  <button
                    type="button"
                    disabled={isTranscribing}
                    onClick={handleVoiceToggle}
                    className={`min-h-[48px] px-4 rounded-xl border-2 text-[18px] font-bold flex items-center gap-2 transition-colors ${
                      isListening
                        ? 'bg-[#FCE8E8] border-[#C53030] text-[#991B1B]'
                        : 'bg-[#EAF3FF] hover:bg-[#DCEBFF] border-[#B8D4F5] text-[#006269]'
                    }`}
                  >
                    {isListening ? (
                      <>
                        <MicOff className="w-5 h-5" />
                        <span>Done Speaking</span>
                      </>
                    ) : (
                      <>
                        <Mic className="w-5 h-5" />
                        <span>{isTranscribing ? 'Listening...' : 'Speak Pain Details'}</span>
                      </>
                    )}
                  </button>
                </div>

                {isListening && (
                  <div className="p-3.5 rounded-xl bg-[#FCE8E8] border border-[#F5B8B8] text-[18px] font-semibold text-[#991B1B]">
                    Microphone is on. Speak clearly — it will stop automatically when you pause.
                  </div>
                )}

                <textarea
                  id="pain-description-input"
                  rows={3}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="For example: My right knee aches when climbing stairs in the morning."
                  className="w-full p-4 rounded-xl bg-[#F8FBFF] border-2 border-[#CBD9E2] focus:border-[#006269] focus:bg-white text-[18px] text-[#0B1D2B] placeholder:text-slate-500 focus:outline-none"
                />
              </div>

              {/* Optional Clinical Details Toggle (Preserves all existing backend fields cleanly) */}
              <div className="border-t border-slate-200 pt-3">
                <button
                  type="button"
                  onClick={() => setShowClinicalExtras((prev) => !prev)}
                  className="min-h-[48px] px-4 rounded-xl bg-[#F8FBFF] hover:bg-[#EAF3FF] border border-[#CBD9E2] text-[#006269] text-[18px] font-bold flex items-center gap-2"
                >
                  <span>
                    {showClinicalExtras ? 'Hide Extra Details' : 'Add Extra Details for Doctor (Optional)'}
                  </span>
                  {showClinicalExtras ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
                </button>

                {showClinicalExtras && (
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-4">
                    <div>
                      <label className="block text-[18px] font-bold text-[#0B1D2B] mb-1.5">
                        Pain Feeling
                      </label>
                      <select
                        value={painType}
                        onChange={(e) => setPainType(e.target.value as Symptom['painType'])}
                        className="w-full min-h-[48px] px-3.5 rounded-xl bg-[#F8FBFF] border border-[#CBD9E2] text-[18px]"
                      >
                        <option value="dull-ache">Dull Ache</option>
                        <option value="sharp">Sharp</option>
                        <option value="throbbing">Throbbing</option>
                        <option value="stiffness">Stiffness</option>
                        <option value="burning">Burning</option>
                        <option value="tingling">Tingling</option>
                      </select>
                    </div>

                    <div>
                      <label className="block text-[18px] font-bold text-[#0B1D2B] mb-1.5">
                        When It Happens
                      </label>
                      <select
                        value={frequency}
                        onChange={(e) => setFrequency(e.target.value as Symptom['frequency'])}
                        className="w-full min-h-[48px] px-3.5 rounded-xl bg-[#F8FBFF] border border-[#CBD9E2] text-[18px]"
                      >
                        <option value="on-movement">When Moving</option>
                        <option value="constant">All the Time</option>
                        <option value="intermittent">Comes and Goes</option>
                        <option value="morning-only">Morning Only</option>
                      </select>
                    </div>

                    <div>
                      <label className="block text-[18px] font-bold text-[#0B1D2B] mb-1.5">
                        How Long You Had It
                      </label>
                      <input
                        type="text"
                        value={duration}
                        onChange={(e) => setDuration(e.target.value)}
                        placeholder="e.g. 3 days"
                        className="w-full min-h-[48px] px-3.5 rounded-xl bg-[#F8FBFF] border border-[#CBD9E2] text-[18px]"
                      />
                    </div>

                    <div>
                      <label className="block text-[18px] font-bold text-[#0B1D2B] mb-1.5">
                        Report Status
                      </label>
                      <select
                        value={status}
                        onChange={(e) => setStatus(e.target.value as SymptomStatus)}
                        className="w-full min-h-[48px] px-3.5 rounded-xl bg-[#F8FBFF] border border-[#CBD9E2] text-[18px]"
                      >
                        <option value="monitoring">Monitoring</option>
                        <option value="attention">Needs Attention</option>
                        <option value="resolved">Healed / Resolved</option>
                      </select>
                    </div>

                    <div>
                      <label className="block text-[18px] font-bold text-[#0B1D2B] mb-1.5">
                        What Makes It Worse
                      </label>
                      <input
                        type="text"
                        value={aggravating}
                        onChange={(e) => setAggravating(e.target.value)}
                        placeholder="e.g. Stairs, bending"
                        className="w-full min-h-[48px] px-3.5 rounded-xl bg-[#F8FBFF] border border-[#CBD9E2] text-[18px]"
                      />
                    </div>

                    <div>
                      <label className="block text-[18px] font-bold text-[#0B1D2B] mb-1.5">
                        What Helps Ease It
                      </label>
                      <input
                        type="text"
                        value={relieving}
                        onChange={(e) => setRelieving(e.target.value)}
                        placeholder="e.g. Warm cloth, rest"
                        className="w-full min-h-[48px] px-3.5 rounded-xl bg-[#F8FBFF] border border-[#CBD9E2] text-[18px]"
                      />
                    </div>
                  </div>
                )}
              </div>

              {/* Save / Resolve / Delete Action Buttons */}
              <div className="pt-2 flex flex-wrap items-center gap-3">
                <button
                  type="submit"
                  disabled={isSaving}
                  className="min-h-[58px] flex-1 min-w-[220px] px-6 rounded-xl bg-[#006269] hover:bg-[#004f54] disabled:opacity-60 text-white text-[20px] font-bold flex items-center justify-center gap-2.5 shadow-sm transition-colors"
                >
                  <CheckCircle2 className="w-6 h-6 shrink-0" />
                  <span>
                    {isSaving
                      ? 'Saving Report...'
                      : editingSymptomId
                      ? 'Save Pain Report Changes'
                      : 'Save Pain Report'}
                  </span>
                </button>

                {editingSymptomId && status !== 'resolved' && (
                  <button
                    type="button"
                    onClick={() => handleResolveSymptom(editingSymptomId)}
                    className="min-h-[54px] px-5 rounded-xl bg-[#E8F5EE] hover:bg-[#D5EDE0] border-2 border-[#A7DFC2] text-[#0F5132] text-[18px] font-bold flex items-center gap-2 transition-colors"
                  >
                    <CheckCircle2 className="w-5 h-5 shrink-0" />
                    <span>Mark Healed</span>
                  </button>
                )}

                {editingSymptomId && (
                  <button
                    type="button"
                    onClick={() => handleDeleteSymptom(editingSymptomId)}
                    className="min-h-[54px] px-4 rounded-xl bg-white hover:bg-[#FCE8E8] border-2 border-[#F5B8B8] text-[#991B1B] text-[18px] font-bold flex items-center gap-2 transition-colors"
                  >
                    <Trash2 className="w-5 h-5 shrink-0" />
                    <span>Delete</span>
                  </button>
                )}
              </div>
            </form>
          </section>

          {/* Gentle Safety Note */}
          <div className="bg-[#EAF3FF] border border-[#B8D4F5] rounded-2xl p-5 flex items-start gap-3">
            <ShieldAlert className="w-6 h-6 text-[#006269] shrink-0 mt-1" />
            <p className="text-[18px] text-[#0B1D2B]">
              <strong>Health Note:</strong> Your pain reports help your family and doctor follow how you feel. If you ever feel sudden chest or heart pain, call <strong>112</strong> or press <strong>SOS</strong> right away.
            </p>
          </div>

          {/* Previous Pain Observations List */}
          <section
            aria-labelledby="previous-pain-heading"
            className="bg-white rounded-2xl border border-[#CBD9E2] shadow-sm p-6 sm:p-7 space-y-4"
          >
            <h2 id="previous-pain-heading" className="text-[26px] font-bold text-[#0B1D2B]">
              Your Previous Pain Reports
            </h2>

            {sortedSymptoms.length === 0 ? (
              <p className="text-[18px] text-[#334155]">
                No pain reports saved yet. Tap a body area to add one.
              </p>
            ) : (
              <div className="space-y-3">
                {sortedSymptoms.map((s) => {
                  const sev = getPainSeverityMeta(s.painScore);
                  const st = getSymptomStatusBadge(s.status);
                  const StIcon = st.Icon;
                  const isCurrent = s.id === editingSymptomId;

                  return (
                    <button
                      key={s.id}
                      type="button"
                      onClick={() => populateFormFromSymptom(s)}
                      className={`w-full text-left p-5 rounded-2xl border-2 transition-colors space-y-2.5 ${
                        isCurrent
                          ? 'bg-[#EAF3FF] border-[#006269]'
                          : 'bg-[#F8FBFF] hover:bg-[#EAF3FF]/70 border-[#CBD9E2]'
                      }`}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="text-[20px] font-bold text-[#0B1D2B]">
                          {s.regionName}
                        </span>
                        <div className="flex flex-wrap items-center gap-2">
                          <span
                            className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full border text-[16px] sm:text-[18px] font-bold ${sev.badgeClass}`}
                          >
                            <span>
                              {s.painScore}/10 • {sev.level}
                            </span>
                          </span>
                          <span
                            className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full border text-[16px] sm:text-[18px] font-bold ${st.className}`}
                          >
                            <StIcon className="w-4 h-4 shrink-0" />
                            <span>{st.label}</span>
                          </span>
                        </div>
                      </div>

                      {s.notes && (
                        <p className="text-[18px] text-[#1E293B] line-clamp-2">{s.notes}</p>
                      )}

                      <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-[17px] font-semibold text-[#334155]">
                        <span>
                          {formatReadableDate(s.loggedAt)} • {s.onsetDuration}
                        </span>
                        <span className="inline-flex items-center gap-1.5 text-[#006269] font-bold">
                          <Edit2 className="w-4 h-4" />
                          <span>Tap to Update</span>
                        </span>
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  );
};
