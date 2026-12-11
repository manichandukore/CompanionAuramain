import crypto from 'node:crypto';
import { serverConfig } from './config.ts';

export interface UserRecord {
  id: string;
  name: string;
  email: string;
  phone: string;
  age: number;
  gender: string;
  city: string;
  bloodGroup?: string;
  primaryCaregiver?: {
    name: string;
    relationship: string;
    phone: string;
    status: 'active' | 'pending';
  };
  primaryDoctor?: {
    name: string;
    specialty: string;
    clinic: string;
    phone: string;
  };
  preferences: {
    fontSize: 'normal' | 'large' | 'extra-large';
    highContrast: boolean;
    voiceHints: boolean;
    smsNotifications: boolean;
    whatsappAlerts: boolean;
    emailSummary: boolean;
    caregiverSync: boolean;
    timezone?: string;
    wakeWordEnabled?: boolean;
    wakePhrase?: string;
    autoVoiceResponse?: boolean;
    autoSubmitVoice?: boolean;
    voiceSilenceTimeoutMs?: number;
    snoozeIntervalMinutes?: number;
    soundNotificationsEnabled?: boolean;
    browserNotificationsEnabled?: boolean;
  };
}

export interface UserAccount {
  user: UserRecord;
  passwordSalt: string;
  passwordHash: string;
  symptoms: Array<Record<string, any>>;
  medications: Array<Record<string, any>>;
  doses: Array<Record<string, any>>;
  checkIns: Array<Record<string, any>>;
  reports: Array<Record<string, any>>;
  appointments: Array<Record<string, any>>;
  emergencyContacts: Array<Record<string, any>>;
  emergencyEvents: Array<Record<string, any>>;
  conversations: Array<Record<string, any>>;
  messages: Array<Record<string, any>>;
  notifications: Array<Record<string, any>>;
  pendingActions: Map<string, Record<string, any>>;
}

function hashPassword(password: string, salt?: string): { salt: string; hash: string } {
  const actualSalt = salt || crypto.randomBytes(16).toString('hex');
  const hash = crypto.scryptSync(password, actualSalt, 64).toString('hex');
  return { salt: actualSalt, hash };
}

export function verifyPassword(password: string, salt: string, expectedHash: string): boolean {
  try {
    const computed = crypto.scryptSync(password, salt, 64);
    const expected = Buffer.from(expectedHash, 'hex');
    if (computed.length !== expected.length) return false;
    return crypto.timingSafeEqual(computed, expected);
  } catch {
    return false;
  }
}

export function signAuthToken(userId: string): string {
  const header = Buffer.from(JSON.stringify({ alg: 'HS256', typ: 'JWT' })).toString('base64url');
  const nowSec = Math.floor(Date.now() / 1000);
  const expSec = nowSec + Math.max(5, serverConfig.accessTokenExpireMinutes) * 60;
  const payload = Buffer.from(JSON.stringify({ sub: userId, iat: nowSec, exp: expSec })).toString('base64url');
  const signature = crypto
    .createHmac('sha256', serverConfig.jwtSecret)
    .update(`${header}.${payload}`)
    .digest('base64url');
  return `${header}.${payload}.${signature}`;
}

export function verifyAuthToken(token: string): { userId: string } | null {
  try {
    const parts = token.split('.');
    if (parts.length !== 3) return null;
    const [header, payload, sig] = parts;
    const expectedSig = crypto
      .createHmac('sha256', serverConfig.jwtSecret)
      .update(`${header}.${payload}`)
      .digest('base64url');

    const sigBuf = Buffer.from(sig);
    const expBuf = Buffer.from(expectedSig);
    if (sigBuf.length !== expBuf.length || !crypto.timingSafeEqual(sigBuf, expBuf)) {
      return null;
    }

    const decoded = JSON.parse(Buffer.from(payload, 'base64url').toString('utf8')) as {
      sub?: string;
      exp?: number;
    };
    if (!decoded.sub || typeof decoded.exp !== 'number') return null;
    if (decoded.exp < Math.floor(Date.now() / 1000)) return null;
    return { userId: decoded.sub };
  } catch {
    return null;
  }
}

