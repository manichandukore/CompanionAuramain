import {
  User,
  HealthCheckIn,
  Symptom,
  Medication,
  MedicationDose,
  MedicalReport,
  Appointment,
  EmergencyContact,
  EmergencyEvent,
  ChatConversation,
  ChatMessage,
  WellnessSummary,
} from '../types';
import {
  INITIAL_USER,
  INITIAL_SYMPTOMS,
  INITIAL_MEDICATIONS,
  INITIAL_DOSES,
  INITIAL_CHECKINS,
  INITIAL_REPORTS,
  INITIAL_APPOINTMENTS,
  INITIAL_EMERGENCY_CONTACTS,
  INITIAL_CONVERSATIONS,
  INITIAL_CHAT_MESSAGES,
} from './initialData';

const STORAGE_KEYS = {
  USER: 'senior_sathi_user',
  SYMPTOMS: 'senior_sathi_symptoms',
  MEDICATIONS: 'senior_sathi_medications',
  DOSES: 'senior_sathi_doses',
  CHECKINS: 'senior_sathi_checkins',
  REPORTS: 'senior_sathi_reports',
  APPOINTMENTS: 'senior_sathi_appointments',
  EMERGENCY_CONTACTS: 'senior_sathi_emergency_contacts',
  EMERGENCY_EVENTS: 'senior_sathi_emergency_events',
  CONVERSATIONS: 'senior_sathi_conversations',
  MESSAGES: 'senior_sathi_messages',
};

class MockDatabase {
  private listeners: Set<() => void> = new Set();

  constructor() {
    this.init();
  }

  private init() {
    if (typeof window === 'undefined') return;

    if (!localStorage.getItem(STORAGE_KEYS.USER)) {
      localStorage.setItem(STORAGE_KEYS.USER, JSON.stringify(INITIAL_USER));
    }
    if (!localStorage.getItem(STORAGE_KEYS.SYMPTOMS)) {
      localStorage.setItem(STORAGE_KEYS.SYMPTOMS, JSON.stringify(INITIAL_SYMPTOMS));
    }
    if (!localStorage.getItem(STORAGE_KEYS.MEDICATIONS)) {
      localStorage.setItem(STORAGE_KEYS.MEDICATIONS, JSON.stringify(INITIAL_MEDICATIONS));
    }
    if (!localStorage.getItem(STORAGE_KEYS.DOSES)) {
      localStorage.setItem(STORAGE_KEYS.DOSES, JSON.stringify(INITIAL_DOSES));
    }
    if (!localStorage.getItem(STORAGE_KEYS.CHECKINS)) {
      localStorage.setItem(STORAGE_KEYS.CHECKINS, JSON.stringify(INITIAL_CHECKINS));
    }
    if (!localStorage.getItem(STORAGE_KEYS.REPORTS)) {
      localStorage.setItem(STORAGE_KEYS.REPORTS, JSON.stringify(INITIAL_REPORTS));
    }
    if (!localStorage.getItem(STORAGE_KEYS.APPOINTMENTS)) {
      localStorage.setItem(STORAGE_KEYS.APPOINTMENTS, JSON.stringify(INITIAL_APPOINTMENTS));
    }
    if (!localStorage.getItem(STORAGE_KEYS.EMERGENCY_CONTACTS)) {
      localStorage.setItem(STORAGE_KEYS.EMERGENCY_CONTACTS, JSON.stringify(INITIAL_EMERGENCY_CONTACTS));
    }
    if (!localStorage.getItem(STORAGE_KEYS.EMERGENCY_EVENTS)) {
      localStorage.setItem(STORAGE_KEYS.EMERGENCY_EVENTS, JSON.stringify([]));
    }
    if (!localStorage.getItem(STORAGE_KEYS.CONVERSATIONS)) {
      localStorage.setItem(STORAGE_KEYS.CONVERSATIONS, JSON.stringify(INITIAL_CONVERSATIONS));
    }
    if (!localStorage.getItem(STORAGE_KEYS.MESSAGES)) {
      localStorage.setItem(STORAGE_KEYS.MESSAGES, JSON.stringify(INITIAL_CHAT_MESSAGES));
    }
  }

  public subscribe(listener: () => void) {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  }

