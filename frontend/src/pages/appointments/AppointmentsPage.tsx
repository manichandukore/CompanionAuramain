import React, { useState, useEffect } from 'react';
import { useAppStore } from '../../store';
import { appointmentService } from '../../services/appointment.service';
import { Appointment } from '../../types';
import {
  Calendar,
  Plus,
  Clock,
  MapPin,
  User,
  CheckCircle2,
  AlertCircle,
  Edit2,
  Trash2,
  X,
  Video,
  Home,
  Check,
} from 'lucide-react';

export const AppointmentsPage: React.FC = () => {
  const { addToast } = useAppStore();

  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState<'upcoming' | 'completed'>('upcoming');

  // Modal states
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingAptId, setEditingAptId] = useState<string | null>(null);

  // Form states
  const [doctorName, setDoctorName] = useState('');
  const [specialty, setSpecialty] = useState('');
  const [clinicHospital, setClinicHospital] = useState('');
  const [dateTime, setDateTime] = useState('');
  const [type, setType] = useState<Appointment['type']>('in_person');
  const [purpose, setPurpose] = useState('');
  const [followUpReminder, setFollowUpReminder] = useState(true);
  const [notes, setNotes] = useState('');

  const loadAppointments = async () => {
    try {
      const data = await appointmentService.getAppointments();
      setAppointments(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAppointments();
  }, []);

  const openAddModal = () => {
    setEditingAptId(null);
    setDoctorName('Dr. Example');
    setSpecialty('Senior Geriatrician & Cardiologist');
    setClinicHospital('Max Super Speciality Hospital, Saket');
    const futureDate = new Date(Date.now() + 5 * 86400000);
    setDateTime(futureDate.toISOString().slice(0, 16));
    setType('in_person');
    setPurpose('Follow-up blood pressure & medication titration check');
    setFollowUpReminder(true);
    setNotes('Carry past 30 days blood pressure & fasting blood sugar diary.');
    setIsModalOpen(true);
  };

  const openEditModal = (apt: Appointment) => {
    setEditingAptId(apt.id);
    setDoctorName(apt.doctorName);
    setSpecialty(apt.specialty);
    setClinicHospital(apt.clinicHospital);
    setDateTime(new Date(apt.dateTime).toISOString().slice(0, 16));
    setType(apt.type);
    setPurpose(apt.purpose);
    setFollowUpReminder(apt.followUpReminder);
    setNotes(apt.notes || '');
    setIsModalOpen(true);
  };

  const handleSaveAppointment = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      if (editingAptId) {
        const updated = await appointmentService.updateAppointment(editingAptId, {
          doctorName,
          specialty,
          clinicHospital,
          dateTime: new Date(dateTime).toISOString(),
          type,
          purpose,
          followUpReminder,
          notes,
        });
        setAppointments((prev) => prev.map((a) => (a.id === editingAptId ? updated : a)));
        addToast({
          type: 'success',
          title: 'Appointment Updated',
          message: `Consultation with ${doctorName} updated.`,
        });
      } else {
        const created = await appointmentService.addAppointment({
          doctorName,
          specialty,
          clinicHospital,
          dateTime: new Date(dateTime).toISOString(),
          type,
          status: 'upcoming',
          purpose,
          followUpReminder,
          notes,
        });
        setAppointments((prev) => [created, ...prev]);
        addToast({
          type: 'success',
          title: 'Appointment Scheduled',
          message: `Booking with ${doctorName} added to calendar.`,
        });
      }
      setIsModalOpen(false);
    } catch {
      addToast({
        type: 'error',
        title: 'Error',
        message: 'Could not save appointment.',
      });
    }
  };

  const handleDeleteAppointment = async (id: string, doc: string) => {
    if (!window.confirm(`Delete consultation with ${doc}?`)) return;
    try {
      await appointmentService.deleteAppointment(id);
      setAppointments((prev) => prev.filter((a) => a.id !== id));
      addToast({
        type: 'info',
        title: 'Appointment Removed',
        message: 'Deleted from schedule.',
      });
    } catch {
      addToast({
        type: 'error',
        title: 'Error',
        message: 'Could not remove appointment.',
      });
    }
  };

  const handleMarkCompleted = async (apt: Appointment) => {
    try {
      const updated = await appointmentService.updateAppointment(apt.id, {
        status: 'completed',
      });
      setAppointments((prev) => prev.map((a) => (a.id === apt.id ? updated : a)));
      addToast({
        type: 'success',
        title: 'Marked Completed',
        message: `Visit with ${apt.doctorName} recorded in medical archive.`,
      });
    } catch {
      addToast({
        type: 'error',
        title: 'Error',
        message: 'Could not complete appointment.',
      });
    }
  };

  const filteredAppointments = appointments.filter((a) =>
    tab === 'upcoming' ? a.status === 'upcoming' : a.status === 'completed'
  );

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
            <span className="text-xs font-bold uppercase tracking-wider text-primary">Doctor Consultations</span>
            <span className="w-1.5 h-1.5 rounded-full bg-outline-variant" />
            <span className="text-xs text-secondary">Calendar & Reminders</span>
          </div>
          <h1 className="text-2xl font-bold text-on-surface mt-1">Appointment Reminder &amp; Planner</h1>
          <p className="text-sm text-secondary mt-0.5">
            Keep track of doctor consultations, physiotherapy sessions, eye checks, and hospital appointments.
          </p>
        </div>

        <button
          type="button"
          onClick={openAddModal}
          className="h-11 px-5 rounded-xl bg-primary hover:bg-primary-container text-white font-bold text-xs sm:text-sm flex items-center gap-2 shadow-xs transition-colors shrink-0"
        >
          <Plus className="w-4 h-4" />
          <span>Schedule Doctor Visit</span>
        </button>
      </div>

      {/* Tabs */}
      <div className="flex rounded-xl bg-slate-100 p-1 w-fit border border-slate-200 text-xs font-bold">
        <button
          type="button"
          onClick={() => setTab('upcoming')}
          className={`px-4 py-2 rounded-lg transition-all ${
            tab === 'upcoming' ? 'bg-white text-primary shadow-xs' : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          Upcoming Visits ({appointments.filter((a) => a.status === 'upcoming').length})
        </button>
        <button
          type="button"
          onClick={() => setTab('completed')}
          className={`px-4 py-2 rounded-lg transition-all ${
            tab === 'completed' ? 'bg-white text-primary shadow-xs' : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          Past Completed ({appointments.filter((a) => a.status === 'completed').length})
        </button>
      </div>

      {/* Appointments List */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {filteredAppointments.map((apt) => {
          const dateObj = new Date(apt.dateTime);
          const dateFormatted = dateObj.toLocaleDateString('en-US', {
            weekday: 'short',
            month: 'short',
            day: 'numeric',
            year: 'numeric',
          });
          const timeFormatted = dateObj.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

          return (
            <div
              key={apt.id}
              className="bg-white p-6 rounded-2xl border-2 border-[#006269]/35 hover:border-[#006269] shadow-md transition-all flex flex-col justify-between gap-4"
            >
              <div>
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-2">
                    {apt.type === 'teleconsult' ? (
                      <span className="p-2 rounded-lg bg-blue-50 text-blue-600">
                        <Video className="w-4 h-4" />
                      </span>
                    ) : apt.type === 'home_visit' ? (
                      <span className="p-2 rounded-lg bg-emerald-50 text-emerald-600">
                        <Home className="w-4 h-4" />
                      </span>
                    ) : (
                      <span className="p-2 rounded-lg bg-teal-50 text-primary">
                        <MapPin className="w-4 h-4" />
                      </span>
                    )}
                    <div>
                      <span className="text-xs font-bold uppercase tracking-wider text-secondary">
                        {apt.type.replace('_', ' ')}
                      </span>
                      <h2 className="text-lg font-bold text-on-surface">{apt.doctorName}</h2>
                    </div>
                  </div>

                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => openEditModal(apt)}
                      className="p-1.5 rounded-lg text-secondary hover:text-primary hover:bg-slate-50 transition-colors"
                      title="Edit"
                    >
                      <Edit2 className="w-4 h-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDeleteAppointment(apt.id, apt.doctorName)}
                      className="p-1.5 rounded-lg text-secondary hover:text-error hover:bg-slate-50 transition-colors"
                      title="Delete"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>

                <p className="text-xs text-primary font-semibold mt-1">{apt.specialty}</p>

                <div className="p-3 bg-surface rounded-xl border border-outline-variant/20 mt-3 space-y-1.5 text-xs text-secondary">
                  <div className="flex items-center gap-2 text-on-surface font-semibold">
                    <Calendar className="w-4 h-4 text-primary" />
                    <span>{dateFormatted} at {timeFormatted}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <MapPin className="w-4 h-4 text-outline" />
                    <span className="truncate">{apt.clinicHospital}</span>
                  </div>
                </div>

                <div className="mt-3 text-xs text-slate-700 leading-relaxed">
                  <strong>Purpose:</strong> {apt.purpose}
                </div>

                {apt.notes && (
                  <p className="mt-1.5 text-xs text-secondary italic">
                    Note: "{apt.notes}"
                  </p>
                )}
              </div>

              <div className="pt-3 border-t border-slate-100 flex items-center justify-between text-xs">
                {apt.status === 'upcoming' ? (
                  <>
                    <span className="text-tertiary font-semibold flex items-center gap-1">
                      <Clock className="w-3.5 h-3.5" />
                      <span>Reminder active for caregiver</span>
                    </span>
                    <button
                      type="button"
                      onClick={() => handleMarkCompleted(apt)}
                      className="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-800 font-semibold text-xs flex items-center gap-1 transition-colors"
                    >
                      <Check className="w-3.5 h-3.5" />
                      <span>Mark Visited</span>
                    </button>
                  </>
                ) : (
                  <span className="px-2.5 py-1 rounded-full bg-[#EBF4EF] text-[#3B8664] font-bold text-xs">
                    Consultation Completed
                  </span>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Modal for Add / Edit Appointment */}
      {isModalOpen && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-xs"
        >
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 sm:p-8 border border-outline-variant/30 shadow-2xl space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <h2 className="text-lg font-bold text-on-surface">
                {editingAptId ? 'Edit Doctor Consultation' : 'Schedule New Consultation'}
              </h2>
              <button
                type="button"
                onClick={() => setIsModalOpen(false)}
                className="p-1 rounded-lg text-secondary hover:bg-slate-100"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSaveAppointment} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-on-surface mb-1">Doctor Name</label>
                  <input
                    type="text"
                    required
                    value={doctorName}
                    onChange={(e) => setDoctorName(e.target.value)}
                    placeholder="e.g. Dr. Example"
                    className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-on-surface mb-1">Specialty</label>
                  <input
                    type="text"
                    required
                    value={specialty}
                    onChange={(e) => setSpecialty(e.target.value)}
                    placeholder="e.g. Cardiologist"
                    className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-on-surface mb-1">Hospital / Clinic Location</label>
                <input
                  type="text"
                  required
                  value={clinicHospital}
                  onChange={(e) => setClinicHospital(e.target.value)}
                  placeholder="e.g. Example Clinic"
                  className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-on-surface mb-1">Date &amp; Time</label>
                  <input
                    type="datetime-local"
                    required
                    value={dateTime}
                    onChange={(e) => setDateTime(e.target.value)}
                    className="w-full h-10 px-2 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-on-surface mb-1">Consultation Mode</label>
                  <select
                    value={type}
                    onChange={(e) => setType(e.target.value as any)}
                    className="w-full h-10 px-2 rounded-lg bg-surface border border-outline-variant/40 text-xs font-semibold"
                  >
                    <option value="in_person">In-Person Visit</option>
                    <option value="teleconsult">Video Teleconsult</option>
                    <option value="home_visit">Home Visit</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-on-surface mb-1">Visit Purpose / Chief Reason</label>
                <input
                  type="text"
                  required
                  value={purpose}
                  onChange={(e) => setPurpose(e.target.value)}
                  placeholder="e.g. Regular geriatric wellness & BP review"
                  className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-on-surface mb-1">Preparation Instructions</label>
                <textarea
                  rows={2}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="e.g. Fasting 10 hours before morning blood draw..."
                  className="w-full p-2.5 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                />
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
                  {editingAptId ? 'Save Changes' : 'Confirm Appointment'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