function getSlotForTime(timeStr: string): 'morning' | 'afternoon' | 'evening' | 'night' {
  const hour = Number.parseInt((timeStr || '09:00').split(':')[0] || '9', 10);
  if (hour < 12) return 'morning';
  if (hour < 17) return 'afternoon';
  if (hour < 20) return 'evening';
  return 'night';
}

function createSeedAccount(overrides?: Partial<UserRecord>, password = 'Demo-Only-Change-Me!'): UserAccount {
  const today = new Date().toISOString().slice(0, 10);
  const { salt, hash } = hashPassword(password);

  const user: UserRecord = {
    id: overrides?.id || 'usr_demo_user_01',
    name: overrides?.name || 'Demo User',
    email: overrides?.email || 'senior@example.com',
    phone: overrides?.phone || '+91 00000 00000',
    age: overrides?.age ?? 68,
    gender: overrides?.gender || 'Female',
    city: overrides?.city || 'New Delhi',
    bloodGroup: overrides?.bloodGroup || 'B+',
    primaryCaregiver: overrides?.primaryCaregiver || {
      name: 'Caregiver Example',
      relationship: 'Son',
      phone: '+91 00000 00001',
      status: 'active',
    },
    primaryDoctor: overrides?.primaryDoctor || {
      name: 'Dr. Example',
      specialty: 'Senior Geriatrician & Cardiologist',
      clinic: 'Example Clinic',
      phone: '+91 00000 00003',
    },
    preferences: {
      fontSize: 'normal',
      highContrast: false,
      voiceHints: true,
      smsNotifications: true,
      whatsappAlerts: true,
      emailSummary: true,
      caregiverSync: true,
      timezone: 'Asia/Kolkata',
      wakeWordEnabled: false,
      wakePhrase: 'Hey Siri',
      autoVoiceResponse: true,
      autoSubmitVoice: true,
      voiceSilenceTimeoutMs: 1400,
      ...(overrides?.preferences || {}),
    },
  };

  return {
    user,
    passwordSalt: salt,
    passwordHash: hash,
    symptoms: [
      {
        id: 'sym_knee_r_01',
        regionId: 'knee-r',
        regionName: 'Right Knee',
        anatomicalSide: 'right',
        symptomName: 'Right Knee Joint Pain',
        painScore: 6,
        painType: 'dull-ache',
        onsetDuration: '3 days',
        frequency: 'on-movement',
        status: 'monitoring',
        aggravatingFactors: 'Stair climbing, morning movement',
        relievingFactors: 'Warm compress application, rest',
        notes: 'Reported pain on medial compartment when ascending stairs.',
        loggedAt: new Date(Date.now() - 3 * 86400000).toISOString(),
        source: 'aura_chat',
        verifiedByPatient: true,
      },
      {
        id: 'sym_lumbar_02',
        regionId: 'lumbar',
        regionName: 'Lower Back / Lumbar',
        anatomicalSide: 'midline',
        symptomName: 'Lower Back Morning Stiffness',
        painScore: 7,
        painType: 'stiffness',
        onsetDuration: '1 week',
        frequency: 'morning-only',
        status: 'attention',
        aggravatingFactors: 'Prolonged sitting, bending forward',
        relievingFactors: 'Gentle lumbar stretches',
        notes: 'Flagged for Dr. Example review.',
        loggedAt: new Date(Date.now() - 7 * 86400000).toISOString(),
        source: 'manual_entry',
        verifiedByPatient: true,
      },
      {
        id: 'sym_shoulder_l_03',
        regionId: 'shoulder-l',
        regionName: 'Left Shoulder',
        anatomicalSide: 'left',
        symptomName: 'Shoulder Impingement Soreness',
        painScore: 2,
        painType: 'throbbing',
        onsetDuration: '2 weeks ago',
        frequency: 'intermittent',
        status: 'resolved',
        aggravatingFactors: 'Reaching top shelf',
        relievingFactors: 'Physiotherapy exercises',
        notes: 'Full range of motion restored following gentle therapy.',
        loggedAt: new Date(Date.now() - 14 * 86400000).toISOString(),
        resolvedAt: new Date(Date.now() - 2 * 86400000).toISOString(),
        source: 'check_in',
        verifiedByPatient: true,
      },
    ],
    medications: [
      {
        id: 'med_telmisartan_01',
        name: 'Telmisartan 40mg',
        dosage: '1 tablet (40mg)',
        form: 'tablet',
        frequency: 'once_daily',
        instructions: 'with_meal',
        purpose: 'Blood pressure maintenance',
        prescribedBy: 'Dr. Example',
        startDate: '2024-01-10',
        scheduledTimes: ['13:00'],
        currentStock: 18,
        refillThreshold: 5,
        colorTag: '#285F9C',
        notes: 'Take with or immediately after lunch.',
      },
      {
        id: 'med_glimepiride_02',
        name: 'Glimepiride 1mg',
        dosage: '1 tablet (1mg)',
        form: 'tablet',
        frequency: 'once_daily',
        instructions: 'before_meal',
        purpose: 'Type 2 Diabetes Glycemic Control',
        prescribedBy: 'Dr. Example',
        startDate: '2023-11-15',
        scheduledTimes: ['08:30'],
        currentStock: 24,
        refillThreshold: 7,
        colorTag: '#126545',
        notes: 'Take 15-30 minutes before breakfast.',
      },
      {
        id: 'med_calcium_03',
        name: 'Shelcal 500 (Calcium + Vit D3)',
        dosage: '1 tablet (500mg)',
        form: 'tablet',
        frequency: 'once_daily',
        instructions: 'after_meal',
        purpose: 'Bone density support & Joint health',
        prescribedBy: 'Dr. Example',
        startDate: '2024-02-01',
        scheduledTimes: ['20:30'],
        currentStock: 12,
        refillThreshold: 5,
        colorTag: '#3B8664',
        notes: 'Take after dinner with warm water.',
      },
      {
        id: 'med_atorvastatin_04',
        name: 'Atorvastatin 10mg',
        dosage: '1 tablet (10mg)',
        form: 'tablet',
        frequency: 'once_daily',
        instructions: 'after_meal',
        purpose: 'Cholesterol & lipid management',
        prescribedBy: 'Dr. Example',
        startDate: '2023-08-20',
        scheduledTimes: ['21:00'],
        currentStock: 4,
        refillThreshold: 6,
        colorTag: '#B87A28',
        notes: 'Low stock warning! Refill order recommended.',
      },
    ],
    doses: [
      {
        id: 'dose_01',
        medicationId: 'med_glimepiride_02',
        medicationName: 'Glimepiride 1mg',
        dosage: '1 tablet',
        scheduledTime: '08:30',
        scheduledSlot: 'morning',
        instructions: 'before_meal',
        status: 'taken',
        takenAt: `${today}T08:35:00.000Z`,
        date: today,
      },
      {
        id: 'dose_02',
        medicationId: 'med_telmisartan_01',
        medicationName: 'Telmisartan 40mg',
        dosage: '1 tablet',
        scheduledTime: '13:00',
        scheduledSlot: 'afternoon',
        instructions: 'with_meal',
        status: 'pending',
        date: today,
      },
      {
        id: 'dose_03',
        medicationId: 'med_calcium_03',
        medicationName: 'Shelcal 500 (Calcium + Vit D3)',
        dosage: '1 tablet',
        scheduledTime: '20:30',
        scheduledSlot: 'night',
        instructions: 'after_meal',
        status: 'pending',
        date: today,
      },
      {
        id: 'dose_04',
        medicationId: 'med_atorvastatin_04',
        medicationName: 'Atorvastatin 10mg',
        dosage: '1 tablet',
        scheduledTime: '21:00',
        scheduledSlot: 'night',
        instructions: 'after_meal',
        status: 'pending',
        date: today,
      },
    ],
    checkIns: [
      {
        id: 'chk_today',
        date: today,
        timestamp: new Date().toISOString(),
        timeOfDay: 'morning',
        mood: 'good',
        sleepHours: 7,
        sleepQuality: 'sound',
        energyLevel: 'normal',
        painScore: 3,
        painLocation: 'Right Knee',
        systolicBP: 128,
        diastolicBP: 82,
        bloodSugar: 118,
        bloodSugarType: 'fasting',
        weightKg: 64.5,
        symptomNotes: 'Knee feels slightly stiff on waking, better after warm bath.',
        medsTakenConfirmed: true,
        waterGlasses: 5,
      },
      {
        id: 'chk_yesterday',
        date: new Date(Date.now() - 86400000).toISOString().slice(0, 10),
        timestamp: new Date(Date.now() - 86400000).toISOString(),
        timeOfDay: 'morning',
        mood: 'neutral',
        sleepHours: 6.5,
        sleepQuality: 'interrupted',
        energyLevel: 'normal',
        painScore: 4,
        painLocation: 'Right Knee',
        systolicBP: 130,
        diastolicBP: 84,
        bloodSugar: 122,
        bloodSugarType: 'fasting',
        weightKg: 64.6,
        symptomNotes: 'Woke up at 3 AM once, otherwise calm morning.',
        medsTakenConfirmed: true,
        waterGlasses: 6,
      },
    ],
    reports: [
      {
        id: 'rep_lipid_01',
        title: 'Comprehensive Metabolic & Lipid Panel',
        category: 'blood_test',
        date: '2024-10-18',
        labName: 'Dr. Lal PathLabs, Green Park',
        doctorName: 'Dr. Example',
        fileName: 'lipid_metabolic_panel_oct2024.pdf',
        fileSize: '1.4 MB',
        fileType: 'pdf',
        extractionStatus: 'completed',
        uploadedAt: '2024-10-19T09:30:00.000Z',
        summaryNote: 'Fasting glucose and HbA1c well managed. LDL slightly elevated, monitored with current statin regimen.',
        ocrRawText: 'HbA1c 6.6% (<7.0), Fasting Blood Sugar 116 mg/dL, LDL 132 mg/dL, HDL 48 mg/dL, eGFR 72.',
        extractedValues: [
          { name: 'HbA1c (Glycated Hemoglobin)', value: 6.6, unit: '%', referenceRange: '< 7.0', status: 'normal' },
          { name: 'Fasting Blood Sugar', value: 116, unit: 'mg/dL', referenceRange: '70 - 110', status: 'high' },
          { name: 'Total Cholesterol', value: 205, unit: 'mg/dL', referenceRange: '< 200', status: 'high' },
          { name: 'LDL Cholesterol', value: 132, unit: 'mg/dL', referenceRange: '< 100', status: 'high' },
          { name: 'HDL Cholesterol', value: 48, unit: 'mg/dL', referenceRange: '> 40', status: 'normal' },
        ],
      },
    ],
    appointments: [
      {
        id: 'apt_mehra_01',
        doctorName: 'Dr. Example',
        specialty: 'Senior Geriatrician & Cardiologist',
        clinicHospital: 'Max Super Speciality Hospital, Saket, New Delhi',
        dateTime: new Date(Date.now() + 3 * 86400000).toISOString(),
        type: 'in_person',
        status: 'upcoming',
        purpose: 'Quarterly geriatric wellness review & Blood pressure medication titration',
        followUpReminder: true,
        notes: 'Bring last 30 days blood pressure logs and fasting blood sugar diary.',
      },
      {
        id: 'apt_eye_02',
        doctorName: 'Dr. Radhika Grover',
        specialty: 'Ophthalmologist (Retina Specialist)',
        clinicHospital: 'Centre for Sight, New Delhi',
        dateTime: new Date(Date.now() + 12 * 86400000).toISOString(),
        type: 'in_person',
        status: 'upcoming',
        purpose: 'Annual diabetic retinopathy screening & dilated fundus examination',
        followUpReminder: true,
        notes: 'Caregiver companion recommended.',
      },
    ],
    emergencyContacts: [
      {
        id: 'emg_01',
        name: 'Caregiver Example',
        relationship: 'Son (Primary Caregiver)',
        phone: '+91 00000 00001',
        email: 'rahul.sharma@example.com',
        altPhone: '+91 11 2689 4432',
        isPrimary: true,
        address: 'New Delhi (Lives 15 mins away)',
        canReceiveSOS: true,
        whatsappEnabled: true,
      },
      {
        id: 'emg_02',
        name: 'Pooja Sharma Verma',
        relationship: 'Daughter',
        phone: '+91 99203 11223',
        email: 'pooja.verma@example.com',
        isPrimary: false,
        address: 'Vasant Vihar, New Delhi',
        canReceiveSOS: true,
        whatsappEnabled: true,
      },
      {
        id: 'emg_04',
        name: 'Delhi Emergency Ambulance (CATs)',
        relationship: 'Ambulance Service',
        phone: '102',
        altPhone: '112',
        isPrimary: false,
        address: 'Emergency Response Centre',
        canReceiveSOS: true,
        whatsappEnabled: false,
      },
    ],
    emergencyEvents: [],
    conversations: [
      {
        id: 'conv_today',
        title: 'Right knee discomfort and stairs',
        lastMessageSnippet: 'Entry synchronized into your wellness log.',
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
      },
    ],
    messages: [
      {
        id: 'msg_01',
        conversationId: 'conv_today',
        sender: 'aura',
        content: `Namaste ${user.name.split(' ')[0]} ji! I am Aura, your Senior Sathi clinical wellness companion. How are you feeling today?`,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      },
    ],
    notifications: [
      {
        id: 'notif_01',
        title: 'Afternoon Medication Upcoming',
        message: 'Telmisartan 40mg (1 tablet) is scheduled at 1:00 PM with meal.',
        category: 'medication',
        isRead: false,
        actionUrl: '/medications',
        createdAt: new Date().toISOString(),
      },
      {
        id: 'notif_02',
        title: 'Low Refill Alert: Atorvastatin 10mg',
        message: 'Only 4 tablets remaining (refill threshold: 6).',
        category: 'refill',
        isRead: false,
        actionUrl: '/medications',
        createdAt: new Date().toISOString(),
      },
    ],
    pendingActions: new Map(),
  };
}

