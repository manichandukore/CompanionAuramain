import React, { useState, useEffect } from 'react';
import { useAppStore } from '../../store';
import { useAuraStore } from '../../store/auraStore';
import { medicationService } from '../../services/medication.service';
import { auraBridge } from '../../services/auraBridge.service';
import { Medication, MedicationDose } from '../../types';
import {
  Pill,
  Plus,
  Check,
  X,
  AlertTriangle,
  Clock,
  Calendar,
  Package,
  Edit2,
  Trash2,
  CheckCircle2,
  BellRing,
  Bot,
  Volume2,
} from 'lucide-react';

export const MedicationsPage: React.FC = () => {
  const { addToast } = useAppStore();

  const [medications, setMedications] = useState<Medication[]>([]);
  const [doses, setDoses] = useState<MedicationDose[]>([]);
  const [loading, setLoading] = useState<boolean>(true);

  // Modal states
  const [isModalOpen, setIsModalOpen] = useState<boolean>(false);
  const [editingMedId, setEditingMedId] = useState<string | null>(null);

  // Add/Edit Form fields
  const [name, setName] = useState('');
  const [dosage, setDosage] = useState('');
  const [frequency, setFrequency] = useState<Medication['frequency']>('once_daily');
  const [instructions, setInstructions] = useState<Medication['instructions']>('with_meal');
  const [purpose, setPurpose] = useState('');
  const [prescribedBy, setPrescribedBy] = useState('Dr. Example');
  const [scheduledTimes, setScheduledTimes] = useState<string>('09:00');
  const [currentStock, setCurrentStock] = useState<number>(30);
  const [refillThreshold, setRefillThreshold] = useState<number>(7);

  const loadData = async () => {
    try {
      const [meds, ds] = await Promise.all([
        medicationService.getMedications(),
        medicationService.getTodayDoses(),
      ]);
      setMedications(meds);
      setDoses(ds);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
    const unsub = auraBridge.subscribeToDataChanges((ev) => {
      if (ev.entityType === 'medication' || ev.entityType === 'dose' || ev.entityType === 'health_record') {
        void loadData();
      }
    });
    return () => unsub();
  }, []);

  const openAddModal = () => {
    setEditingMedId(null);
    setName('');
    setDosage('');
    setFrequency('once_daily');
    setInstructions('with_meal');
    setPurpose('');
    setPrescribedBy('Dr. Example');
    setScheduledTimes('09:00');
    setCurrentStock(30);
    setRefillThreshold(7);
    setIsModalOpen(true);
  };

  const openEditModal = (med: Medication) => {
    setEditingMedId(med.id);
    setName(med.name);
    setDosage(med.dosage);
    setFrequency(med.frequency);
    setInstructions(med.instructions);
    setPurpose(med.purpose);
    setPrescribedBy(med.prescribedBy);
    setScheduledTimes(med.scheduledTimes.join(', '));
    setCurrentStock(med.currentStock);
    setRefillThreshold(med.refillThreshold);
    setIsModalOpen(true);
  };

  const handleSaveMedication = async (e: React.FormEvent) => {
    e.preventDefault();
    const times = scheduledTimes.split(',').map((t) => t.trim());

    try {
      if (editingMedId) {
        const updated = await medicationService.updateMedication(editingMedId, {
          name,
          dosage,
          frequency,
          instructions,
          purpose,
          prescribedBy,
          scheduledTimes: times,
          currentStock,
          refillThreshold,
        });
        setMedications((prev) => prev.map((m) => (m.id === editingMedId ? updated : m)));
        addToast({
          type: 'success',
          title: 'Medication Updated',
          message: `${name} details saved.`,
        });
      } else {
        const created = await medicationService.addMedication({
          name,
          dosage,
          form: 'tablet',
          frequency,
          instructions,
          purpose,
          prescribedBy,
          startDate: new Date().toISOString().split('T')[0],
          scheduledTimes: times,
          currentStock,
          refillThreshold,
        });
        setMedications((prev) => [...prev, created]);
        addToast({
          type: 'success',
          title: 'Medication Added',
          message: `${name} added to schedule.`,
        });
      }
      setIsModalOpen(false);
      // Reload doses
      const ds = await medicationService.getTodayDoses();
      setDoses(ds);
    } catch {
      addToast({
        type: 'error',
        title: 'Error',
        message: 'Could not save medication.',
      });
    }
  };

  const handleDeleteMedication = async (id: string, medName: string) => {
    try {
      await medicationService.deleteMedication(id);
      setMedications((prev) => prev.filter((m) => m.id !== id));
      setDoses((prev) => prev.filter((d) => d.medicationId !== id));
      addToast({
        type: 'info',
        title: 'Medication Removed',
        message: `${medName} deleted from current regimen.`,
      });
    } catch {
      addToast({
        type: 'error',
        title: 'Error',
        message: 'Could not remove medication.',
      });
    }
  };

  const handleMarkDose = async (doseId: string, status: 'taken' | 'missed') => {
    try {
      const updated = await medicationService.markDoseStatus(doseId, status);
      setDoses((prev) => prev.map((d) => (d.id === doseId ? updated : d)));
      // Refresh stock in local state
      const refreshedMeds = await medicationService.getMedications();
      setMedications(refreshedMeds);
      addToast({
        type: status === 'taken' ? 'success' : 'warning',
        title: status === 'taken' ? 'Dose Marked Taken' : 'Dose Marked Missed',
        message: `${updated.medicationName} recorded for today.`,
      });
    } catch {
      addToast({
        type: 'error',
        title: 'Error',
        message: 'Could not update dose status.',
      });
    }
  };

  const lowStockMeds = medications.filter((m) => m.currentStock <= m.refillThreshold);
  const takenDosesCount = doses.filter((d) => d.status === 'taken').length;
  const adherence = doses.length ? Math.round((takenDosesCount / doses.length) * 100) : 94;

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="w-full max-w-[1520px] mx-auto pb-10 space-y-6">
      {/* Header Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white p-6 rounded-2xl border-2 border-[#006269]/35 hover:border-[#006269] shadow-md transition-all">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs font-bold uppercase tracking-wider text-primary">Prescription Management</span>
            <span className="w-1.5 h-1.5 rounded-full bg-outline-variant" />
            <span className="text-xs text-secondary">Caregiver Monitored</span>
          </div>
          <h1 className="text-2xl font-bold text-on-surface mt-1">Smart Medication Management</h1>
          <p className="text-sm text-secondary mt-0.5">
            Track daily doses, confirm taken medication, monitor refill stocks, and stay synchronized with Dr. Example.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3 shrink-0">
          <button
            type="button"
            onClick={() => void useAuraStore.getState().askAuraNextMedicine()}
            className="min-h-[48px] px-5 rounded-xl bg-[#EBF2FA] hover:bg-[#DCE8F6] text-[#285F9C] border border-[#285F9C]/30 font-bold text-sm flex items-center gap-2 shadow-xs transition-colors"
          >
            <Bot className="w-5 h-5" />
            <span>Ask Aura – What&apos;s My Next Medicine?</span>
            <Volume2 className="w-4 h-4 opacity-80" />
          </button>

          <button
            type="button"
            onClick={openAddModal}
            className="min-h-[48px] px-5 rounded-xl bg-primary hover:bg-primary-container text-white font-bold text-sm flex items-center gap-2 shadow-xs transition-colors"
          >
            <Plus className="w-4 h-4" />
            <span>Add New Prescription</span>
          </button>
        </div>
      </div>

      {/* Refill Alerts Banner */}
      {lowStockMeds.length > 0 && (
        <div className="bg-[#FFF8ED] border-2 border-[#B87A28]/40 shadow-xs rounded-2xl p-4 flex items-start gap-3 text-[#B87A28]">
          <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5" />
          <div className="flex-1 text-xs sm:text-sm">
            <span className="font-bold">Low Stock Alert:</span> {lowStockMeds.map((m) => `${m.name} (${m.currentStock} doses remaining)`).join(', ')}.
            Caregiver Caregiver Example has been notified for pharmacy pickup.
          </div>
          <button
            type="button"
            onClick={() =>
              addToast({
                type: 'success',
                title: 'Refill Request Dispatched',
                message: 'Sent refill order alert to local chemist and caregiver Caregiver.',
              })
            }
            className="h-8 px-3 rounded-lg bg-[#B87A28] text-white text-xs font-bold shrink-0 hover:opacity-90"
          >
            Order Refill
          </button>
        </div>
      )}

      {/* 2-Column: Today's Schedule Timeline (7 cols) + Prescribed Medicines Registry (5 cols) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Today's Schedule Timeline */}
        <div className="lg:col-span-7 bg-white p-6 rounded-2xl border-2 border-[#006269]/35 hover:border-[#006269] shadow-md transition-all space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-slate-100">
            <div className="flex items-center gap-2">
              <Clock className="w-5 h-5 text-primary" />
              <h2 className="font-bold text-base text-on-surface">Today's Dose Timeline</h2>
            </div>
            <div className="flex items-center gap-2 text-xs">
              <span className="font-bold text-tertiary">{adherence}% Adherence</span>
              <span className="text-secondary">({takenDosesCount}/{doses.length} recorded)</span>
            </div>
          </div>

          <div className="space-y-3">
            {doses.map((dose) => {
              const isTaken = dose.status === 'taken';
              const isMissed = dose.status === 'missed';
              const isSnoozed = dose.status === 'snoozed';

              return (
                <div
                  key={dose.id}
                  className={`p-4 rounded-xl border flex flex-col sm:flex-row sm:items-center justify-between gap-3 transition-all ${
                    isTaken
                      ? 'bg-surface-container-low/60 border-outline-variant/20'
                      : isMissed
                      ? 'bg-[#FCEEEE]/50 border-error/20'
                      : 'bg-white border-outline-variant/40 shadow-xs'
                  }`}
                >
                  <div className="flex items-start gap-3">
                    <div
                      className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ${
                        isTaken
                          ? 'bg-[#EBF4EF] text-[#3B8664]'
                          : isMissed
                          ? 'bg-error-container text-error'
                          : 'bg-surface-container text-primary'
                      }`}
                    >
                      <Pill className="w-5 h-5" />
                    </div>

                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-sm text-on-surface">{dose.medicationName}</span>
                        <span className="text-xs px-2 py-0.5 rounded-full bg-slate-100 text-secondary font-semibold">
                          {dose.scheduledTime}
                        </span>
                      </div>
                      <p className="text-xs text-secondary mt-0.5">
                        {dose.dosage} • {dose.instructions.replace('_', ' ')}
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-2 shrink-0">
                    {isTaken ? (
                      <span className="px-3 py-1 rounded-full bg-[#EBF4EF] text-[#3B8664] text-xs font-bold flex items-center gap-1">
                        <Check className="w-3.5 h-3.5" />
                        <span>Taken</span>
                      </span>
                    ) : isMissed ? (
                      <span className="px-3 py-1 rounded-full bg-[#FCEEEE] text-[#A83B3B] text-xs font-bold">
                        Missed
                      </span>
                    ) : (
                      <>
                        {isSnoozed && (
                          <span className="px-2.5 py-1 rounded-full bg-amber-100 text-amber-800 text-xs font-bold">
                            Snoozed
                          </span>
                        )}
                        <button
                          type="button"
                          onClick={() => handleMarkDose(dose.id, 'taken')}
                          className="h-9 px-3.5 rounded-lg bg-primary hover:bg-primary-container text-white text-xs font-bold flex items-center gap-1 transition-colors shadow-xs"
                        >
                          <Check className="w-3.5 h-3.5" />
                          <span>Mark Taken</span>
                        </button>
                        <button
                          type="button"
                          onClick={() => handleMarkDose(dose.id, 'missed')}
                          className="h-9 px-2.5 rounded-lg border border-outline-variant/40 hover:bg-slate-50 text-secondary text-xs font-semibold"
                        >
                          Skip
                        </button>
                      </>
                    )}
                  </div>
                </div>
              );
            })}
          </div>

          <div className="p-3 rounded-xl bg-surface border border-outline-variant/20 flex items-center gap-2 text-xs text-secondary">
            <BellRing className="w-4 h-4 text-primary shrink-0" />
            <span>Reminders are automatically sent to your phone and primary caregiver.</span>
          </div>
        </div>

        {/* Prescribed Regimens Registry & Stock Details */}
        <div className="lg:col-span-5 bg-white p-6 rounded-2xl border-2 border-[#006269]/35 hover:border-[#006269] shadow-md transition-all space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-slate-100">
            <div className="flex items-center gap-2">
              <Package className="w-5 h-5 text-primary" />
              <h2 className="font-bold text-base text-on-surface">Prescription Cabinet</h2>
            </div>
            <span className="text-xs text-secondary">{medications.length} active</span>
          </div>

          <div className="space-y-3">
            {medications.map((med) => (
              <div
                key={med.id}
                className="p-4 rounded-xl border border-outline-variant/30 bg-surface flex flex-col gap-2"
              >
                <div className="flex items-start justify-between">
                  <div>
                    <h3 className="font-bold text-sm text-on-surface">{med.name}</h3>
                    <p className="text-xs text-secondary mt-0.5">
                      {med.dosage} • {med.frequency.replace('_', ' ')}
                    </p>
                  </div>
                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => openEditModal(med)}
                      className="p-1.5 rounded-lg text-secondary hover:text-primary hover:bg-white transition-colors"
                      title="Edit prescription"
                    >
                      <Edit2 className="w-4 h-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDeleteMedication(med.id, med.name)}
                      className="p-1.5 rounded-lg text-secondary hover:text-error hover:bg-white transition-colors"
                      title="Delete prescription"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-2 text-xs text-secondary pt-2 border-t border-slate-200">
                  <div>
                    <span>Purpose:</span>
                    <strong className="text-on-surface block truncate">{med.purpose}</strong>
                  </div>
                  <div>
                    <span>Prescribed By:</span>
                    <strong className="text-on-surface block truncate">{med.prescribedBy}</strong>
                  </div>
                  <div>
                    <span>Stock Left:</span>
                    <strong
                      className={`block ${
                        med.currentStock <= med.refillThreshold ? 'text-error font-bold' : 'text-on-surface'
                      }`}
                    >
                      {med.currentStock} tablets
                    </strong>
                  </div>
                  <div>
                    <span>Timings:</span>
                    <strong className="text-on-surface block">{med.scheduledTimes.join(', ')}</strong>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Modal for Add / Edit Medication */}
      {isModalOpen && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-xs"
        >
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 sm:p-8 border border-outline-variant/30 shadow-2xl space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <h2 className="text-lg font-bold text-on-surface">
                {editingMedId ? 'Edit Prescription' : 'Add New Prescription'}
              </h2>
              <button
                type="button"
                onClick={() => setIsModalOpen(false)}
                className="p-1 rounded-lg text-secondary hover:bg-slate-100"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSaveMedication} className="space-y-3">
              <div>
                <label className="block text-xs font-bold text-on-surface mb-1">Medication Name &amp; Strength</label>
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Telmisartan 40mg"
                  className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-on-surface mb-1">Dosage Form</label>
                  <input
                    type="text"
                    required
                    value={dosage}
                    onChange={(e) => setDosage(e.target.value)}
                    placeholder="e.g. 1 tablet"
                    className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-on-surface mb-1">Frequency</label>
                  <select
                    value={frequency}
                    onChange={(e) => setFrequency(e.target.value as any)}
                    className="w-full h-10 px-2 rounded-lg bg-surface border border-outline-variant/40 text-xs font-semibold"
                  >
                    <option value="once_daily">Once Daily</option>
                    <option value="twice_daily">Twice Daily</option>
                    <option value="thrice_daily">Thrice Daily</option>
                    <option value="as_needed">As Needed (SOS)</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-on-surface mb-1">Meal Instruction</label>
                  <select
                    value={instructions}
                    onChange={(e) => setInstructions(e.target.value as any)}
                    className="w-full h-10 px-2 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                  >
                    <option value="with_meal">With Meal</option>
                    <option value="before_meal">Before Meal</option>
                    <option value="after_meal">After Meal</option>
                    <option value="empty_stomach">Empty Stomach</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-bold text-on-surface mb-1">Scheduled Times (HH:MM)</label>
                  <input
                    type="text"
                    required
                    value={scheduledTimes}
                    onChange={(e) => setScheduledTimes(e.target.value)}
                    placeholder="e.g. 09:00, 21:00"
                    className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-on-surface mb-1">Medical Purpose</label>
                <input
                  type="text"
                  required
                  value={purpose}
                  onChange={(e) => setPurpose(e.target.value)}
                  placeholder="e.g. Blood pressure maintenance"
                  className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-on-surface mb-1">Current Stock (Pills)</label>
                  <input
                    type="number"
                    value={currentStock}
                    onChange={(e) => setCurrentStock(Number(e.target.value))}
                    className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-on-surface mb-1">Refill Threshold</label>
                  <input
                    type="number"
                    value={refillThreshold}
                    onChange={(e) => setRefillThreshold(Number(e.target.value))}
                    className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                  />
                </div>
              </div>

              <div className="pt-3 flex items-center justify-end gap-2 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setIsModalOpen(false)}
                  className="px-4 py-2 rounded-lg bg-slate-100 text-xs font-semibold text-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 rounded-lg bg-primary text-white text-xs font-bold hover:bg-primary-container"
                >
                  {editingMedId ? 'Save Changes' : 'Add Medication'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

