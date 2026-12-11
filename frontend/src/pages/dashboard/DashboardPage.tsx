import React, { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAppStore } from '../../store';
import { healthService } from '../../services/health.service';
import { medicationService } from '../../services/medication.service';
import { appointmentService } from '../../services/appointment.service';
import { emergencyService } from '../../services/emergency.service';
import {
  Appointment,
  EmergencyContact,
  HealthCheckIn,
  MedicationDose,
  Symptom,
} from '../../types';
import { mockDb } from '../../mocks/mockDb';
import {
  formatFoodInstruction,
  formatReadableDate,
  formatReadableTime,
  formatTime12h,
  getPainSeverityMeta,
} from '../../utils/healthUiHelpers';
import {
  Activity,
  AlertTriangle,
  Bell,
  Bot,
  Calendar,
  CheckCircle2,
  ChevronRight,
  Clock,
  Frown,
  LifeBuoy,
  MapPin,
  Meh,
  Phone,
  Pill,
  Plus,
  Smile,
  Stethoscope,
  Users,
} from 'lucide-react';

type DailyFeelingChoice = 'good' | 'unwell' | 'help';

interface SimpleNotificationItem {
  id: string;
  label: string;
  actionText: string;
  path: string;
}

const getDoseStatusMeta = (status: MedicationDose['status']) => {
  if (status === 'taken') {
    return {
      label: 'Taken',
      className: 'bg-[#E8F5EE] text-[#0F5132] border-[#A7DFC2]',
      Icon: CheckCircle2,
    };
  }
  if (status === 'missed') {
    return {
      label: 'Missed',
      className: 'bg-[#FCE8E8] text-[#991B1B] border-[#F5B8B8]',
      Icon: AlertTriangle,
    };
  }
  return {
    label: 'Upcoming',
    className: 'bg-[#EAF3FF] text-[#0B4A6F] border-[#B8D4F5]',
    Icon: Clock,
  };
};