  private notify() {
    this.listeners.forEach((listener) => {
      try {
        listener();
      } catch (err) {
        console.error('Listener callback error', err);
      }
    });
  }

  private getItem<T>(key: string, defaultValue: T): T {
    try {
      const data = localStorage.getItem(key);
      return data ? JSON.parse(data) : defaultValue;
    } catch {
      return defaultValue;
    }
  }

  private setItem<T>(key: string, value: T): void {
    try {
      localStorage.setItem(key, JSON.stringify(value));
      this.notify();
    } catch (err) {
      console.error('Failed to save to localStorage', err);
    }
  }

  // User
  getUser(): User {
    return this.getItem<User>(STORAGE_KEYS.USER, INITIAL_USER);
  }

  updateUser(updates: Partial<User>): User {
    const current = this.getUser();
    const updated = { ...current, ...updates };
    this.setItem(STORAGE_KEYS.USER, updated);
    return updated;
  }

  // Symptoms
  getSymptoms(): Symptom[] {
    return this.getItem<Symptom[]>(STORAGE_KEYS.SYMPTOMS, INITIAL_SYMPTOMS);
  }

  addSymptom(symptom: Omit<Symptom, 'id' | 'loggedAt'>): Symptom {
    const list = this.getSymptoms();
    const newSymptom: Symptom = {
      ...symptom,
      id: `sym_${Date.now()}`,
      loggedAt: new Date().toISOString(),
    };
    this.setItem(STORAGE_KEYS.SYMPTOMS, [newSymptom, ...list]);
    return newSymptom;
  }

  updateSymptom(id: string, updates: Partial<Symptom>): Symptom | null {
    const list = this.getSymptoms();
    let updatedSymptom: Symptom | null = null;
    const updatedList = list.map((item) => {
      if (item.id === id) {
        updatedSymptom = { ...item, ...updates };
        return updatedSymptom;
      }
      return item;
    });
    if (updatedSymptom) {
      this.setItem(STORAGE_KEYS.SYMPTOMS, updatedList);
    }
    return updatedSymptom;
  }

  resolveSymptom(id: string): Symptom | null {
    return this.updateSymptom(id, {
      status: 'resolved',
      resolvedAt: new Date().toISOString(),
    });
  }

  deleteSymptom(id: string): boolean {
    const list = this.getSymptoms();
    const filtered = list.filter((s) => s.id !== id);
    if (filtered.length !== list.length) {
      this.setItem(STORAGE_KEYS.SYMPTOMS, filtered);
      return true;
    }
    return false;
  }

  // Medications
  getMedications(): Medication[] {
    return this.getItem<Medication[]>(STORAGE_KEYS.MEDICATIONS, INITIAL_MEDICATIONS);
  }

  addMedication(med: Omit<Medication, 'id'>): Medication {
    const list = this.getMedications();
    const newMed: Medication = {
      ...med,
      id: `med_${Date.now()}`,
    };
    this.setItem(STORAGE_KEYS.MEDICATIONS, [...list, newMed]);
    this.syncTodayDoses();
    return newMed;
  }

  updateMedication(id: string, updates: Partial<Medication>): Medication | null {
    const list = this.getMedications();
    let updatedMed: Medication | null = null;
    const updatedList = list.map((m) => {
      if (m.id === id) {
        updatedMed = { ...m, ...updates };
        return updatedMed;
      }
      return m;
    });
    if (updatedMed) {
      this.setItem(STORAGE_KEYS.MEDICATIONS, updatedList);
      this.syncTodayDoses();
    }
    return updatedMed;
  }

  deleteMedication(id: string): boolean {
    const list = this.getMedications();
    const filtered = list.filter((m) => m.id !== id);
    if (filtered.length !== list.length) {
      this.setItem(STORAGE_KEYS.MEDICATIONS, filtered);
      const doses = this.getDoses().filter((d) => d.medicationId !== id);
      this.setItem(STORAGE_KEYS.DOSES, doses);
      return true;
    }
    return false;
  }

  // Doses
  getDoses(): MedicationDose[] {
    return this.getItem<MedicationDose[]>(STORAGE_KEYS.DOSES, INITIAL_DOSES);
  }