class ServerStore {
  private accountsById = new Map<string, UserAccount>();
  private accountIdByEmail = new Map<string, string>();
  private revokedTokens = new Set<string>();

  constructor() {
    const demo = createSeedAccount();
    this.accountsById.set(demo.user.id, demo);
    this.accountIdByEmail.set(demo.user.email.toLowerCase(), demo.user.id);
  }

  getById(userId: string): UserAccount | undefined {
    return this.accountsById.get(userId);
  }

  findByIdentifier(identifier: string): UserAccount | undefined {
    const norm = identifier.trim().toLowerCase();
    const byEmailId = this.accountIdByEmail.get(norm);
    if (byEmailId) return this.accountsById.get(byEmailId);
    for (const acc of this.accountsById.values()) {
      if (acc.user.phone.replace(/\s+/g, '') === identifier.replace(/\s+/g, '')) {
        return acc;
      }
    }
    return undefined;
  }

  register(payload: {
    name: string;
    email: string;
    phone: string;
    age: number;
    gender: string;
    city: string;
    password: string;
    caregiverName?: string;
    caregiverPhone?: string;
  }): UserAccount {
    const emailNorm = payload.email.trim().toLowerCase();
    if (this.accountIdByEmail.has(emailNorm)) {
      throw new Error('An account with this email already exists.');
    }
    const id = `usr_${crypto.randomBytes(6).toString('hex')}`;
    const acc = createSeedAccount(
      {
        id,
        name: payload.name.trim(),
        email: emailNorm,
        phone: payload.phone.trim(),
        age: payload.age,
        gender: payload.gender.trim() || 'Not specified',
        city: payload.city.trim(),
        primaryCaregiver: payload.caregiverName
          ? {
              name: payload.caregiverName.trim(),
              relationship: 'Family Member',
              phone: (payload.caregiverPhone || '').trim(),
              status: 'active',
            }
          : undefined,
      },
      payload.password
    );
    this.accountsById.set(id, acc);
    this.accountIdByEmail.set(emailNorm, id);
    return acc;
  }