const inferFeelingChoice = (checkIn?: HealthCheckIn): DailyFeelingChoice | null => {
  if (!checkIn) return null;
  const note = (checkIn.symptomNotes || '').toLowerCase();
  if (note.includes('need help') || checkIn.energyLevel === 'exhausted') return 'help';
  if (
    note.includes('not feeling well') ||
    checkIn.mood === 'low' ||
    checkIn.mood === 'neutral'
  ) {
    return 'unwell';
  }
  return 'good';
};

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const { user, addToast } = useAppStore();

  const [checkIns, setCheckIns] = useState<HealthCheckIn[]>([]);
  const [doses, setDoses] = useState<MedicationDose[]>([]);
  const [symptoms, setSymptoms] = useState<Symptom[]>([]);
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [contacts, setContacts] = useState<EmergencyContact[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [updatingDoseId, setUpdatingDoseId] = useState<string | null>(null);
  const [savingFeeling, setSavingFeeling] = useState<DailyFeelingChoice | null>(null);
  const [selectedFeelingOverride, setSelectedFeelingOverride] =
    useState<DailyFeelingChoice | null>(null);
  const [showNotifications, setShowNotifications] = useState<boolean>(false);

  const loadDashboardData = async () => {
    try {
      const results = await Promise.allSettled([
        healthService.getCheckIns(),
        medicationService.getTodayDoses(),
        healthService.getSymptoms(),
        appointmentService.getAppointments(),
        emergencyService.getContacts(),
      ]);

      const chk =
        results[0].status === 'fulfilled' && Array.isArray(results[0].value)
          ? results[0].value
          : mockDb.getCheckIns();
      const d =
        results[1].status === 'fulfilled' && Array.isArray(results[1].value)
          ? results[1].value
          : mockDb.getDoses();
      const sym =
        results[2].status === 'fulfilled' && Array.isArray(results[2].value)
          ? results[2].value
          : mockDb.getSymptoms();
      const apt =
        results[3].status === 'fulfilled' && Array.isArray(results[3].value)
          ? results[3].value
          : mockDb.getAppointments();
      const emg =
        results[4].status === 'fulfilled' && Array.isArray(results[4].value)
          ? results[4].value
          : mockDb.getEmergencyContacts();

      setCheckIns(chk);
      setDoses(d);
      setSymptoms(sym);
      setAppointments(apt);
      setContacts(emg);
    } catch (err) {
      console.error('Failed to load dashboard data, using local fallback:', err);
      setCheckIns(mockDb.getCheckIns());
      setDoses(mockDb.getDoses());
      setSymptoms(mockDb.getSymptoms());
      setAppointments(mockDb.getAppointments());
      setContacts(mockDb.getEmergencyContacts());
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboardData();
  }, []);

  const firstName = (user.name || 'Demo User').trim().split(' ')[0] || 'Demo User';
  const todayStr = new Date().toISOString().split('T')[0];
  const todayFormatted = new Date().toLocaleDateString('en-US', {
    weekday: 'long',
    month: 'long',
    day: 'numeric',
    year: 'numeric',
  });

  const todayCheckIn = useMemo(
    () => checkIns.find((c) => c.date === todayStr),
    [checkIns, todayStr]
  );

  const currentFeeling = selectedFeelingOverride ?? inferFeelingChoice(todayCheckIn);

  const primaryCaregiver = useMemo(() => {
    const primaryContact =
      contacts.find((c) => c.isPrimary) || contacts.find((c) => c.canReceiveSOS) || contacts[0];
    if (primaryContact) {
      return {
        name: primaryContact.name,
        relationship: primaryContact.relationship,
        phone: primaryContact.phone,
      };
    }
    if (user.primaryCaregiver) {
      return user.primaryCaregiver;
    }
    return {
      name: 'Caregiver Example',
      relationship: 'Son',
      phone: '+91 00000 00001',
    };
  }, [contacts, user.primaryCaregiver]);

  // Medicines sorting: missed first, then snoozed/upcoming, then skipped, then taken
  const sortedDoses = useMemo(() => {
    const priority: Record<MedicationDose['status'], number> = {
      missed: 0,
      snoozed: 1,
      pending: 2,
      skipped: 3,
      taken: 4,
    };
    return [...doses].sort((a, b) => {
      const pDiff = (priority[a.status] ?? 5) - (priority[b.status] ?? 5);
      if (pDiff !== 0) return pDiff;
      return (a.scheduledTime || '').localeCompare(b.scheduledTime || '');
    });
  }, [doses]);

  const featuredDose = useMemo(
    () => sortedDoses.find((d) => d.status === 'missed' || d.status === 'snoozed' || d.status === 'pending') || null,
    [sortedDoses]
  );
  const otherDoses = useMemo(
    () => (featuredDose ? sortedDoses.filter((d) => d.id !== featuredDose.id) : sortedDoses),
    [sortedDoses, featuredDose]
  );

  const takenCount = doses.filter((d) => d.status === 'taken').length;
  const totalDosesCount = doses.length;
  const missedCount = doses.filter((d) => d.status === 'missed').length;
  const upcomingCount = doses.filter((d) => d.status === 'pending' || d.status === 'snoozed').length;
  const progressPercent =
    totalDosesCount > 0 ? Math.round((takenCount / totalDosesCount) * 100) : 0;

  // Next upcoming appointment (sorted earliest upcoming first)
  const upcomingAppointment = useMemo(() => {
    const upcoming = appointments
      .filter((a) => a.status === 'upcoming')
      .sort((a, b) => new Date(a.dateTime).getTime() - new Date(b.dateTime).getTime());
    return upcoming[0] || null;
  }, [appointments]);

  // Latest two recent pain reports (newest active first, fallback to recent resolved if fewer than 2 active)
  const recentPainReports = useMemo(() => {
    const byDateDesc = (a: Symptom, b: Symptom) =>
      new Date(b.loggedAt || 0).getTime() - new Date(a.loggedAt || 0).getTime();
    const active = symptoms.filter((s) => s.status !== 'resolved').sort(byDateDesc);
    if (active.length >= 2) return active.slice(0, 2);
    const resolved = symptoms.filter((s) => s.status === 'resolved').sort(byDateDesc);
    return [...active, ...resolved].slice(0, 2);
  }, [symptoms]);

  const notifications = useMemo<SimpleNotificationItem[]>(() => {
    const items: SimpleNotificationItem[] = [];
    if (featuredDose) {
      items.push({
        id: `dose-${featuredDose.id}`,
        label:
          featuredDose.status === 'missed'
            ? `Missed medicine: ${featuredDose.medicationName} (${formatTime12h(featuredDose.scheduledTime)})`
            : `Next medicine due at ${formatTime12h(featuredDose.scheduledTime)}: ${featuredDose.medicationName}`,
        actionText: 'View Schedule',
        path: '/medications',
      });
    }
    if (!todayCheckIn) {
      items.push({
        id: 'checkin-pending',
        label: 'Please tell us how you are feeling today.',
        actionText: 'Full Check-In',
        path: '/check-in',
      });
    }
    if (upcomingAppointment) {
      items.push({
        id: `apt-${upcomingAppointment.id}`,
        label: `Upcoming visit with ${upcomingAppointment.doctorName} on ${formatReadableDate(
          upcomingAppointment.dateTime
        )}`,
        actionText: 'View Details',
        path: '/appointments',
      });
    }
    return items;
  }, [featuredDose, todayCheckIn, upcomingAppointment]);

  const handleTakeDose = async (doseId: string, medName: string) => {
    if (updatingDoseId) return;
    setUpdatingDoseId(doseId);
    try {
      const updated = await medicationService.markDoseStatus(doseId, 'taken');
      setDoses((prev) => prev.map((d) => (d.id === doseId ? updated : d)));
      addToast({
        type: 'success',
        title: 'Medicine Marked as Taken',
        message: `${medName} has been recorded for today.`,
      });
    } catch {
      addToast({
        type: 'error',
        title: 'Could Not Update Medicine',
        message: 'Please try again in a moment.',
      });
    } finally {
      setUpdatingDoseId(null);
    }
  };

  const handleFeelingCheckIn = async (choice: DailyFeelingChoice) => {
    if (savingFeeling) return;
    setSavingFeeling(choice);

    const payloadByChoice: Record<
      DailyFeelingChoice,
      {
        mood: HealthCheckIn['mood'];
        energyLevel: HealthCheckIn['energyLevel'];
        painScore: number;
        symptomNotes: string;
        toastTitle: string;
        toastMessage: string;
      }
    > = {
      good: {
        mood: 'good',
        energyLevel: 'normal',
        painScore:
          todayCheckIn && todayCheckIn.painScore <= 3 ? todayCheckIn.painScore : 1,
        symptomNotes: 'Daily quick check-in: Feeling Good',
        toastTitle: 'Checked In: Feeling Good',
        toastMessage: 'Glad to hear you are feeling well today.',
      },
      unwell: {
        mood: 'neutral',
        energyLevel: 'low',
        painScore: todayCheckIn && todayCheckIn.painScore >= 4 ? todayCheckIn.painScore : 5,
        symptomNotes: 'Daily quick check-in: Not Feeling Well',
        toastTitle: 'Checked In: Not Feeling Well',
        toastMessage: 'Saved. You can report pain or ask Aura if you need care advice.',
      },
      help: {
        mood: 'low',
        energyLevel: 'exhausted',
        painScore: 7,
        symptomNotes: 'Daily quick check-in: Need Help',
        toastTitle: 'Help Options Ready',
        toastMessage: 'Use Contact Caregiver or Ask Aura below to get help right away.',
      },
    };

    const config = payloadByChoice[choice];

    try {
      const saved = await healthService.saveCheckIn({
        date: todayStr,
        timeOfDay: 'morning',
        mood: config.mood,
        sleepHours: todayCheckIn?.sleepHours ?? 7,
        sleepQuality: todayCheckIn?.sleepQuality ?? 'sound',
        energyLevel: config.energyLevel,
        painScore: config.painScore,
        painLocation: todayCheckIn?.painLocation,
        systolicBP: todayCheckIn?.systolicBP,
        diastolicBP: todayCheckIn?.diastolicBP,
        bloodSugar: todayCheckIn?.bloodSugar,
        bloodSugarType: todayCheckIn?.bloodSugarType,
        waterGlasses: todayCheckIn?.waterGlasses ?? 6,
        medsTakenConfirmed: totalDosesCount > 0 ? takenCount === totalDosesCount : true,
        symptomNotes: config.symptomNotes,
      });

      setCheckIns((prev) => [saved, ...prev.filter((c) => c.date !== todayStr)]);
      setSelectedFeelingOverride(choice);
      addToast({
        type: choice === 'help' ? 'warning' : 'success',
        title: config.toastTitle,
        message: config.toastMessage,
      });
    } catch {
      addToast({
        type: 'error',
        title: 'Could Not Save Check-In',
        message: 'Please try again.',
      });
    } finally {
      setSavingFeeling(null);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[420px]">
        <div className="flex flex-col items-center gap-4">
          <div className="w-12 h-12 border-4 border-[#006269] border-t-transparent rounded-full animate-spin" />
          <span className="text-[19px] font-semibold text-[#0B1D2B]">
            Loading your health dashboard...
          </span>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col w-full gap-6 pb-12 max-w-[1360px] mx-auto text-[#0B1D2B]">
      {/* =================================================================== */}
      {/* 1. HEADER: Simple Greeting, Date, Notification Indicator & Caregiver */}
      {/* =================================================================== */}
      <header className="bg-white rounded-2xl border border-[#CBD9E2] shadow-sm p-6 sm:p-7 space-y-5">
        <div className="flex flex-col xl:flex-row xl:items-center justify-between gap-5">
          <div className="space-y-1.5">
            <h1 className="text-[28px] sm:text-[32px] leading-tight font-bold text-[#0B1D2B]">
              Good Morning, {firstName}!
            </h1>
            <p className="text-[18px] sm:text-[20px] font-medium text-[#334155] flex items-center gap-2.5">
              <Calendar className="w-6 h-6 text-[#006269] shrink-0" />
              <span>{todayFormatted}</span>
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            {/* Simple Notification Indicator */}
            <button
              type="button"
              onClick={() => setShowNotifications((prev) => !prev)}
              aria-expanded={showNotifications}
              className="min-h-[52px] min-w-[48px] px-5 py-3 rounded-xl bg-[#EAF3FF] hover:bg-[#DCEBFF] border-2 border-[#B8D4F5] text-[#0B1D2B] text-[18px] font-bold flex items-center gap-2.5 transition-colors"
            >
              <Bell className="w-6 h-6 text-[#006269] shrink-0" />
              <span>
                {notifications.length > 0
                  ? `${notifications.length} Reminder${notifications.length > 1 ? 's' : ''}`
                  : 'No New Alerts'}
              </span>
            </button>

            {/* Quick Caregiver Access */}
            <div className="bg-[#EAF3FF] border-2 border-[#B8D4F5] rounded-xl px-4 py-2.5 flex flex-wrap items-center gap-3">
              <div className="flex items-center gap-2.5">
                <div className="w-11 h-11 rounded-lg bg-white flex items-center justify-center shrink-0">
                  <Users className="w-6 h-6 text-[#006269]" />
                </div>
                <div>
                  <p className="text-[18px] font-bold text-[#0B1D2B] leading-tight">
                    {primaryCaregiver.name} ({primaryCaregiver.relationship})
                  </p>
                  <p className="text-[16px] sm:text-[18px] font-medium text-[#334155]">
                    {primaryCaregiver.phone}
                  </p>
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <a
                  href={`tel:${primaryCaregiver.phone.replace(/\s+/g, '')}`}
                  className="min-h-[48px] px-4 rounded-xl bg-[#006269] hover:bg-[#004f54] text-white text-[18px] font-bold flex items-center gap-2 transition-colors"
                >
                  <Phone className="w-5 h-5 shrink-0" />
                  <span>Call</span>
                </a>
                <button
                  type="button"
                  onClick={() => navigate('/emergency')}
                  className="min-h-[48px] px-4 rounded-xl bg-white hover:bg-slate-50 border border-[#006269]/30 text-[#006269] text-[18px] font-bold transition-colors"
                >
                  Caregiver Page
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Simple Notifications Dropdown / Panel */}
        {showNotifications && (
          <div
            className="bg-[#F8FBFF] border border-[#CBD9E2] rounded-xl p-4 sm:p-5 space-y-3"
            role="region"
            aria-label="Your daily reminders"
          >
            <h2 className="text-[20px] font-bold text-[#0B1D2B]">Today&apos;s Reminders</h2>
            {notifications.length === 0 ? (
              <p className="text-[18px] text-[#334155]">
                Everything is up to date for today.
              </p>
            ) : (
              <div className="space-y-2.5">
                {notifications.map((item) => (
                  <div
                    key={item.id}
                    className="bg-white border border-[#CBD9E2] rounded-xl p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                  >
                    <p className="text-[18px] font-medium text-[#0B1D2B]">{item.label}</p>
                    <button
                      type="button"
                      onClick={() => navigate(item.path)}
                      className="min-h-[48px] px-4 rounded-xl bg-[#EAF3FF] hover:bg-[#DCEBFF] text-[#006269] text-[18px] font-bold shrink-0 flex items-center justify-center gap-1.5"
                    >
                      <span>{item.actionText}</span>
                      <ChevronRight className="w-5 h-5" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </header>

      {/* =================================================================== */}
      {/* 2. PRIMARY MEDICINE CARD: Highlighted Next Dose + Progress + Status */}
      {/* =================================================================== */}
      <section
        aria-labelledby="medicines-heading"
        className="bg-white rounded-2xl border-2 border-[#006269]/35 shadow-sm p-6 sm:p-8 space-y-6"
      >
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl bg-[#EAF3FF] flex items-center justify-center shrink-0">
              <Pill className="w-7 h-7 text-[#006269]" />
            </div>
            <div>
              <h2 id="medicines-heading" className="text-[26px] sm:text-[30px] font-bold text-[#0B1D2B]">
                Your Medicines Today
              </h2>
              <p className="text-[18px] text-[#334155]">
                See what you need to take and mark it once you have taken it.
              </p>
            </div>
          </div>

          <Link
            to="/medications"
            className="min-h-[48px] px-5 rounded-xl bg-[#EAF3FF] hover:bg-[#DCEBFF] text-[#006269] text-[18px] font-bold flex items-center justify-center gap-1.5 shrink-0"
          >
            <span>All Medicines</span>
            <ChevronRight className="w-5 h-5" />
          </Link>
        </div>

        {/* Simple Progress Bar */}
        <div className="bg-[#F8FBFF] border border-[#CBD9E2] rounded-2xl p-5 space-y-3">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <span className="text-[20px] font-bold text-[#0B1D2B]">
              {totalDosesCount > 0
                ? `${takenCount} of ${totalDosesCount} medicines taken today`
                : 'No medicines scheduled for today'}
            </span>
            {totalDosesCount > 0 && (
              <div className="flex flex-wrap items-center gap-4 text-[18px] font-semibold">
                <span className="inline-flex items-center gap-1.5 text-[#0F5132]">
                  <CheckCircle2 className="w-5 h-5" />
                  {takenCount} Taken
                </span>
                <span className="inline-flex items-center gap-1.5 text-[#0B4A6F]">
                  <Clock className="w-5 h-5" />
                  {upcomingCount} Upcoming
                </span>
                {missedCount > 0 && (
                  <span className="inline-flex items-center gap-1.5 text-[#991B1B]">
                    <AlertTriangle className="w-5 h-5" />
                    {missedCount} Missed
                  </span>
                )}
              </div>
            )}
          </div>

          <div
            className="w-full h-4 bg-[#E2E8F0] rounded-full overflow-hidden"
            role="progressbar"
            aria-valuenow={takenCount}
            aria-valuemin={0}
            aria-valuemax={Math.max(1, totalDosesCount)}
            aria-label="Daily medicine progress"
          >
            <div
              className="h-full bg-[#006269] rounded-full transition-all duration-300"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
        </div>

        {/* Prominent Next Medicine Due Card OR All Taken Banner */}
        {featuredDose ? (
          <div
            className={`rounded-2xl border-2 p-6 sm:p-7 flex flex-col lg:flex-row lg:items-center justify-between gap-5 ${
              featuredDose.status === 'missed'
                ? 'bg-[#FCE8E8] border-[#F5B8B8]'
                : 'bg-[#EAF3FF] border-[#9EC5EA]'
            }`}
          >
            <div className="space-y-2.5">
              {(() => {
                const statusMeta = getDoseStatusMeta(featuredDose.status);
                const StatusIcon = statusMeta.Icon;
                return (
                  <span
                    className={`inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full border text-[18px] font-bold ${statusMeta.className}`}
                  >
                    <StatusIcon className="w-5 h-5 shrink-0" />
                    <span>
                      {featuredDose.status === 'missed'
                        ? 'Missed — Please Take Soon'
                        : 'Next Medicine to Take'}
                    </span>
                  </span>
                );
              })()}

              <h3 className="text-[26px] sm:text-[30px] font-bold text-[#0B1D2B]">
                {featuredDose.medicationName}
              </h3>

              <div className="flex flex-wrap items-center gap-x-5 gap-y-2 text-[19px] font-semibold text-[#1E293B]">
                <span className="inline-flex items-center gap-2">
                  <Pill className="w-5 h-5 text-[#006269]" />
                  {featuredDose.dosage}
                </span>
                <span className="inline-flex items-center gap-2">
                  <Clock className="w-5 h-5 text-[#006269]" />
                  {formatTime12h(featuredDose.scheduledTime)}
                </span>
                <span>• {formatFoodInstruction(featuredDose.instructions)}</span>
              </div>
            </div>

            <button
              type="button"
              disabled={updatingDoseId === featuredDose.id}
              onClick={() => handleTakeDose(featuredDose.id, featuredDose.medicationName)}
              className="min-h-[58px] px-8 py-3.5 rounded-xl bg-[#006269] hover:bg-[#004f54] disabled:opacity-60 text-white text-[20px] font-bold shadow-sm flex items-center justify-center gap-2.5 transition-colors shrink-0"
            >
              <CheckCircle2 className="w-6 h-6 shrink-0" />
              <span>
                {updatingDoseId === featuredDose.id ? 'Saving...' : 'Mark as Taken'}
              </span>
            </button>
          </div>
        ) : totalDosesCount > 0 ? (
          <div className="rounded-2xl bg-[#E8F5EE] border-2 border-[#A7DFC2] p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="flex items-center gap-3.5">
              <CheckCircle2 className="w-9 h-9 text-[#0F5132] shrink-0" />
              <div>
                <h3 className="text-[22px] sm:text-[24px] font-bold text-[#0F5132]">
                  All medicines for today are taken!
                </h3>
                <p className="text-[18px] text-[#0F5132]/90">
                  Great job keeping up with your daily schedule.
                </p>
              </div>
            </div>
          </div>
        ) : (
          <div className="rounded-2xl bg-[#EAF3FF] border border-[#B8D4F5] p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <p className="text-[19px] font-semibold text-[#0B1D2B]">
              You do not have any medicines listed for today yet.
            </p>
            <button
              type="button"
              onClick={() => navigate('/medications')}
              className="min-h-[52px] px-6 rounded-xl bg-[#006269] hover:bg-[#004f54] text-white text-[18px] font-bold shrink-0"
            >
              Open Medicines
            </button>
          </div>
        )}

        {/* Other Medicines Today (Without Repeating the Highlighted Dose) */}
        {otherDoses.length > 0 && (
          <div className="space-y-3">
            <h3 className="text-[20px] font-bold text-[#0B1D2B]">
              {featuredDose ? 'Other Medicines Today' : 'Completed Medicines Today'}
            </h3>
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              {otherDoses.map((dose) => {
                const statusMeta = getDoseStatusMeta(dose.status);
                const StatusIcon = statusMeta.Icon;
                const isTaken = dose.status === 'taken';

                return (
                  <div
                    key={dose.id}
                    className={`rounded-xl border p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 ${
                      isTaken ? 'bg-[#F8FAFC] border-[#CBD9E2]' : 'bg-white border-[#94A3B8]'
                    }`}
                  >
                    <div className="space-y-1.5">
                      <div className="flex flex-wrap items-center gap-2.5">
                        <span className="text-[20px] font-bold text-[#0B1D2B]">
                          {dose.medicationName}
                        </span>
                        <span
                          className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full border text-[16px] sm:text-[18px] font-bold ${statusMeta.className}`}
                        >
                          <StatusIcon className="w-5 h-5 shrink-0" />
                          <span>{statusMeta.label}</span>
                        </span>
                      </div>

                      <p className="text-[18px] text-[#334155]">
                        {dose.dosage} • {formatTime12h(dose.scheduledTime)} •{' '}
                        {formatFoodInstruction(dose.instructions)}
                      </p>
                    </div>

                    {!isTaken && (
                      <button
                        type="button"
                        disabled={updatingDoseId === dose.id}
                        onClick={() => handleTakeDose(dose.id, dose.medicationName)}
                        className="min-h-[50px] px-5 rounded-xl bg-[#006269] hover:bg-[#004f54] disabled:opacity-60 text-white text-[18px] font-bold flex items-center justify-center gap-2 shrink-0"
                      >
                        <CheckCircle2 className="w-5 h-5 shrink-0" />
                        <span>{updatingDoseId === dose.id ? 'Saving...' : 'Mark as Taken'}</span>
                      </button>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </section>

      {/* =================================================================== */}
      {/* 3. DAILY HEALTH CHECK-IN: "How are you feeling today?"              */}
      {/* =================================================================== */}
      <section
        aria-labelledby="checkin-heading"
        className="bg-white rounded-2xl border border-[#CBD9E2] shadow-sm p-6 sm:p-8 space-y-5"
      >
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h2 id="checkin-heading" className="text-[26px] sm:text-[28px] font-bold text-[#0B1D2B]">
              How are you feeling today?
            </h2>
            <p className="text-[18px] text-[#334155] mt-1">
              {todayCheckIn
                ? `Saved today at ${formatReadableTime(todayCheckIn.timestamp) || 'today'}. Tap any button to update.`
                : 'Tap one big button below to let your caregiver know.'}
            </p>
          </div>

          <Link
            to="/check-in"
            className="min-h-[48px] px-5 rounded-xl bg-[#EAF3FF] hover:bg-[#DCEBFF] text-[#006269] text-[18px] font-bold flex items-center justify-center gap-1.5 shrink-0"
          >
            <span>Add Full Details</span>
            <ChevronRight className="w-5 h-5" />
          </Link>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {/* Feeling Good */}
          <button
            type="button"
            disabled={savingFeeling !== null}
            onClick={() => handleFeelingCheckIn('good')}
            aria-pressed={currentFeeling === 'good'}
            className={`min-h-[82px] p-5 rounded-2xl border-2 text-[20px] font-bold flex items-center justify-center gap-3 transition-all ${
              currentFeeling === 'good'
                ? 'bg-[#E8F5EE] border-[#126545] text-[#0F5132] ring-2 ring-[#126545]/25'
                : 'bg-[#F8FBFF] hover:bg-[#E8F5EE]/60 border-[#CBD9E2] text-[#0B1D2B]'
            }`}
          >
            <Smile className="w-8 h-8 text-[#126545] shrink-0" />
            <span>{savingFeeling === 'good' ? 'Saving...' : 'Feeling Good'}</span>
          </button>

          {/* Not Feeling Well */}
          <button
            type="button"
            disabled={savingFeeling !== null}
            onClick={() => handleFeelingCheckIn('unwell')}
            aria-pressed={currentFeeling === 'unwell'}
            className={`min-h-[82px] p-5 rounded-2xl border-2 text-[20px] font-bold flex items-center justify-center gap-3 transition-all ${
              currentFeeling === 'unwell'
                ? 'bg-[#FFF2D9] border-[#B87A28] text-[#92400E] ring-2 ring-[#B87A28]/25'
                : 'bg-[#F8FBFF] hover:bg-[#FFF2D9]/60 border-[#CBD9E2] text-[#0B1D2B]'
            }`}
          >
            <Meh className="w-8 h-8 text-[#B87A28] shrink-0" />
            <span>{savingFeeling === 'unwell' ? 'Saving...' : 'Not Feeling Well'}</span>
          </button>

          {/* Need Help */}
          <button
            type="button"
            disabled={savingFeeling !== null}
            onClick={() => handleFeelingCheckIn('help')}
            aria-pressed={currentFeeling === 'help'}
            className={`min-h-[82px] p-5 rounded-2xl border-2 text-[20px] font-bold flex items-center justify-center gap-3 transition-all ${
              currentFeeling === 'help'
                ? 'bg-[#FCE8E8] border-[#C53030] text-[#991B1B] ring-2 ring-[#C53030]/25'
                : 'bg-[#F8FBFF] hover:bg-[#FCE8E8]/60 border-[#CBD9E2] text-[#0B1D2B]'
            }`}
          >
            <LifeBuoy className="w-8 h-8 text-[#C53030] shrink-0" />
            <span>{savingFeeling === 'help' ? 'Saving...' : 'Need Help'}</span>
          </button>
        </div>

        {/* Immediate Support Options when Need Help or Not Feeling Well is chosen */}
        {currentFeeling === 'help' && (
          <div className="rounded-2xl bg-[#FCE8E8] border-2 border-[#F5B8B8] p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
            <div className="flex items-start gap-3">
              <Frown className="w-7 h-7 text-[#991B1B] shrink-0 mt-0.5" />
              <div>
                <p className="text-[20px] font-bold text-[#991B1B]">
                  Help is right here when you need it
                </p>
                <p className="text-[18px] text-[#7F1D1D]">
                  Call your caregiver or ask Aura right away if something feels wrong.
                </p>
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <button
                type="button"
                onClick={() => navigate('/emergency')}
                className="min-h-[52px] px-5 rounded-xl bg-[#991B1B] hover:bg-[#7F1D1D] text-white text-[18px] font-bold flex items-center gap-2"
              >
                <Phone className="w-5 h-5" />
                <span>Contact Caregiver</span>
              </button>
              <button
                type="button"
                onClick={() => navigate('/aura')}
                className="min-h-[52px] px-5 rounded-xl bg-white hover:bg-slate-50 border border-[#991B1B]/30 text-[#0B1D2B] text-[18px] font-bold flex items-center gap-2"
              >
                <Bot className="w-5 h-5 text-[#006269]" />
                <span>Ask Aura for Help</span>
              </button>
            </div>
          </div>
        )}
      </section>

      {/* =================================================================== */}
      {/* 4. QUICK ACTIONS: Only 4 Large Accessible Actions                   */}
      {/* =================================================================== */}
      <section aria-labelledby="quick-actions-heading" className="space-y-4">
        <h2 id="quick-actions-heading" className="text-[26px] sm:text-[28px] font-bold text-[#0B1D2B]">
          Quick Actions
        </h2>

        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
          <button
            type="button"
            onClick={() => navigate('/body-map')}
            className="min-h-[136px] p-6 rounded-2xl bg-[#EAF3FF] hover:bg-[#DCEBFF] border-2 border-[#B8D4F5] flex flex-col items-center justify-center text-center gap-3 shadow-xs transition-colors"
          >
            <div className="w-14 h-14 rounded-2xl bg-white flex items-center justify-center shadow-xs">
              <Activity className="w-8 h-8 text-[#006269]" />
            </div>
            <span className="text-[20px] font-bold text-[#0B1D2B]">Report Pain</span>
            <span className="text-[18px] text-[#334155]">Tap where it hurts</span>
          </button>

          <button
            type="button"
            onClick={() => navigate('/emergency')}
            className="min-h-[136px] p-6 rounded-2xl bg-[#EAF3FF] hover:bg-[#DCEBFF] border-2 border-[#B8D4F5] flex flex-col items-center justify-center text-center gap-3 shadow-xs transition-colors"
          >
            <div className="w-14 h-14 rounded-2xl bg-white flex items-center justify-center shadow-xs">
              <Phone className="w-8 h-8 text-[#C53030]" />
            </div>
            <span className="text-[20px] font-bold text-[#0B1D2B]">Contact Caregiver</span>
            <span className="text-[18px] text-[#334155]">{primaryCaregiver.name}</span>
          </button>

          <button
            type="button"
            onClick={() => navigate('/appointments')}
            className="min-h-[136px] p-6 rounded-2xl bg-[#EAF3FF] hover:bg-[#DCEBFF] border-2 border-[#B8D4F5] flex flex-col items-center justify-center text-center gap-3 shadow-xs transition-colors"
          >
            <div className="w-14 h-14 rounded-2xl bg-white flex items-center justify-center shadow-xs">
              <Calendar className="w-8 h-8 text-[#006269]" />
            </div>
            <span className="text-[20px] font-bold text-[#0B1D2B]">Doctor Appointment</span>
            <span className="text-[18px] text-[#334155]">View or book visit</span>
          </button>

          <button
            type="button"
            onClick={() => navigate('/aura')}
            className="min-h-[136px] p-6 rounded-2xl bg-[#EAF3FF] hover:bg-[#DCEBFF] border-2 border-[#B8D4F5] flex flex-col items-center justify-center text-center gap-3 shadow-xs transition-colors"
          >
            <div className="w-14 h-14 rounded-2xl bg-white flex items-center justify-center shadow-xs">
              <Bot className="w-8 h-8 text-[#006269]" />
            </div>
            <span className="text-[20px] font-bold text-[#0B1D2B]">Ask Aura for Help</span>
            <span className="text-[18px] text-[#334155]">Talk or type easily</span>
          </button>
        </div>
      </section>

      {/* =================================================================== */}
      {/* 5 & 6. NEXT APPOINTMENT + YOUR RECENT PAIN REPORTS (Latest 2)       */}
      {/* =================================================================== */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6 items-stretch">
        {/* Appointments Card */}
        <section
          aria-labelledby="appointment-heading"
          className="bg-white rounded-2xl border border-[#CBD9E2] shadow-sm p-6 sm:p-7 flex flex-col justify-between gap-5"
        >
          <div className="space-y-4">
            <div className="flex items-center gap-3 pb-3 border-b border-slate-200">
              <div className="w-11 h-11 rounded-xl bg-[#EAF3FF] flex items-center justify-center shrink-0">
                <Stethoscope className="w-6 h-6 text-[#006269]" />
              </div>
              <h2 id="appointment-heading" className="text-[26px] font-bold text-[#0B1D2B]">
                Next Doctor Appointment
              </h2>
            </div>

            {upcomingAppointment ? (
              <div className="bg-[#EAF3FF] border border-[#B8D4F5] rounded-2xl p-5 sm:p-6 space-y-3">
                <h3 className="text-[24px] font-bold text-[#0B1D2B]">
                  {upcomingAppointment.doctorName}
                </h3>
                <div className="space-y-2 text-[18px] sm:text-[19px] text-[#1E293B]">
                  <p className="flex items-center gap-2.5 font-semibold">
                    <Calendar className="w-5 h-5 text-[#006269] shrink-0" />
                    <span>{formatReadableDate(upcomingAppointment.dateTime, true)}</span>
                  </p>
                  <p className="flex items-center gap-2.5 font-semibold">
                    <Clock className="w-5 h-5 text-[#006269] shrink-0" />
                    <span>{formatReadableTime(upcomingAppointment.dateTime) || 'Scheduled time'}</span>
                  </p>
                  <p className="flex items-center gap-2.5 font-medium">
                    <MapPin className="w-5 h-5 text-[#006269] shrink-0" />
                    <span>{upcomingAppointment.clinicHospital}</span>
                  </p>
                </div>
              </div>
            ) : (
              <div className="bg-[#F8FBFF] border border-[#CBD9E2] rounded-2xl p-6">
                <p className="text-[19px] font-medium text-[#334155]">
                  You have no upcoming doctor appointments right now.
                </p>
              </div>
            )}
          </div>

          <button
            type="button"
            onClick={() => navigate('/appointments')}
            className="min-h-[54px] w-full px-6 rounded-xl bg-[#006269] hover:bg-[#004f54] text-white text-[19px] font-bold flex items-center justify-center gap-2 transition-colors"
          >
            <Calendar className="w-5 h-5 shrink-0" />
            <span>{upcomingAppointment ? 'View Appointment' : 'Schedule Appointment'}</span>
          </button>
        </section>

        {/* Your Recent Pain Reports (Latest 2) */}
        <section
          aria-labelledby="pain-reports-heading"
          className="bg-white rounded-2xl border border-[#CBD9E2] shadow-sm p-6 sm:p-7 flex flex-col justify-between gap-5"
        >
          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-200">
              <div className="flex items-center gap-3">
                <div className="w-11 h-11 rounded-xl bg-[#EAF3FF] flex items-center justify-center shrink-0">
                  <Activity className="w-6 h-6 text-[#006269]" />
                </div>
                <h2 id="pain-reports-heading" className="text-[26px] font-bold text-[#0B1D2B]">
                  Your Recent Pain Reports
                </h2>
              </div>

              <Link
                to="/body-map"
                className="min-h-[48px] px-3 rounded-xl text-[#006269] hover:bg-[#EAF3FF] text-[18px] font-bold flex items-center gap-1"
              >
                <span>Body Map</span>
                <ChevronRight className="w-5 h-5" />
              </Link>
            </div>

            {recentPainReports.length === 0 ? (
              <div className="bg-[#F8FBFF] border border-[#CBD9E2] rounded-2xl p-6">
                <p className="text-[19px] font-medium text-[#334155]">
                  No recent pain reports recorded.
                </p>
              </div>
            ) : (
              <div className="space-y-3">
                {recentPainReports.map((report) => {
                  const severity = getPainSeverityMeta(report.painScore);
                  const SeverityIcon =
                    report.painScore >= 7 ? AlertTriangle : report.painScore >= 4 ? Activity : Smile;

                  return (
                    <button
                      key={report.id}
                      type="button"
                      onClick={() => navigate(`/body-map?region=${encodeURIComponent(report.regionId)}`)}
                      className="w-full text-left p-5 rounded-2xl bg-[#F8FBFF] hover:bg-[#EAF3FF] border border-[#CBD9E2] flex flex-col sm:flex-row sm:items-center justify-between gap-3 transition-colors"
                    >
                      <div className="space-y-1">
                        <h3 className="text-[20px] font-bold text-[#0B1D2B]">
                          {report.regionName}
                        </h3>
                        <p className="text-[18px] text-[#334155]">
                          Reported on {formatReadableDate(report.loggedAt)}
                        </p>
                      </div>

                      <div className="flex items-center gap-3 shrink-0">
                        <span
                          className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-xl border text-[18px] font-bold ${severity.badgeClass}`}
                        >
                          <SeverityIcon className="w-5 h-5 shrink-0" />
                          <span>
                            {report.painScore}/10 • {severity.level}
                          </span>
                        </span>
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          <div className="flex flex-col sm:flex-row gap-3">
            <button
              type="button"
              onClick={() => navigate('/body-map?new=1')}
              className="min-h-[54px] flex-1 px-6 rounded-xl bg-[#006269] hover:bg-[#004f54] text-white text-[19px] font-bold flex items-center justify-center gap-2 transition-colors"
            >
              <Plus className="w-6 h-6 shrink-0" />
              <span>Report New Pain</span>
            </button>
            <button
              type="button"
              onClick={() => navigate('/body-map')}
              className="min-h-[54px] px-6 rounded-xl bg-[#EAF3FF] hover:bg-[#DCEBFF] border-2 border-[#B8D4F5] text-[#006269] text-[18px] font-bold flex items-center justify-center gap-1.5 transition-colors"
            >
              <span>Open Body Map</span>
              <ChevronRight className="w-5 h-5" />
            </button>
          </div>
        </section>
      </div>
    </div>
  );
};