  markDoseStatus(doseId: string, status: 'taken' | 'missed' | 'pending'): MedicationDose | null {
    const doses = this.getDoses();
    let updatedDose: MedicationDose | null = null;
    const updatedList = doses.map((d) => {
      if (d.id === doseId) {
        updatedDose = {
          ...d,
          status,
          takenAt: status === 'taken' ? new Date().toISOString() : undefined,
        };
        return updatedDose;
      }
      return d;
    });

    if (updatedDose) {
      this.setItem(STORAGE_KEYS.DOSES, updatedList);

      // If marked taken, optionally decrement stock
      if (status === 'taken') {
        const meds = this.getMedications();
        const medIndex = meds.findIndex((m) => m.id === (updatedDose as MedicationDose).medicationId);
        if (medIndex !== -1 && meds[medIndex].currentStock > 0) {
          meds[medIndex].currentStock -= 1;
          this.setItem(STORAGE_KEYS.MEDICATIONS, [...meds]);
        }
      }
    }
    return updatedDose;
  }

  private syncTodayDoses() {
    const meds = this.getMedications();
    const currentDoses = this.getDoses();
    const today = new Date().toISOString().split('T')[0];

    const todayDoses = currentDoses.filter((d) => d.date === today);
    const newDosesToAdd: MedicationDose[] = [];

    meds.forEach((med) => {
      med.scheduledTimes.forEach((time, index) => {
        const hour = parseInt(time.split(':')[0], 10);
        let slot: 'morning' | 'afternoon' | 'evening' | 'night' = 'morning';
        if (hour >= 12 && hour < 17) slot = 'afternoon';
        else if (hour >= 17 && hour < 21) slot = 'evening';
        else if (hour >= 21 || hour < 5) slot = 'night';

        const existing = todayDoses.find((d) => d.medicationId === med.id && d.scheduledTime === time);
        if (!existing) {
          newDosesToAdd.push({
            id: `dose_${med.id}_${time.replace(':', '')}_${index}`,
            medicationId: med.id,
            medicationName: med.name,
            dosage: med.dosage,
            scheduledTime: time,
            scheduledSlot: slot,
            instructions: med.instructions,
            status: 'pending',
            date: today,
          });
        }
      });
    });

    if (newDosesToAdd.length > 0) {
      this.setItem(STORAGE_KEYS.DOSES, [...currentDoses, ...newDosesToAdd]);
    }
  }

  // Check-Ins
  getCheckIns(): HealthCheckIn[] {
    return this.getItem<HealthCheckIn[]>(STORAGE_KEYS.CHECKINS, INITIAL_CHECKINS);
  }

  saveCheckIn(checkIn: Omit<HealthCheckIn, 'id' | 'timestamp'>): HealthCheckIn {
    const list = this.getCheckIns();
    const newRecord: HealthCheckIn = {
      ...checkIn,
      id: `chk_${Date.now()}`,
      timestamp: new Date().toISOString(),
    };

    // Replace if same date already exists, or prepend
    const existingIndex = list.findIndex((c) => c.date === checkIn.date);
    let updatedList: HealthCheckIn[];
    if (existingIndex !== -1) {
      updatedList = [...list];
      updatedList[existingIndex] = newRecord;
    } else {
      updatedList = [newRecord, ...list];
    }

    this.setItem(STORAGE_KEYS.CHECKINS, updatedList);
    return newRecord;
  }

  // Reports
  getReports(): MedicalReport[] {
    return this.getItem<MedicalReport[]>(STORAGE_KEYS.REPORTS, INITIAL_REPORTS);
  }

  addReport(report: Omit<MedicalReport, 'id' | 'uploadedAt'>): MedicalReport {
    const list = this.getReports();
    const newRep: MedicalReport = {
      ...report,
      id: `rep_${Date.now()}`,
      uploadedAt: new Date().toISOString(),
    };
    this.setItem(STORAGE_KEYS.REPORTS, [newRep, ...list]);
    return newRep;
  }

  updateReport(id: string, updates: Partial<MedicalReport>): MedicalReport | null {
    const list = this.getReports();
    let updated: MedicalReport | null = null;
    const nextList = list.map((r) => {
      if (r.id === id) {
        updated = { ...r, ...updates };
        return updated;
      }
      return r;
    });
    if (updated) {
      this.setItem(STORAGE_KEYS.REPORTS, nextList);
    }
    return updated;
  }