  revokeToken(token: string) {
    this.revokedTokens.add(token);
  }

  isTokenRevoked(token: string): boolean {
    return this.revokedTokens.has(token);
  }

  syncTodayDoses(acc: UserAccount) {
    const today = new Date().toISOString().slice(0, 10);
    const existingKeys = new Set(acc.doses.map((d) => `${d.medicationId}__${d.scheduledTime}`));
    for (const med of acc.medications) {
      const times: string[] = Array.isArray(med.scheduledTimes) ? med.scheduledTimes : [];
      for (const t of times) {
        const key = `${med.id}__${t}`;
        if (!existingKeys.has(key)) {
          acc.doses.push({
            id: `dose_${crypto.randomBytes(4).toString('hex')}`,
            medicationId: med.id,
            medicationName: med.name,
            dosage: med.dosage,
            scheduledTime: t,
            scheduledSlot: getSlotForTime(t),
            instructions: med.instructions || 'after_meal',
            status: 'pending',
            date: today,
          });
        }
      }
    }
  }

  buildWellnessSummary(acc: UserAccount, period: '7d' | '30d' | '90d' = '7d') {
    const totalDosesScheduled = acc.doses.length;
    const totalDosesTaken = acc.doses.filter((d) => d.status === 'taken').length;
    const adherencePercentage =
      totalDosesScheduled > 0 ? Math.round((totalDosesTaken / totalDosesScheduled) * 100) : 100;

    const avgSleep =
      acc.checkIns.length > 0
        ? Number((acc.checkIns.reduce((s, c) => s + Number(c.sleepHours || 0), 0) / acc.checkIns.length).toFixed(1))
        : 7.0;

    const activeSymptoms = acc.symptoms.filter((s) => s.status !== 'resolved');
    const avgPain =
      activeSymptoms.length > 0
        ? Number((activeSymptoms.reduce((s, c) => s + Number(c.painScore || 0), 0) / activeSymptoms.length).toFixed(1))
        : 0;

    return {
      period,
      adherencePercentage,
      totalDosesScheduled,
      totalDosesTaken,
      checkInCompletionRate: acc.checkIns.length > 0 ? 92 : 0,
      averageSleepHours: avgSleep,
      averagePainScore: avgPain,
      topReportedSymptoms: acc.symptoms.slice(0, 5).map((s) => ({
        symptom: String(s.symptomName || s.regionName),
        count: 1,
      })),
      clinicalObservations: [
        `Medication adherence today is ${adherencePercentage}% (${totalDosesTaken}/${totalDosesScheduled} doses taken).`,
        `Average reported sleep is ${avgSleep} hours across recent check-ins.`,
        activeSymptoms.length > 0
          ? `${activeSymptoms.length} active body-map symptom(s) currently tracked for clinical follow-up.`
          : 'No active pain symptoms logged on the body map.',
      ],
    };
  }

