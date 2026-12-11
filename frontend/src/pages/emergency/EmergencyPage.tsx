import React, { useState, useEffect } from 'react';
import { useAppStore } from '../../store';
import { emergencyService } from '../../services/emergency.service';
import {
  DailySummaryPreview,
  DailySummarySendResult,
  EmergencyContact,
  EmergencyEvent,
} from '../../types';
import {
  ShieldAlert,
  Phone,
  Mail,
  Plus,
  AlertTriangle,
  User,
  Heart,
  CheckCircle2,
  Trash2,
  Edit2,
  X,
  Clock,
  Send,
  MessageCircle,
  FileText,
  ChevronDown,
  ChevronUp,
  RefreshCw,
} from 'lucide-react';

export const EmergencyPage: React.FC = () => {
  const { openSosModal, addToast } = useAppStore();

  const [contacts, setContacts] = useState<EmergencyContact[]>([]);
  const [events, setEvents] = useState<EmergencyEvent[]>([]);
  const [loading, setLoading] = useState(true);

  // Daily Summary Email states
  const [summaryPreview, setSummaryPreview] = useState<DailySummaryPreview | null>(null);
  const [summaryLoading, setSummaryLoading] = useState(false);
  const [summarySending, setSummarySending] = useState(false);
  const [showSummaryPreview, setShowSummaryPreview] = useState(false);
  const [selectedSummaryContactIds, setSelectedSummaryContactIds] = useState<string[]>([]);
  const [summaryCustomNote, setSummaryCustomNote] = useState('');
  const [lastSummarySendResult, setLastSummarySendResult] = useState<DailySummarySendResult | null>(null);

  // Modal states
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingContactId, setEditingContactId] = useState<string | null>(null);

  // Form states
  const [name, setName] = useState('');
  const [relationship, setRelationship] = useState('');
  const [phone, setPhone] = useState('');
  const [email, setEmail] = useState('');
  const [altPhone, setAltPhone] = useState('');
  const [address, setAddress] = useState('');
  const [isPrimary, setIsPrimary] = useState(false);
  const [canReceiveSOS, setCanReceiveSOS] = useState(true);

  const loadDailySummaryPreview = async () => {
    setSummaryLoading(true);
    try {
      const preview = await emergencyService.getDailySummaryPreview();
      setSummaryPreview(preview);
    } catch (err) {
      console.error('Failed to load daily health summary preview', err);
    } finally {
      setSummaryLoading(false);
    }
  };

  const loadData = async () => {
    try {
      const [c, e] = await Promise.all([
        emergencyService.getContacts(),
        emergencyService.getEvents(),
      ]);
      setContacts(c);
      setEvents(e);
      setSelectedSummaryContactIds(
        c.filter((item) => Boolean(item.email && item.email.trim())).map((item) => item.id)
      );
      loadDailySummaryPreview();
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Keep selected email recipients synced when contacts change
  const emailContacts = contacts.filter((c) => Boolean(c.email && c.email.trim()));

  useEffect(() => {
    setSelectedSummaryContactIds((prev) => {
      const validIds = new Set(emailContacts.map((c) => c.id));
      const kept = prev.filter((id) => validIds.has(id));
      if (kept.length > 0) return kept;
      return emailContacts.map((c) => c.id);
    });
  }, [contacts]);

  const toggleSummaryRecipient = (contactId: string) => {
    setSelectedSummaryContactIds((prev) =>
      prev.includes(contactId) ? prev.filter((id) => id !== contactId) : [...prev, contactId]
    );
  };

  const handleSendDailySummary = async () => {
    if (emailContacts.length === 0) {
      addToast({
        type: 'error',
        title: 'No Contact Email Found',
        message: 'Please add an email address to at least one emergency contact before sending.',
      });
      return;
    }
    if (selectedSummaryContactIds.length === 0) {
      addToast({
        type: 'error',
        title: 'Select a Recipient',
        message: 'Please choose at least one contact with an email address.',
      });
      return;
    }

    setSummarySending(true);
    try {
      const result = await emergencyService.sendDailySummaryEmail({
        contactIds: selectedSummaryContactIds,
        customNote: summaryCustomNote.trim() || undefined,
      });
      setLastSummarySendResult(result);
      setSummaryPreview(result.summaryPreview);
      setSummaryCustomNote('');

      addToast({
        type: result.failedCount > 0 && result.sentCount === 0 ? 'error' : 'success',
        title: result.sentCount > 0 ? 'Daily Summary Sent by Email' : 'Daily Summary Processed',
        message: result.message,
      });
    } catch (err: any) {
      const detail =
        err?.response?.data?.detail ||
        'Could not send daily health summary email right now. Please try again.';
      addToast({
        type: 'error',
        title: 'Email Send Failed',
        message: String(detail),
      });
    } finally {
      setSummarySending(false);
    }
  };

  const openAddModal = () => {
    setEditingContactId(null);
    setName('');
    setRelationship('');
    setPhone('+91 ');
    setEmail('');
    setAltPhone('');
    setAddress('');
    setIsPrimary(false);
    setCanReceiveSOS(true);
    setIsModalOpen(true);
  };

  const openEditModal = (c: EmergencyContact) => {
    setEditingContactId(c.id);
    setName(c.name);
    setRelationship(c.relationship);
    setPhone(c.phone);
    setEmail(c.email || '');
    setAltPhone(c.altPhone || '');
    setAddress(c.address || '');
    setIsPrimary(c.isPrimary);
    setCanReceiveSOS(c.canReceiveSOS);
    setIsModalOpen(true);
  };

  const handleSaveContact = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const trimmedEmail = email.trim() || undefined;
      if (editingContactId) {
        const updated = await emergencyService.updateContact(editingContactId, {
          name,
          relationship,
          phone,
          email: trimmedEmail,
          altPhone,
          address,
          isPrimary,
          canReceiveSOS,
        });
        setContacts((prev) =>
          prev.map((c) => (c.id === editingContactId ? updated : isPrimary ? { ...c, isPrimary: false } : c))
        );
        addToast({
          type: 'success',
          title: 'Emergency Contact Updated',
          message: `${name} saved in emergency directory.`,
        });
      } else {
        const created = await emergencyService.addContact({
          name,
          relationship,
          phone,
          email: trimmedEmail,
          altPhone,
          address,
          isPrimary,
          canReceiveSOS,
          whatsappEnabled: true,
        });
        setContacts((prev) => (isPrimary ? [created, ...prev.map((c) => ({ ...c, isPrimary: false }))] : [...prev, created]));
        addToast({
          type: 'success',
          title: 'Contact Added',
          message: `${name} registered for priority SOS notifications.`,
        });
      }
      setIsModalOpen(false);
    } catch {
      addToast({
        type: 'error',
        title: 'Error',
        message: 'Could not save emergency contact.',
      });
    }
  };

  const handleDeleteContact = async (id: string, contactName: string) => {
    if (!window.confirm(`Remove ${contactName} from emergency contacts?`)) return;
    try {
      await emergencyService.deleteContact(id);
      setContacts((prev) => prev.filter((c) => c.id !== id));
      addToast({
        type: 'info',
        title: 'Contact Removed',
        message: `${contactName} deleted.`,
      });
    } catch {
      addToast({
        type: 'error',
        title: 'Error',
        message: 'Could not remove contact.',
      });
    }
  };

  const handleResolveEvent = async (eventId: string) => {
    try {
      await emergencyService.resolveEvent(eventId);
      setEvents((prev) =>
        prev.map((e) => (e.id === eventId ? { ...e, status: 'resolved' } : e))
      );
      addToast({
        type: 'info',
        title: 'SOS Incident Resolved',
        message: 'Event marked resolved and logged in history.',
      });
    } catch {
      addToast({
        type: 'error',
        title: 'Error',
        message: 'Could not resolve emergency event.',
      });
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
      {/* Header Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white p-6 rounded-2xl border-2 border-[#006269]/35 hover:border-[#006269] shadow-md transition-all">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs font-bold uppercase tracking-wider text-error">Critical Safety Network</span>
            <span className="w-1.5 h-1.5 rounded-full bg-outline-variant" />
            <span className="text-xs text-secondary">24/7 Rapid Protocol</span>
          </div>
          <h1 className="text-2xl font-bold text-on-surface mt-1">Emergency Contacts &amp; Rapid SOS</h1>
          <p className="text-sm text-secondary mt-0.5">
            Manage designated family caregivers, direct ambulance dispatch links, and monitor emergency event logs.
          </p>
        </div>

        {/* Big Urgent Red SOS Trigger Button */}
        <button
          type="button"
          onClick={openSosModal}
          className="h-12 px-6 rounded-xl bg-error hover:bg-[#93000a] text-white font-bold text-sm sm:text-base flex items-center gap-2 shadow-lg hover:shadow-xl transition-all shrink-0 animate-pulse"
        >
          <AlertTriangle className="w-5 h-5 text-white" />
          <span>BROADCAST EMERGENCY SOS</span>
        </button>
      </div>

      {/* Direct Ambulance & CATS Priority Call Bar */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <a
          href="tel:102"
          className="p-4 rounded-2xl bg-error-container/40 border border-error/30 flex items-center justify-between hover:bg-error-container/60 transition-colors"
        >
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-error text-white flex items-center justify-center font-bold">
              <Phone className="w-5 h-5" />
            </div>
            <div>
              <span className="font-bold text-sm text-on-surface block">Delhi Ambulance (CATs)</span>
              <span className="text-xs text-secondary">Dial 102 • Toll-Free Emergency</span>
            </div>
          </div>
          <span className="text-xs font-bold text-error bg-white px-2.5 py-1 rounded-lg">Call Now</span>
        </a>

        <a
          href="tel:112"
          className="p-4 rounded-2xl bg-surface-container-low border border-outline-variant/30 flex items-center justify-between hover:bg-surface-container transition-colors"
        >
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-primary text-white flex items-center justify-center font-bold">
              <ShieldAlert className="w-5 h-5" />
            </div>
            <div>
              <span className="font-bold text-sm text-on-surface block">National Helpline (All Emergencies)</span>
              <span className="text-xs text-secondary">Dial 112 • Police, Medical, Fire</span>
            </div>
          </div>
          <span className="text-xs font-bold text-primary bg-white px-2.5 py-1 rounded-lg">Call 112</span>
        </a>

        <div className="p-4 rounded-2xl bg-surface-container-low border border-outline-variant/30 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-tertiary text-white flex items-center justify-center font-bold">
              <Heart className="w-5 h-5" />
            </div>
            <div>
              <span className="font-bold text-sm text-on-surface block">Example Clinic Emergency</span>
              <span className="text-xs text-secondary">(011) 2651-5050 • Dr. Example</span>
            </div>
          </div>
          <a
            href="tel:01126515050"
            className="text-xs font-bold text-tertiary bg-white px-2.5 py-1 rounded-lg hover:underline"
          >
            Direct Dial
          </a>
        </div>
      </div>

      {/* Send Today's Health Summary Email Card */}
      <div className="bg-white p-6 rounded-2xl border-2 border-[#006269]/35 shadow-md space-y-5">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="space-y-1.5">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#e6f4f5] text-[#006269] text-xs font-bold uppercase tracking-wider">
              <Mail className="w-4 h-4" />
              <span>Daily Family &amp; Caregiver Update</span>
            </div>
            <h2 className="text-xl sm:text-2xl font-bold text-slate-900">
              Send Today&apos;s Health Summary by Email
            </h2>
            <p className="text-base text-slate-700 leading-relaxed max-w-3xl">
              Share a complete update of today&apos;s medicines taken, new or resolved body pain, medical reports,
              appointments, and Aura AI chatbot activity with your contacts.
            </p>
          </div>

          <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3 shrink-0">
            <button
              type="button"
              onClick={() => {
                const next = !showSummaryPreview;
                setShowSummaryPreview(next);
                if (next && !summaryPreview) {
                  loadDailySummaryPreview();
                }
              }}
              className="min-h-[52px] px-5 rounded-xl border-2 border-[#006269]/40 bg-white hover:bg-[#f0fdfa] text-[#006269] font-bold text-base flex items-center justify-center gap-2 transition-colors"
            >
              <FileText className="w-5 h-5" />
              <span>{showSummaryPreview ? 'Hide Preview' : 'View Summary'}</span>
              {showSummaryPreview ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
            </button>

            <button
              type="button"
              onClick={handleSendDailySummary}
              disabled={summarySending || emailContacts.length === 0 || selectedSummaryContactIds.length === 0}
              className="min-h-[52px] px-6 rounded-xl bg-[#006269] hover:bg-[#004c52] disabled:bg-slate-300 disabled:text-slate-600 text-white font-bold text-base sm:text-lg flex items-center justify-center gap-2.5 shadow-md transition-colors cursor-pointer disabled:cursor-not-allowed"
            >
              <Mail className="w-5 h-5" />
              <span>{summarySending ? 'Sending Email...' : "Send Today's Summary"}</span>
            </button>
          </div>
        </div>

        {/* Today's Activity Quick Counts */}
        {summaryPreview && (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            <div className="p-3.5 rounded-xl bg-[#f0f9ff] border border-sky-200">
              <div className="text-xs font-bold uppercase tracking-wide text-slate-600">Medicines</div>
              <div className="text-lg font-extrabold text-slate-900 mt-0.5">
                {summaryPreview.metrics.dosesTaken}/{summaryPreview.metrics.dosesTotal} taken
              </div>
            </div>
            <div className="p-3.5 rounded-xl bg-[#f0f9ff] border border-sky-200">
              <div className="text-xs font-bold uppercase tracking-wide text-slate-600">Check-Ins</div>
              <div className="text-lg font-extrabold text-slate-900 mt-0.5">
                {summaryPreview.metrics.checkinsToday} today
              </div>
            </div>
            <div className="p-3.5 rounded-xl bg-[#f0f9ff] border border-sky-200">
              <div className="text-xs font-bold uppercase tracking-wide text-slate-600">Pain Updates</div>
              <div className="text-lg font-extrabold text-slate-900 mt-0.5">
                {summaryPreview.metrics.newPainsToday} new • {summaryPreview.metrics.painsResolvedToday} resolved
              </div>
            </div>
            <div className="p-3.5 rounded-xl bg-[#f0f9ff] border border-sky-200">
              <div className="text-xs font-bold uppercase tracking-wide text-slate-600">Medical Reports</div>
              <div className="text-lg font-extrabold text-slate-900 mt-0.5">
                {summaryPreview.metrics.reportsAddedToday} new • {summaryPreview.metrics.reportUpdatesToday} updated
              </div>
            </div>
            <div className="p-3.5 rounded-xl bg-[#f0f9ff] border border-sky-200">
              <div className="text-xs font-bold uppercase tracking-wide text-slate-600">Appointments</div>
              <div className="text-lg font-extrabold text-slate-900 mt-0.5">
                {summaryPreview.metrics.appointmentsToday} today
              </div>
            </div>
            <div className="p-3.5 rounded-xl bg-[#f0f9ff] border border-sky-200">
              <div className="text-xs font-bold uppercase tracking-wide text-slate-600">Aura AI Chat</div>
              <div className="text-lg font-extrabold text-slate-900 mt-0.5">
                {summaryPreview.metrics.chatMessagesToday} messages
              </div>
            </div>
          </div>
        )}

        {/* Email Recipient Selection & Optional Note */}
        <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-4">
          <div>
            <p className="text-sm font-bold text-slate-900 mb-2">
              Choose Contacts to Email ({selectedSummaryContactIds.length} of {emailContacts.length} selected)
            </p>
            {emailContacts.length === 0 ? (
              <div className="p-3 rounded-xl bg-amber-50 border border-amber-300 text-amber-900 text-base font-medium">
                No emergency contacts have an email address yet. Edit or add a contact below with an email address to send daily summaries.
              </div>
            ) : (
              <div className="flex flex-wrap gap-2.5">
                {emailContacts.map((c) => {
                  const selected = selectedSummaryContactIds.includes(c.id);
                  return (
                    <button
                      key={c.id}
                      type="button"
                      onClick={() => toggleSummaryRecipient(c.id)}
                      aria-pressed={selected}
                      className={`min-h-[48px] px-4 py-2 rounded-xl border-2 text-left transition-colors flex items-center gap-2.5 ${
                        selected
                          ? 'bg-[#e6f4f5] border-[#006269] text-slate-900 font-bold'
                          : 'bg-white border-slate-300 text-slate-700 font-medium hover:border-[#006269]/60'
                      }`}
                    >
                      <CheckCircle2
                        className={`w-5 h-5 shrink-0 ${selected ? 'text-[#006269]' : 'text-slate-300'}`}
                      />
                      <span>
                        <span className="block text-base leading-tight">
                          {c.name} ({c.relationship})
                        </span>
                        <span className="block text-sm text-slate-600 font-normal">{c.email}</span>
                      </span>
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          <div>
            <label htmlFor="daily-summary-custom-note" className="block text-sm font-bold text-slate-900 mb-1.5">
              Optional Note to Include in the Email
            </label>
            <input
              id="daily-summary-custom-note"
              type="text"
              value={summaryCustomNote}
              onChange={(e) => setSummaryCustomNote(e.target.value)}
              placeholder="Example: Feeling good today after evening walk. Please check my blood test report."
              className="w-full min-h-[48px] px-4 py-2.5 rounded-xl bg-white border-2 border-slate-300 focus:border-[#006269] outline-none text-base text-slate-900"
            />
          </div>
        </div>

        {/* Last Email Delivery Confirmation Banner */}
        {lastSummarySendResult && (
          <div
            className={`p-4 rounded-xl border-2 space-y-2 ${
              lastSummarySendResult.failedCount > 0 && lastSummarySendResult.sentCount === 0
                ? 'bg-red-50 border-red-300 text-red-900'
                : 'bg-emerald-50 border-emerald-300 text-emerald-950'
            }`}
          >
            <div className="flex items-center gap-2 font-bold text-base">
              <CheckCircle2 className="w-5 h-5 shrink-0" />
              <span>{lastSummarySendResult.message}</span>
            </div>
            <div className="flex flex-wrap gap-2">
              {lastSummarySendResult.recipients.map((r, idx) => (
                <span
                  key={`${r.email}-${idx}`}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white border border-slate-200 text-sm font-semibold text-slate-800"
                >
                  <Mail className="w-4 h-4 text-[#006269]" />
                  <span>{r.name} ({r.email})</span>
                  <span className="uppercase text-xs px-2 py-0.5 rounded bg-slate-100 text-slate-800">
                    {r.status}
                  </span>
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Expandable Summary Preview Panel */}
        {showSummaryPreview && (
          <div className="p-5 rounded-2xl bg-[#f8fafc] border-2 border-slate-200 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-slate-200">
              <div>
                <h3 className="text-lg font-bold text-slate-900">
                  {summaryPreview
                    ? `Preview for ${summaryPreview.elderName} — ${summaryPreview.summaryDateLabel}`
                    : 'Loading Today’s Summary Preview...'}
                </h3>
                {summaryPreview && (
                  <p className="text-base text-slate-700 mt-0.5">{summaryPreview.headline}</p>
                )}
              </div>
              <button
                type="button"
                onClick={loadDailySummaryPreview}
                disabled={summaryLoading}
                className="min-h-[48px] px-4 rounded-xl border border-slate-300 bg-white hover:bg-slate-100 text-slate-800 font-semibold text-sm flex items-center gap-2 self-start"
              >
                <RefreshCw className={`w-4 h-4 ${summaryLoading ? 'animate-spin' : ''}`} />
                <span>{summaryLoading ? 'Refreshing...' : 'Refresh Preview'}</span>
              </button>
            </div>

            {summaryPreview && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {summaryPreview.sections.map((sec) => {
                  const statusLabel =
                    sec.status === 'good'
                      ? 'All Good'
                      : sec.status === 'attention'
                      ? 'Needs Attention'
                      : 'Update';
                  const badgeStyle =
                    sec.status === 'good'
                      ? 'bg-emerald-100 text-emerald-900 border-emerald-300'
                      : sec.status === 'attention'
                      ? 'bg-red-100 text-red-900 border-red-300'
                      : 'bg-slate-200 text-slate-900 border-slate-300';

                  return (
                    <div
                      key={sec.category}
                      className="p-4 rounded-xl bg-white border border-slate-200 space-y-2"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <h4 className="font-bold text-base text-slate-900">{sec.title}</h4>
                        <span
                          className={`px-2.5 py-0.5 rounded-full text-xs font-bold border shrink-0 ${badgeStyle}`}
                        >
                          {statusLabel}
                        </span>
                      </div>
                      <p className="text-sm font-semibold text-[#006269]">{sec.summaryLine}</p>
                      <ul className="space-y-1.5 text-sm text-slate-800 list-disc pl-5">
                        {sec.items.map((item, idx) => (
                          <li key={idx} className="leading-relaxed">
                            {item}
                          </li>
                        ))}
                      </ul>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}
      </div>

      {/* 2-Column: Contacts Directory (7 cols) + Emergency Events Log (5 cols) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Contacts Directory */}
        <div className="lg:col-span-7 bg-white p-6 rounded-2xl border-2 border-[#006269]/35 hover:border-[#006269] shadow-md transition-all space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-slate-100">
            <div>
              <h2 className="font-bold text-base text-on-surface">Registered Emergency Contacts</h2>
              <p className="text-xs text-secondary mt-0.5">Family members and clinicians authorized to receive alerts</p>
            </div>
            <button
              type="button"
              onClick={openAddModal}
              className="h-9 px-3 rounded-lg bg-primary hover:bg-primary-container text-white text-xs font-semibold flex items-center gap-1.5 transition-colors shadow-xs"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>Add Contact</span>
            </button>
          </div>

          <div className="space-y-3">
            {contacts.map((contact) => (
              <div
                key={contact.id}
                className={`p-4 rounded-xl border flex flex-col sm:flex-row sm:items-center justify-between gap-3 transition-all ${
                  contact.isPrimary
                    ? 'border-primary/40 bg-surface-container-low/50 shadow-xs'
                    : 'border-outline-variant/30 bg-surface'
                }`}
              >
                <div className="flex items-start gap-3">
                  <div
                    className={`w-10 h-10 rounded-xl flex items-center justify-center font-bold text-xs shrink-0 ${
                      contact.isPrimary
                        ? 'bg-primary-container text-white shadow-xs'
                        : 'bg-slate-200 text-slate-700'
                    }`}
                  >
                    {contact.name.split(' ').map((n) => n[0]).join('')}
                  </div>

                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-sm text-on-surface">{contact.name}</span>
                      {contact.isPrimary && (
                        <span className="px-2 py-0.5 rounded-full bg-primary text-white text-[10px] font-bold">
                          Primary Caregiver
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-secondary mt-0.5">{contact.relationship}</p>
                    {contact.email && (
                      <div className="flex items-center gap-1.5 text-xs text-secondary mt-1">
                        <Mail className="w-3.5 h-3.5 text-primary shrink-0" />
                        <a
                          href={`mailto:${contact.email}`}
                          className="hover:underline hover:text-primary truncate"
                        >
                          {contact.email}
                        </a>
                      </div>
                    )}
                    {contact.address && (
                      <p className="text-[11px] text-slate-500 mt-1">{contact.address}</p>
                    )}
                  </div>
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  <a
                    href={`tel:${contact.phone}`}
                    className="h-9 px-3 rounded-lg bg-primary text-white text-xs font-bold flex items-center gap-1 hover:bg-primary-container transition-colors shadow-xs"
                  >
                    <Phone className="w-3.5 h-3.5" />
                    <span>Call</span>
                  </a>

                  <button
                    type="button"
                    onClick={() => openEditModal(contact)}
                    className="p-2 rounded-lg text-secondary hover:text-primary hover:bg-white transition-colors"
                    title="Edit contact"
                  >
                    <Edit2 className="w-4 h-4" />
                  </button>

                  <button
                    type="button"
                    onClick={() => handleDeleteContact(contact.id, contact.name)}
                    className="p-2 rounded-lg text-secondary hover:text-error hover:bg-white transition-colors"
                    title="Delete contact"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>

          <div className="p-3 bg-surface rounded-xl border border-outline-variant/20 text-xs text-secondary leading-relaxed">
            <strong>Caregiver Protocol:</strong> When you press the Emergency SOS button, automated SMS & WhatsApp notification templates are dispatched to primary contacts.
          </div>
        </div>

        {/* SOS Emergency Incident Log */}
        <div className="lg:col-span-5 bg-white p-6 rounded-2xl border-2 border-[#006269]/35 hover:border-[#006269] shadow-md transition-all space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-slate-100">
            <h2 className="font-bold text-base text-on-surface flex items-center gap-2">
              <Clock className="w-4 h-4 text-primary" />
              <span>SOS Incident Audit Trail</span>
            </h2>
            <span className="text-xs text-secondary">{events.length} logs</span>
          </div>

          {events.length === 0 ? (
            <div className="p-8 text-center text-xs text-secondary bg-surface rounded-xl border border-dashed border-slate-200">
              <CheckCircle2 className="w-8 h-8 text-[#3B8664] mx-auto mb-2 opacity-80" />
              <p className="font-bold text-on-surface">No Active or Past Emergency Events</p>
              <p className="mt-1">All safety channels are clear and operational.</p>
            </div>
          ) : (
            <div className="space-y-3">
              {events.map((event) => {
                const isActive = event.status === 'active';

                return (
                  <div
                    key={event.id}
                    className={`p-4 rounded-xl border flex flex-col gap-2 ${
                      isActive ? 'bg-[#FCEEEE]/60 border-error/30' : 'bg-surface border-outline-variant/30'
                    }`}
                  >
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-bold text-on-surface">
                        {new Date(event.timestamp).toLocaleString()}
                      </span>
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          isActive ? 'bg-error text-white animate-pulse' : 'bg-[#EBF4EF] text-[#3B8664]'
                        }`}
                      >
                        {isActive ? 'Active Emergency' : 'Resolved'}
                      </span>
                    </div>

                    <p className="text-xs text-slate-700 font-medium">{event.notes}</p>

                    <div className="text-[11px] text-secondary">
                      Recipients: {event.notifiedContacts.join(', ')}
                    </div>

                    {isActive && (
                      <div className="pt-2 border-t border-error/20 flex justify-end">
                        <button
                          type="button"
                          onClick={() => handleResolveEvent(event.id)}
                          className="px-3 py-1.5 rounded-lg bg-white border border-slate-300 text-slate-700 text-xs font-semibold hover:bg-slate-50"
                        >
                          Mark Event Resolved
                        </button>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Modal for Add / Edit Contact */}
      {isModalOpen && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-xs"
        >
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 sm:p-8 border border-outline-variant/30 shadow-2xl space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <h2 className="text-lg font-bold text-on-surface">
                {editingContactId ? 'Edit Emergency Contact' : 'Register New Contact'}
              </h2>
              <button
                type="button"
                onClick={() => setIsModalOpen(false)}
                className="p-1 rounded-lg text-secondary hover:bg-slate-100"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSaveContact} className="space-y-3">
              <div>
                <label className="block text-xs font-bold text-on-surface mb-1">Contact Full Name</label>
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Caregiver Example"
                  className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-on-surface mb-1">Relationship</label>
                  <input
                    type="text"
                    required
                    value={relationship}
                    onChange={(e) => setRelationship(e.target.value)}
                    placeholder="e.g. Son, Daughter, Doctor"
                    className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-on-surface mb-1">Mobile Number</label>
                  <input
                    type="tel"
                    required
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    placeholder="+91 00000 00000"
                    className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-on-surface mb-1">Email Address (needed for Aura symptom alerts)</label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="e.g. rahul.sharma@example.com"
                  className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-on-surface mb-1">Alternate Phone (Optional)</label>
                <input
                  type="tel"
                  value={altPhone}
                  onChange={(e) => setAltPhone(e.target.value)}
                  placeholder="e.g. Landline or office number"
                  className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-on-surface mb-1">Residential Address / Distance</label>
                <input
                  type="text"
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                  placeholder="e.g. Example Neighborhood, New Delhi (Lives 15 mins away)"
                  className="w-full h-10 px-3 rounded-lg bg-surface border border-outline-variant/40 text-xs"
                />
              </div>

              <div className="pt-2 space-y-2 text-xs">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={isPrimary}
                    onChange={(e) => setIsPrimary(e.target.checked)}
                    className="w-4 h-4 rounded text-primary focus:ring-primary"
                  />
                  <span className="font-bold text-on-surface">Designate as Primary Caregiver Contact</span>
                </label>

                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={canReceiveSOS}
                    onChange={(e) => setCanReceiveSOS(e.target.checked)}
                    className="w-4 h-4 rounded text-primary focus:ring-primary"
                  />
                  <span>Dispatch automatic SOS alerts to this number</span>
                </label>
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
                  {editingContactId ? 'Save Contact' : 'Register Contact'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