  deleteReport(id: string): boolean {
    const list = this.getReports();
    const filtered = list.filter((r) => r.id !== id);
    if (filtered.length !== list.length) {
      this.setItem(STORAGE_KEYS.REPORTS, filtered);
      return true;
    }
    return false;
  }

  // Appointments
  getAppointments(): Appointment[] {
    return this.getItem<Appointment[]>(STORAGE_KEYS.APPOINTMENTS, INITIAL_APPOINTMENTS);
  }

  addAppointment(apt: Omit<Appointment, 'id'>): Appointment {
    const list = this.getAppointments();
    const newApt: Appointment = {
      ...apt,
      id: `apt_${Date.now()}`,
    };
    this.setItem(STORAGE_KEYS.APPOINTMENTS, [newApt, ...list]);
    return newApt;
  }

  updateAppointment(id: string, updates: Partial<Appointment>): Appointment | null {
    const list = this.getAppointments();
    let updated: Appointment | null = null;
    const nextList = list.map((a) => {
      if (a.id === id) {
        updated = { ...a, ...updates };
        return updated;
      }
      return a;
    });
    if (updated) {
      this.setItem(STORAGE_KEYS.APPOINTMENTS, nextList);
    }
    return updated;
  }

  deleteAppointment(id: string): boolean {
    const list = this.getAppointments();
    const filtered = list.filter((a) => a.id !== id);
    if (filtered.length !== list.length) {
      this.setItem(STORAGE_KEYS.APPOINTMENTS, filtered);
      return true;
    }
    return false;
  }

  // Emergency Contacts
  getEmergencyContacts(): EmergencyContact[] {
    return this.getItem<EmergencyContact[]>(STORAGE_KEYS.EMERGENCY_CONTACTS, INITIAL_EMERGENCY_CONTACTS);
  }

  addEmergencyContact(contact: Omit<EmergencyContact, 'id'>): EmergencyContact {
    const list = this.getEmergencyContacts();
    const newContact: EmergencyContact = {
      ...contact,
      id: `emg_${Date.now()}`,
    };
    if (newContact.isPrimary) {
      list.forEach((c) => (c.isPrimary = false));
    }
    this.setItem(STORAGE_KEYS.EMERGENCY_CONTACTS, [...list, newContact]);
    return newContact;
  }

  updateEmergencyContact(id: string, updates: Partial<EmergencyContact>): EmergencyContact | null {
    const list = this.getEmergencyContacts();
    let updated: EmergencyContact | null = null;
    const nextList = list.map((c) => {
      if (c.id === id) {
        updated = { ...c, ...updates };
        return updated;
      }
      if (updates.isPrimary) {
        return { ...c, isPrimary: false };
      }
      return c;
    });
    if (updated) {
      this.setItem(STORAGE_KEYS.EMERGENCY_CONTACTS, nextList);
    }
    return updated;
  }

  deleteEmergencyContact(id: string): boolean {
    const list = this.getEmergencyContacts();
    const filtered = list.filter((c) => c.id !== id);
    if (filtered.length !== list.length) {
      this.setItem(STORAGE_KEYS.EMERGENCY_CONTACTS, filtered);
      return true;
    }
    return false;
  }

  // SOS Events
  getEmergencyEvents(): EmergencyEvent[] {
    return this.getItem<EmergencyEvent[]>(STORAGE_KEYS.EMERGENCY_EVENTS, []);
  }

  triggerSOS(notes?: string): EmergencyEvent {
    const events = this.getEmergencyEvents();
    const contacts = this.getEmergencyContacts().filter((c) => c.canReceiveSOS);
    const newEvent: EmergencyEvent = {
      id: `sos_${Date.now()}`,
      timestamp: new Date().toISOString(),
      triggeredBy: 'Patient manual SOS trigger',
      status: 'active',
      notifiedContacts: contacts.map((c) => {
        let desc = `${c.name} (${c.relationship}) - ${c.phone}`;
        if (c.email) {
          desc += ` [Email Alert: ${c.email}]`;
        }
        return desc;
      }),
      notes: notes || 'Immediate family and ambulance contacts dispatched via platform protocol.',
    };
    this.setItem(STORAGE_KEYS.EMERGENCY_EVENTS, [newEvent, ...events]);
    return newEvent;
  }