  buildDailySummary(acc: UserAccount) {
    const today = new Date().toISOString().slice(0, 10);
    const todayLabel = new Date().toLocaleDateString('en-IN', {
      weekday: 'short',
      day: 'numeric',
      month: 'short',
      year: 'numeric',
    });

    const dosesTotal = acc.doses.length;
    const dosesTaken = acc.doses.filter((d) => d.status === 'taken').length;
    const dosesMissed = acc.doses.filter((d) => d.status === 'missed').length;
    const dosesUpcoming = acc.doses.filter((d) => d.status === 'pending' || d.status === 'snoozed').length;
    const activePains = acc.symptoms.filter((s) => s.status !== 'resolved');
    const newPainsToday = acc.symptoms.filter((s) => String(s.loggedAt || '').startsWith(today)).length;
    const resolvedToday = acc.symptoms.filter((s) => String(s.resolvedAt || '').startsWith(today)).length;
    const checkinsToday = acc.checkIns.filter((c) => c.date === today).length;
    const reportsAddedToday = acc.reports.filter((r) => String(r.uploadedAt || '').startsWith(today)).length;
    const appointmentsToday = acc.appointments.filter((a) => String(a.dateTime || '').startsWith(today)).length;
    const sosEventsToday = acc.emergencyEvents.filter((e) => String(e.timestamp || '').startsWith(today)).length;

    const eligibleEmailContacts = acc.emergencyContacts
      .filter((c) => typeof c.email === 'string' && c.email.trim().includes('@'))
      .map((c) => ({
        id: c.id,
        name: c.name,
        relationship: c.relationship,
        email: c.email.trim(),
        phone: c.phone,
        isPrimary: Boolean(c.isPrimary),
      }));

    const headline = `${dosesTaken}/${dosesTotal} doses taken • ${activePains.length} active symptom(s) • ${sosEventsToday} SOS alert(s)`;

    const sections = [
      {
        category: 'medications',
        title: 'Medication Adherence',
        status: dosesMissed > 0 ? 'attention' : 'good',
        summaryLine: `${dosesTaken} of ${dosesTotal} scheduled doses taken today`,
        items: acc.doses.map(
          (d) => `${d.medicationName} (${d.dosage}) at ${d.scheduledTime} — ${String(d.status).toUpperCase()}`
        ),
      },
      {
        category: 'symptoms',
        title: 'Body Map & Symptoms',
        status: activePains.some((p) => Number(p.painScore) >= 7) ? 'attention' : 'info',
        summaryLine: `${activePains.length} active symptom(s) currently tracked`,
        items:
          activePains.length > 0
            ? activePains.map((p) => `${p.symptomName} (${p.regionName}) — Pain ${p.painScore}/10 [${p.status}]`)
            : ['No active pain symptoms reported today.'],
      },
      {
        category: 'checkins',
        title: 'Daily Vitals & Check-In',
        status: checkinsToday > 0 ? 'good' : 'info',
        summaryLine: checkinsToday > 0 ? 'Morning wellness check-in completed' : 'No check-in logged yet today',
        items: acc.checkIns.slice(0, 1).map(
          (c) =>
            `Mood: ${c.mood}, Sleep: ${c.sleepHours}h, BP: ${c.systolicBP ?? '--'}/${c.diastolicBP ?? '--'}, Sugar: ${c.bloodSugar ?? '--'} mg/dL`
        ),
      },
    ];

    const plainTextSummary = [
      `Daily Health Summary for ${acc.user.name} (${todayLabel})`,
      headline,
      '',
      ...sections.flatMap((s) => [`${s.title}: ${s.summaryLine}`, ...s.items.map((i) => `  - ${i}`), '']),
    ].join('\n');

    return {
      summaryDate: today,
      summaryDateLabel: todayLabel,
      generatedAt: new Date().toISOString(),
      elderName: acc.user.name,
      elderPhone: acc.user.phone,
      elderCity: acc.user.city,
      headline,
      plainTextSummary,
      metrics: {
        dosesTotal,
        dosesTaken,
        dosesUpcoming,
        dosesMissed,
        medicationsAddedToday: 0,
        checkinsToday,
        newPainsToday,
        painChangesToday: 0,
        painsResolvedToday: resolvedToday,
        activePainsTotal: activePains.length,
        reportsAddedToday,
        reportUpdatesToday: 0,
        appointmentsToday,
        chatMessagesToday: acc.messages.length,
        chatbotActionsToday: 0,
        sosEventsToday,
      },
      sections,
      eligibleEmailContacts,
    };
  }
}

export const store = new ServerStore();