  resolveEmergencyEvent(id: string): boolean {
    const events = this.getEmergencyEvents();
    const updated = events.map((e) => (e.id === id ? { ...e, status: 'resolved' as const } : e));
    this.setItem(STORAGE_KEYS.EMERGENCY_EVENTS, updated);
    return true;
  }

  // Chat Conversations & Messages
  getConversations(): ChatConversation[] {
    return this.getItem<ChatConversation[]>(STORAGE_KEYS.CONVERSATIONS, INITIAL_CONVERSATIONS);
  }

  getMessages(conversationId: string): ChatMessage[] {
    const messages = this.getItem<ChatMessage[]>(STORAGE_KEYS.MESSAGES, INITIAL_CHAT_MESSAGES);
    return messages.filter((m) => m.conversationId === conversationId);
  }

  sendMessage(conversationId: string, content: string): { userMsg: ChatMessage; auraMsg: ChatMessage } {
    const allMessages = this.getItem<ChatMessage[]>(STORAGE_KEYS.MESSAGES, INITIAL_CHAT_MESSAGES);
    const timeNow = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

    const userMsg: ChatMessage = {
      id: `msg_u_${Date.now()}`,
      conversationId,
      sender: 'user',
      content,
      timestamp: timeNow,
    };

    // Determine Aura's intelligent medical assistant response based on text keywords
    let auraReply = '';
    let structuredDraft: ChatMessage['structuredDraft'] = undefined;

    const lower = content.toLowerCase();

    // 1. Emergency / SOS Intent
    const isEmergency =
      lower.includes('sos') ||
      lower.includes('emergency') ||
      lower.includes('help me') ||
      lower.includes('call ambulance') ||
      lower.includes('urgent help');

    // 2. Add Medication Intent
    const isAddMedicine =
      lower.includes('add medicine') ||
      lower.includes('add medication') ||
      lower.includes('new medicine') ||
      lower.includes('new medication') ||
      lower.includes('start taking') ||
      lower.includes('prescribe');

    // 3. Book Appointment Intent
    const isBookAppointment =
      lower.includes('book') ||
      lower.includes('schedule') ||
      (lower.includes('appointment') && !lower.includes('when is')) ||
      lower.includes('see doctor') ||
      lower.includes('consult doctor');

    // 4. Symptom / Discomfort Intent
    const isSymptomQuery =
      lower.includes('headache') ||
      lower.includes('head') ||
      lower.includes('migraine') ||
      lower.includes('knee') ||
      lower.includes('pain') ||
      lower.includes('leg') ||
      lower.includes('back') ||
      lower.includes('lumbar') ||
      lower.includes('spine') ||
      lower.includes('neck') ||
      lower.includes('shoulder') ||
      lower.includes('chest') ||
      lower.includes('stomach') ||
      lower.includes('abdomen') ||
      lower.includes('belly') ||
      lower.includes('ache') ||
      lower.includes('swelling') ||
      lower.includes('discomfort') ||
      lower.includes('stiff') ||
      lower.includes('sore');

    if (isEmergency) {
      auraReply = `🚨 **EMERGENCY MEDICAL WARNING**\n\nI detect that you need urgent help. Please immediately reach out to emergency services or your primary contact:\n- **National Emergency**: 112\n- **Ambulance Services**: 102 / 108\n- **Senior Citizen Helpline**: 14567\n\nCaregiver Example (Primary Caregiver) and Dr. Example's clinic have also been alerted.`;
    } else if (isAddMedicine) {
      // Extract medicine name if mentioned, e.g. "add a medicine paracetamol" or default
      const medMatch = content.match(/add (?:a )?(?:medicine|medication) ([a-zA-Z0-9\s]+)/i);
      const medName = medMatch ? medMatch[1].trim() : 'Prescribed Medicine';
      auraReply = `I have drafted an entry to add **${medName}** to your daily medication schedule. Please review the details below and click Confirm to record it.`;
      structuredDraft = {
        type: 'medication',
        data: {
          name: medName,
          medicineName: medName,
          dosage: '500mg',
          frequency: 'Once daily after breakfast',
          prescribedBy: 'Dr. Example',
          instructions: 'Take with warm water after food',
          currentStock: 30,
        },
        confirmed: false,
        status: 'pending',
      };
    } else if (isBookAppointment) {
      auraReply = `I have prepared a draft to schedule your consultation with **Dr. Example** at Example Clinic. Please review the time and click Confirm to reserve this slot.`;
      structuredDraft = {
        type: 'appointment',
        data: {
          doctorName: 'Dr. Example',
          specialty: 'Senior Consultant - Internal Medicine',
          date: new Date(Date.now() + 3 * 86400000).toISOString().split('T')[0],
          time: '10:30 AM',
          location: 'Max Super Speciality Hospital, Saket, New Delhi',
          appointmentType: 'In-Person Consultation',
          reason: 'Routine geriatric follow-up and prescription review',
        },
        confirmed: false,
        status: 'pending',
      };
    } else if (isSymptomQuery) {
      let regionId = 'knee-r';
      let regionName = 'Right Knee Joint Pain';
      let anatomicalSide: 'left' | 'right' | 'midline' = 'right';
      let displayName = 'knee';

      if (lower.includes('head') || lower.includes('headache') || lower.includes('migraine')) {
        regionId = 'head';
        regionName = 'Head & Cranium';
        anatomicalSide = 'midline';
        displayName = 'head';
      } else if (lower.includes('neck') || lower.includes('cervical')) {
        regionId = 'neck';
        regionName = 'Cervical Neck';
        anatomicalSide = 'midline';
        displayName = 'neck';
      } else if (lower.includes('back') || lower.includes('lumbar') || lower.includes('spine')) {
        regionId = 'lumbar';
        regionName = 'Lower Back / Lumbar';
        anatomicalSide = 'midline';
        displayName = 'lower back';
      } else if (lower.includes('chest') || lower.includes('heart') || lower.includes('rib')) {
        regionId = 'chest';
        regionName = 'Chest / Thoracic Anterior';
        anatomicalSide = 'midline';
        displayName = 'chest';
      } else if (lower.includes('stomach') || lower.includes('abdomen') || lower.includes('belly') || lower.includes('tummy') || lower.includes('gut')) {
        regionId = 'abdomen';
        regionName = 'Abdomen';
        anatomicalSide = 'midline';
        displayName = 'stomach';
      } else if (lower.includes('shoulder')) {
        const isLeft = lower.includes('left');
        regionId = isLeft ? 'shoulder-l' : 'shoulder-r';
        regionName = isLeft ? 'Left Shoulder' : 'Right Shoulder';
        anatomicalSide = isLeft ? 'left' : 'right';
        displayName = `${isLeft ? 'left' : 'right'} shoulder`;
      } else if (lower.includes('knee') || lower.includes('leg')) {
        const isLeft = lower.includes('left');
        regionId = isLeft ? 'knee-l' : 'knee-r';
        regionName = isLeft ? 'Left Knee Joint Pain' : 'Right Knee Joint Pain';
        anatomicalSide = isLeft ? 'left' : 'right';
        displayName = `${isLeft ? 'left' : 'right'} knee`;
      }

      // Extract pain score (0-10)
      let painScore = 5;
      const numMatch = lower.match(/\b(\d{1,2})\s*(?:out of|\/)?\s*(?:10|6)?\b/) || lower.match(/(?:out of|\/)\s*(\d{1,2})/);
      if (numMatch && numMatch[1]) {
        const val = parseInt(numMatch[1], 10);
        if (!isNaN(val) && val >= 1 && val <= 10) {
          painScore = val;
        }
      } else if (lower.includes('severe') || lower.includes('terrible') || lower.includes('unbearable')) {
        painScore = 8;
      } else if (lower.includes('mild') || lower.includes('slight')) {
        painScore = 3;
      }

      // Pain type
      let painType: 'throbbing' | 'sharp' | 'dull-ache' | 'burning' | 'stiffness' | 'tingling' = 'dull-ache';
      if (lower.includes('throb')) painType = 'throbbing';
      else if (lower.includes('sharp')) painType = 'sharp';
      else if (lower.includes('burn')) painType = 'burning';
      else if (lower.includes('stiff')) painType = 'stiffness';

      auraReply = `I understand you are experiencing discomfort with your ${displayName}. I have documented this clinical draft for Dr. Example and your Body Map (severity: ${painScore}/10). Please review and click Confirm to record it into your permanent medical history.`;
      structuredDraft = {
        type: 'symptom',
        data: {
          regionId,
          regionName,
          anatomicalSide,
          painScore,
          painType,
          onsetDuration: 'Recent onset',
          frequency: 'intermittent',
          aggravatingFactors: 'Activity / strain',
          relievingFactors: 'Rest, hydration',
          status: 'monitoring',
          notes: content,
        },
        confirmed: false,
        status: 'pending',
      };
    } else if (lower.includes('medicine') || lower.includes('pill') || lower.includes('dose') || lower.includes('metformin') || lower.includes('telmisartan')) {
      auraReply = `Regarding your medications: You are currently prescribed Telmisartan 40mg (with lunch) for blood pressure and Glimepiride 1mg (before breakfast) for blood sugar. Remember never to alter doses without consulting Dr. Example. If you missed a dose by more than 4 hours, take your next regular dose as scheduled.`;
    } else if (lower.includes('report') || lower.includes('lab') || lower.includes('test') || lower.includes('sugar') || lower.includes('lipid')) {
      auraReply = `Reviewing your recent Medical Reports from Oct 18: Your HbA1c is 6.6%, indicating solid glycemic stability. Total Cholesterol is 205 mg/dL with LDL at 132 mg/dL. Dr. Example will review your lipid values during your upcoming appointment on Friday.`;
    } else if (lower.includes('appointment') || lower.includes('doctor') || lower.includes('visit')) {
      auraReply = `Your next appointment is with Dr. Example at Example Clinic in 3 days. Please remember to bring your 30-day blood pressure log and morning fasting readings.`;
    } else {
      auraReply = `Thank you for sharing, Demo User ji. I have noted: "${content}". As your wellness companion, I track your daily progress and keep Caregiver and Dr. Example updated. Is there a specific symptom or medication question you would like me to clarify?`;
    }

    const auraMsg: ChatMessage = {
      id: `msg_a_${Date.now() + 1}`,
      conversationId,
      sender: 'aura',
      content: auraReply,
      timestamp: timeNow,
      structuredDraft,
    };

    const updatedMessages = [...allMessages, userMsg, auraMsg];
    this.setItem(STORAGE_KEYS.MESSAGES, updatedMessages);

    // Update conversation last message snippet
    const convs = this.getConversations();
    const updatedConvs = convs.map((c) =>
      c.id === conversationId
        ? {
            ...c,
            lastMessageSnippet: auraReply.slice(0, 60) + '...',
            updatedAt: new Date().toISOString(),
          }
        : c
    );
    this.setItem(STORAGE_KEYS.CONVERSATIONS, updatedConvs);

    return { userMsg, auraMsg };
  }

  confirmAuraSymptomDraft(messageId: string): Symptom | null {
    const allMessages = this.getItem<ChatMessage[]>(STORAGE_KEYS.MESSAGES, INITIAL_CHAT_MESSAGES);
    let createdSymptom: Symptom | null = null;

    const nextMessages = allMessages.map((m) => {
      if (m.id === messageId && m.structuredDraft) {
        const draftData = m.structuredDraft.data;
        if (m.structuredDraft.type === 'symptom') {
          createdSymptom = this.addSymptom({
            regionId: draftData.regionId || 'head',
            regionName: draftData.regionName || 'Reported Area',
            anatomicalSide: draftData.anatomicalSide || 'midline',
            symptomName: draftData.regionName || 'Reported Discomfort',
            painScore: draftData.painScore || 5,
            painType: draftData.painType || 'dull-ache',
            onsetDuration: draftData.onsetDuration || 'Recent',
            frequency: draftData.frequency || 'intermittent',
            status: (draftData.status as any) || 'monitoring',
            aggravatingFactors: draftData.aggravatingFactors,
            relievingFactors: draftData.relievingFactors,
            notes: draftData.notes,
            source: 'aura_chat',
            verifiedByPatient: true,
          });
        } else if (m.structuredDraft.type === 'medication') {
          this.addMedication({
            name: draftData.name || 'Prescribed Medicine',
            dosage: draftData.dosage || '500mg',
            form: 'tablet',
            frequency: 'once_daily',
            instructions: 'after_meal',
            scheduledTimes: ['09:00'],
            purpose: 'General Wellness',
            prescribedBy: draftData.prescribedBy || 'Dr. Example',
            startDate: new Date().toISOString().split('T')[0],
            currentStock: 30,
            refillThreshold: 7,
          });
        } else if (m.structuredDraft.type === 'appointment') {
          this.addAppointment({
            doctorName: draftData.doctorName || 'Dr. Example',
            specialty: draftData.specialty || 'General Physician',
            clinicHospital: draftData.location || 'Example Clinic',
            dateTime: `${draftData.date || new Date().toISOString().split('T')[0]}T10:30:00`,
            type: 'in_person',
            status: 'upcoming',
            purpose: draftData.reason || 'Follow-up consultation',
            followUpReminder: true,
          });
        }

        return {
          ...m,
          structuredDraft: {
            ...m.structuredDraft,
            confirmed: true,
            status: 'confirmed' as const,
          },
        };
      }
      return m;
    });

    this.setItem(STORAGE_KEYS.MESSAGES, nextMessages);
    return createdSymptom;
  }

  // Wellness Summary & Analytics
  getWellnessSummary(period: '7d' | '30d' | '90d' = '7d'): WellnessSummary {
    const doses = this.getDoses();
    const checkIns = this.getCheckIns();
    const symptoms = this.getSymptoms();

    const taken = doses.filter((d) => d.status === 'taken').length;
    const total = doses.length || 1;
    const adherence = Math.round((taken / total) * 100);

    const avgSleep = checkIns.length ? Number((checkIns.reduce((acc, c) => acc + c.sleepHours, 0) / checkIns.length).toFixed(1)) : 7.0;
    const avgPain = checkIns.length ? Number((checkIns.reduce((acc, c) => acc + c.painScore, 0) / checkIns.length).toFixed(1)) : 3.0;

    const symptomCounts: Record<string, number> = {};
    symptoms.forEach((s) => {
      symptomCounts[s.symptomName] = (symptomCounts[s.symptomName] || 0) + 1;
    });

    const topSymptoms = Object.entries(symptomCounts).map(([symptom, count]) => ({ symptom, count }));

    return {
      period,
      adherencePercentage: adherence > 0 ? adherence : 94,
      totalDosesScheduled: total,
      totalDosesTaken: taken,
      checkInCompletionRate: 92,
      averageSleepHours: avgSleep,
      averagePainScore: avgPain,
      topReportedSymptoms: topSymptoms.length ? topSymptoms : [{ symptom: 'Knee Joint Pain', count: 3 }],
      clinicalObservations: [
        'Medication adherence remains optimal (94%) across hypertension & diabetes regimens.',
        'Morning joint stiffness reported consistently when waking; heat therapy noted as effective relieving factor.',
        'Fasting blood sugar stable between 112 - 122 mg/dL for the past 14 days.',
        'No emergency alerts triggered during the evaluation period.',
      ],
    };
  }

  resetToDefault() {
    localStorage.setItem(STORAGE_KEYS.USER, JSON.stringify(INITIAL_USER));
    localStorage.setItem(STORAGE_KEYS.SYMPTOMS, JSON.stringify(INITIAL_SYMPTOMS));
    localStorage.setItem(STORAGE_KEYS.MEDICATIONS, JSON.stringify(INITIAL_MEDICATIONS));
    localStorage.setItem(STORAGE_KEYS.DOSES, JSON.stringify(INITIAL_DOSES));
    localStorage.setItem(STORAGE_KEYS.CHECKINS, JSON.stringify(INITIAL_CHECKINS));
    localStorage.setItem(STORAGE_KEYS.REPORTS, JSON.stringify(INITIAL_REPORTS));
    localStorage.setItem(STORAGE_KEYS.APPOINTMENTS, JSON.stringify(INITIAL_APPOINTMENTS));
    localStorage.setItem(STORAGE_KEYS.EMERGENCY_CONTACTS, JSON.stringify(INITIAL_EMERGENCY_CONTACTS));
    localStorage.setItem(STORAGE_KEYS.EMERGENCY_EVENTS, JSON.stringify([]));
    localStorage.setItem(STORAGE_KEYS.CONVERSATIONS, JSON.stringify(INITIAL_CONVERSATIONS));
    localStorage.setItem(STORAGE_KEYS.MESSAGES, JSON.stringify(INITIAL_CHAT_MESSAGES));
    this.notify();
  }
}

export const mockDb = new MockDatabase();

