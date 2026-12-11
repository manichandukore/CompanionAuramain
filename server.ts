import crypto from 'node:crypto';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import express from 'express';
import type { Request, Response, NextFunction } from 'express';
import multer from 'multer';
import { serverConfig, getIntegrationStatus } from './server/config.ts';
import { store, signAuthToken, verifyAuthToken, verifyPassword } from './server/store.ts';
import type { UserAccount } from './server/store.ts';
import {
  generateAuraReply,
  isExplicitEndIntent,
  transcribeWithGroqWhisper,
  detectLanguage,
} from './server/services/groq.ts';
import { isGeminiConfigured, synthesizeWithGeminiTts, transcribeWithGemini } from './server/services/gemini.ts';
import { synthesizeWithSarvam, transcribeWithSarvam } from './server/services/sarvam.ts';
import { synthesizeMultilingualTts } from './server/services/tts.ts';
import { sendCaregiverPainAlertEmail, sendSosEmailAlert, sendDailySummaryEmail } from './server/services/brevo.ts';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

interface AuthenticatedRequest extends Request {
  account?: UserAccount;
  authToken?: string;
}

const upload = multer({
  storage: multer.memoryStorage(),
  limits: { fileSize: 10 * 1024 * 1024 },
});

function sanitizeString(value: unknown, maxLen = 500): string {
  if (typeof value !== 'string') return '';
  return value.trim().slice(0, maxLen);
}

function requireAuth(req: AuthenticatedRequest, res: Response, next: NextFunction): void {
  const header = req.headers.authorization || '';
  const match = header.match(/^Bearer\s+(.+)$/i);
  const token = match?.[1]?.trim();
  if (!token || store.isTokenRevoked(token)) {
    res.status(401).json({ error: 'Authentication required' });
    return;
  }
  const verified = verifyAuthToken(token);
  if (!verified) {
    res.status(401).json({ error: 'Invalid or expired session token' });
    return;
  }
  const account = store.getById(verified.userId);
  if (!account) {
    res.status(401).json({ error: 'User account not found' });
    return;
  }
  req.account = account;
  req.authToken = token;
  next();
}

function buildAuraContext(acc: UserAccount) {
  return {
    user: acc.user,
    medications: acc.medications as any,
    todayDoses: acc.doses as any,
    symptoms: acc.symptoms as any,
    appointments: acc.appointments as any,
    reports: acc.reports as any,
    emergencyContacts: acc.emergencyContacts as any,
    latestCheckIn: acc.checkIns[0] as any,
  };
}

async function dispatchAuraEmergencySos(acc: UserAccount, triggerMessage: string) {
  const sosContacts = acc.emergencyContacts.filter((c) => c.canReceiveSOS && c.email);
  const dispatchResults = await Promise.all(
    sosContacts.map((c) =>
      sendSosEmailAlert({
        elderName: acc.user.name,
        elderPhone: acc.user.phone,
        elderAddress: acc.user.city,
        contactName: c.name,
        contactEmail: c.email,
        notes: `Automatic emergency SOS triggered via Aura voice/chat: "${triggerMessage.slice(0, 220)}"`,
      })
    )
  );

  const sosEventId = `sos_${crypto.randomBytes(4).toString('hex')}`;
  acc.emergencyEvents.unshift({
    id: sosEventId,
    timestamp: new Date().toISOString(),
    triggeredBy: `${acc.user.name} (Aura Auto-SOS)`,
    status: 'active',
    notifiedContacts: sosContacts.map((c) => c.name),
    notes: `Aura detected acute emergency: "${triggerMessage.slice(0, 220)}"`,
    emailDispatch: dispatchResults,
  });

  acc.notifications.unshift({
    id: `notif_${crypto.randomBytes(4).toString('hex')}`,
    title: 'Aura Auto-SOS Email Dispatched',
    message: `Emergency alert triggered for ${sosContacts.length} contact(s).`,
    category: 'emergency',
    isRead: false,
    actionUrl: '/emergency',
    createdAt: new Date().toISOString(),
  });

  const sentCount = dispatchResults.filter((r) => r.status === 'sent').length;
  return {
    type: 'sos',
    id: sosEventId,
    name: JSON.stringify({
      sosEventId,
      alertLevel: 'emergency',
      reportedProblem: triggerMessage.slice(0, 220),
      deliveryMode: sentCount > 0 ? 'live_brevo' : 'simulated',
      emailedContacts: sosContacts.map((c, idx) => ({
        name: c.name,
        email: c.email,
        phone: c.phone,
        relationship: c.relationship,
        status: dispatchResults[idx]?.status || 'simulated',
      })),
    }),
  };
}

async function dispatchAuraCaregiverPainAlert(
  acc: UserAccount,
  triggerMessage: string,
  symptomDraft: Record<string, unknown>
) {
  const withEmail = acc.emergencyContacts.filter((c) => Boolean(c.email));
  const sonOrPrimary = withEmail.filter(
    (c) => /son/i.test(String(c.relationship || '')) || Boolean(c.isPrimary)
  );
  const targetContacts = sonOrPrimary.length > 0 ? sonOrPrimary : withEmail.slice(0, 2);

  const symptomName = String(symptomDraft.symptomName || 'Reported Pain / Discomfort');
  const regionName = String(symptomDraft.regionName || 'General Health');
  const painScore = Number(symptomDraft.painScore || 5);
  const latest = acc.checkIns[0];
  const vitalsSummary = latest
    ? `BP ${latest.systolicBP ?? '--'}/${latest.diastolicBP ?? '--'} mmHg, Sugar ${latest.bloodSugar ?? '--'} mg/dL, Sleep ${latest.sleepHours ?? '--'}h`
    : 'No recent check-in recorded';
  const medicationsSummary = acc.medications
    .slice(0, 4)
    .map((m) => `${m.name} (${m.dosage})`)
    .join(', ');

  const dispatchResults = await Promise.all(
    targetContacts.map((c) =>
      sendCaregiverPainAlertEmail({
        elderName: acc.user.name,
        elderPhone: acc.user.phone,
        elderAddress: acc.user.city,
        contactName: c.name,
        contactEmail: c.email,
        symptomName,
        regionName,
        painScore,
        reportedMessage: triggerMessage.slice(0, 300),
        vitalsSummary,
        medicationsSummary,
      })
    )
  );

  const alertId = `care_${crypto.randomBytes(4).toString('hex')}`;
  acc.notifications.unshift({
    id: `notif_${crypto.randomBytes(4).toString('hex')}`,
    title: `Health Email Sent: ${symptomName}`,
    message: `Aura automatically emailed ${targetContacts.map((c) => c.name).join(', ') || 'family caregiver'} about ${symptomName} (${painScore}/10).`,
    category: 'symptom',
    isRead: false,
    actionUrl: '/body-map',
    createdAt: new Date().toISOString(),
  });

  const sentCount = dispatchResults.filter((r) => r.status === 'sent').length;
  return {
    type: 'caregiver_alert',
    id: alertId,
    name: JSON.stringify({
      alertId,
      alertLevel: painScore >= 7 ? 'high_pain' : 'pain_update',
      symptomName,
      regionName,
      painScore,
      reportedProblem: triggerMessage.slice(0, 220),
      deliveryMode: sentCount > 0 ? 'live_brevo' : 'simulated',
      emailedContacts: targetContacts.map((c, idx) => ({
        name: c.name,
        email: c.email,
        phone: c.phone,
        relationship: c.relationship,
        status: dispatchResults[idx]?.status || 'simulated',
      })),
    }),
  };
}

function createApiRouter() {
  const router = express.Router();

  // --- Health & Diagnostics (public status without exposing secrets) ---
  router.get('/health', (_req, res) => {
    res.json({
      status: 'ok',
      service: serverConfig.appName,
      integrations: getIntegrationStatus(),
      timestamp: new Date().toISOString(),
    });
  });

  // --- Authentication ---
  router.post('/auth/login', (req, res) => {
    const identifier = sanitizeString(req.body?.identifier, 200);
    const password = typeof req.body?.password === 'string' ? req.body.password : '';
    if (!identifier || !password) {
      res.status(400).json({ error: 'Identifier and password are required.' });
      return;
    }

    const account = store.findByIdentifier(identifier);
    if (!account || !verifyPassword(password, account.passwordSalt, account.passwordHash)) {
      res.status(401).json({ error: 'Invalid credentials.' });
      return;
    }

    const token = signAuthToken(account.user.id);
    res.json({ user: account.user, token, accessToken: token });
  });

  router.post('/auth/register', (req, res) => {
    const name = sanitizeString(req.body?.name, 120);
    const email = sanitizeString(req.body?.email, 200);
    const phone = sanitizeString(req.body?.phone, 40);
    const password = typeof req.body?.password === 'string' ? req.body.password : '';
    const age = Number(req.body?.age);
    const gender = sanitizeString(req.body?.gender, 40) || 'Not specified';
    const city = sanitizeString(req.body?.city, 120);

    if (!name || !email.includes('@') || password.length < 6) {
      res.status(400).json({ error: 'Valid name, email, and password (min 6 characters) are required.' });
      return;
    }

    try {
      const account = store.register({
        name,
        email,
        phone: phone || '+91 00000 00000',
        age: Number.isFinite(age) && age > 0 && age < 130 ? Math.round(age) : 65,
        gender,
        city: city || 'New Delhi',
        password,
        caregiverName: sanitizeString(req.body?.caregiverName, 120),
        caregiverPhone: sanitizeString(req.body?.caregiverPhone, 40),
      });
      const token = signAuthToken(account.user.id);
      res.status(201).json({ user: account.user, token, accessToken: token });
    } catch (err) {
      res.status(409).json({ error: (err as Error).message });
    }
  });

  router.post('/auth/forgot-password', (req, res) => {
    const identifier = sanitizeString(req.body?.identifier, 200);
    if (!identifier) {
      res.status(400).json({ error: 'Email or phone number is required.' });
      return;
    }
    res.json({
      success: true,
      message: 'If an account matches those details, a verification code has been dispatched.',
    });
  });

  router.post('/auth/logout', requireAuth, (req: AuthenticatedRequest, res) => {
    if (req.authToken) store.revokeToken(req.authToken);
    res.json({ success: true });
  });

  router.get('/auth/me', requireAuth, (req: AuthenticatedRequest, res) => {
    res.json(req.account!.user);
  });

  // --- Users & Preferences ---
  router.get('/users/me', requireAuth, (req: AuthenticatedRequest, res) => {
    res.json(req.account!.user);
  });

  router.patch('/users/me', requireAuth, (req: AuthenticatedRequest, res) => {
    const u = req.account!.user;
    if (typeof req.body?.name === 'string' && req.body.name.trim()) u.name = sanitizeString(req.body.name, 120);
    if (typeof req.body?.phone === 'string') u.phone = sanitizeString(req.body.phone, 40);
    if (typeof req.body?.city === 'string') u.city = sanitizeString(req.body.city, 120);
    if (typeof req.body?.bloodGroup === 'string') u.bloodGroup = sanitizeString(req.body.bloodGroup, 10);
    if (typeof req.body?.gender === 'string') u.gender = sanitizeString(req.body.gender, 40);
    if (Number.isFinite(Number(req.body?.age))) {
      const age = Math.round(Number(req.body.age));
      if (age > 0 && age < 130) u.age = age;
    }
    res.json(u);
  });

  router.patch('/users/me/preferences', requireAuth, (req: AuthenticatedRequest, res) => {
    const u = req.account!.user;
    const body = req.body || {};
    const allowedFontSizes = new Set(['normal', 'large', 'extra-large']);
    if (allowedFontSizes.has(body.fontSize)) u.preferences.fontSize = body.fontSize;
    for (const boolKey of [
      'highContrast', 'voiceHints', 'smsNotifications', 'whatsappAlerts', 'emailSummary',
      'caregiverSync', 'wakeWordEnabled', 'autoVoiceResponse', 'autoSubmitVoice',
      'soundNotificationsEnabled', 'browserNotificationsEnabled',
    ] as const) {
      if (typeof body[boolKey] === 'boolean') {
        (u.preferences as Record<string, unknown>)[boolKey] = body[boolKey];
      }
    }
    if (typeof body.wakePhrase === 'string') u.preferences.wakePhrase = sanitizeString(body.wakePhrase, 80);
    if (typeof body.timezone === 'string') u.preferences.timezone = sanitizeString(body.timezone, 60);
    if (Number.isFinite(Number(body.voiceSilenceTimeoutMs))) {
      u.preferences.voiceSilenceTimeoutMs = Math.min(10000, Math.max(800, Number(body.voiceSilenceTimeoutMs)));
    }
    if (Number.isFinite(Number(body.snoozeIntervalMinutes))) {
      u.preferences.snoozeIntervalMinutes = Math.min(120, Math.max(1, Number(body.snoozeIntervalMinutes)));
    }
    res.json(u.preferences);
  });

  // --- Notifications ---
  router.get('/notifications', requireAuth, (req: AuthenticatedRequest, res) => {
    const limit = Math.min(50, Math.max(1, Number(req.query.limit) || 12));
    res.json(req.account!.notifications.slice(0, limit));
  });

  router.patch('/notifications/:id', requireAuth, (req: AuthenticatedRequest, res) => {
    const item = req.account!.notifications.find((n) => n.id === req.params.id);
    if (!item) {
      res.status(404).json({ error: 'Notification not found' });
      return;
    }
    if (typeof req.body?.isRead === 'boolean') item.isRead = req.body.isRead;
    res.json(item);
  });

  // --- Health Check-Ins ---
  router.get('/health/check-ins', requireAuth, (req: AuthenticatedRequest, res) => {
    res.json(req.account!.checkIns);
  });

  router.post('/health/check-ins', requireAuth, (req: AuthenticatedRequest, res) => {
    const body = req.body || {};
    const record = {
      id: `chk_${crypto.randomBytes(4).toString('hex')}`,
      date: sanitizeString(body.date, 20) || new Date().toISOString().slice(0, 10),
      timestamp: new Date().toISOString(),
      timeOfDay: body.timeOfDay === 'evening' ? 'evening' : 'morning',
      mood: ['great', 'good', 'neutral', 'low'].includes(body.mood) ? body.mood : 'good',
      sleepHours: Number.isFinite(Number(body.sleepHours)) ? Number(body.sleepHours) : 7,
      sleepQuality: ['sound', 'restless', 'interrupted', 'insomnia'].includes(body.sleepQuality) ? body.sleepQuality : 'sound',
      energyLevel: ['high', 'normal', 'low', 'exhausted'].includes(body.energyLevel) ? body.energyLevel : 'normal',
      painScore: Math.min(10, Math.max(0, Number(body.painScore) || 0)),
      painLocation: sanitizeString(body.painLocation, 120) || undefined,
      systolicBP: Number.isFinite(Number(body.systolicBP)) ? Number(body.systolicBP) : undefined,
      diastolicBP: Number.isFinite(Number(body.diastolicBP)) ? Number(body.diastolicBP) : undefined,
      bloodSugar: Number.isFinite(Number(body.bloodSugar)) ? Number(body.bloodSugar) : undefined,
      bloodSugarType: ['fasting', 'post-prandial', 'random'].includes(body.bloodSugarType) ? body.bloodSugarType : undefined,
      weightKg: Number.isFinite(Number(body.weightKg)) ? Number(body.weightKg) : undefined,
      symptomNotes: sanitizeString(body.symptomNotes, 600) || undefined,
      medsTakenConfirmed: Boolean(body.medsTakenConfirmed),
      waterGlasses: Math.min(30, Math.max(0, Number(body.waterGlasses) || 0)),
    };
    req.account!.checkIns.unshift(record);
    res.status(201).json(record);
  });

  // --- Symptoms & Body Map ---
  router.get('/health/symptoms', requireAuth, (req: AuthenticatedRequest, res) => {
    res.json(req.account!.symptoms);
  });

  router.post('/health/symptoms', requireAuth, (req: AuthenticatedRequest, res) => {
    const body = req.body || {};
    const record = {
      id: `sym_${crypto.randomBytes(4).toString('hex')}`,
      regionId: sanitizeString(body.regionId, 60) || 'head',
      regionName: sanitizeString(body.regionName, 120) || 'General',
      anatomicalSide: ['left', 'right', 'bilateral', 'midline'].includes(body.anatomicalSide) ? body.anatomicalSide : 'midline',
      symptomName: sanitizeString(body.symptomName, 160) || 'Reported Discomfort',
      painScore: Math.min(10, Math.max(0, Number(body.painScore) || 5)),
      painType: ['throbbing', 'sharp', 'dull-ache', 'burning', 'stiffness', 'tingling'].includes(body.painType) ? body.painType : 'dull-ache',
      onsetDuration: sanitizeString(body.onsetDuration, 80) || 'Today',
      frequency: ['constant', 'intermittent', 'on-movement', 'morning-only'].includes(body.frequency) ? body.frequency : 'intermittent',
      status: ['monitoring', 'attention', 'resolved'].includes(body.status) ? body.status : 'monitoring',
      aggravatingFactors: sanitizeString(body.aggravatingFactors, 300) || undefined,
      relievingFactors: sanitizeString(body.relievingFactors, 300) || undefined,
      notes: sanitizeString(body.notes, 800) || undefined,
      loggedAt: new Date().toISOString(),
      source: ['aura_chat', 'manual_entry', 'check_in'].includes(body.source) ? body.source : 'manual_entry',
      verifiedByPatient: body.verifiedByPatient !== false,
    };
    req.account!.symptoms.unshift(record);
    res.status(201).json(record);
  });

  router.patch('/health/symptoms/:id', requireAuth, (req: AuthenticatedRequest, res) => {
    const item = req.account!.symptoms.find((s) => s.id === req.params.id);
    if (!item) {
      res.status(404).json({ error: 'Symptom not found' });
      return;
    }
    const body = req.body || {};
    if (typeof body.symptomName === 'string') item.symptomName = sanitizeString(body.symptomName, 160);
    if (Number.isFinite(Number(body.painScore))) item.painScore = Math.min(10, Math.max(0, Number(body.painScore)));
    if (['monitoring', 'attention', 'resolved'].includes(body.status)) item.status = body.status;
    if (typeof body.notes === 'string') item.notes = sanitizeString(body.notes, 800);
    if (typeof body.aggravatingFactors === 'string') item.aggravatingFactors = sanitizeString(body.aggravatingFactors, 300);
    if (typeof body.relievingFactors === 'string') item.relievingFactors = sanitizeString(body.relievingFactors, 300);
    res.json(item);
  });

  router.post('/health/symptoms/:id/resolve', requireAuth, (req: AuthenticatedRequest, res) => {
    const item = req.account!.symptoms.find((s) => s.id === req.params.id);
    if (!item) {
      res.status(404).json({ error: 'Symptom not found' });
      return;
    }
    item.status = 'resolved';
    item.resolvedAt = new Date().toISOString();
    res.json(item);
  });

  router.delete('/health/symptoms/:id', requireAuth, (req: AuthenticatedRequest, res) => {
    const idx = req.account!.symptoms.findIndex((s) => s.id === req.params.id);
    if (idx === -1) {
      res.status(404).json({ error: 'Symptom not found' });
      return;
    }
    req.account!.symptoms.splice(idx, 1);
    res.status(204).end();
  });

  // --- Analytics ---
  const analyticsHandler = (req: AuthenticatedRequest, res: Response) => {
    const periodParam = String(req.query.period || '7d');
    const period = periodParam === '30d' || periodParam === '90d' ? periodParam : '7d';
    res.json(store.buildWellnessSummary(req.account!, period));
  };
  router.get('/health/analytics', requireAuth, analyticsHandler);
  router.get('/analytics/overview', requireAuth, analyticsHandler);

  // --- Medications & Doses ---
  router.get('/medications', requireAuth, (req: AuthenticatedRequest, res) => {
    res.json(req.account!.medications);
  });

  router.post('/medications', requireAuth, (req: AuthenticatedRequest, res) => {
    const body = req.body || {};
    const name = sanitizeString(body.name, 160);
    if (!name) {
      res.status(400).json({ error: 'Medication name is required' });
      return;
    }
    const med = {
      id: `med_${crypto.randomBytes(4).toString('hex')}`,
      name,
      dosage: sanitizeString(body.dosage, 80) || '1 tablet',
      form: ['tablet', 'capsule', 'syrup', 'injection', 'drops'].includes(body.form) ? body.form : 'tablet',
      frequency: ['once_daily', 'twice_daily', 'thrice_daily', 'as_needed', 'custom'].includes(body.frequency) ? body.frequency : 'once_daily',
      instructions: ['before_meal', 'with_meal', 'after_meal', 'empty_stomach'].includes(body.instructions) ? body.instructions : 'after_meal',
      purpose: sanitizeString(body.purpose, 200) || 'General wellness',
      prescribedBy: sanitizeString(body.prescribedBy, 120) || req.account!.user.primaryDoctor?.name || 'Primary Physician',
      startDate: sanitizeString(body.startDate, 20) || new Date().toISOString().slice(0, 10),
      endDate: sanitizeString(body.endDate, 20) || undefined,
      scheduledTimes: Array.isArray(body.scheduledTimes) && body.scheduledTimes.length
        ? body.scheduledTimes.slice(0, 6).map((t: unknown) => sanitizeString(t, 10) || '09:00')
        : ['09:00'],
      currentStock: Math.max(0, Number(body.currentStock) || 30),
      refillThreshold: Math.max(0, Number(body.refillThreshold) || 5),
      colorTag: sanitizeString(body.colorTag, 20) || '#285F9C',
      notes: sanitizeString(body.notes, 400) || undefined,
    };
    req.account!.medications.push(med);
    store.syncTodayDoses(req.account!);
    res.status(201).json(med);
  });

  router.patch('/medications/:id', requireAuth, (req: AuthenticatedRequest, res) => {
    const med = req.account!.medications.find((m) => m.id === req.params.id);
    if (!med) {
      res.status(404).json({ error: 'Medication not found' });
      return;
    }
    const body = req.body || {};
    if (typeof body.name === 'string' && body.name.trim()) med.name = sanitizeString(body.name, 160);
    if (typeof body.dosage === 'string') med.dosage = sanitizeString(body.dosage, 80);
    if (typeof body.purpose === 'string') med.purpose = sanitizeString(body.purpose, 200);
    if (Number.isFinite(Number(body.currentStock))) med.currentStock = Math.max(0, Number(body.currentStock));
    if (Number.isFinite(Number(body.refillThreshold))) med.refillThreshold = Math.max(0, Number(body.refillThreshold));
    if (Array.isArray(body.scheduledTimes)) {
      med.scheduledTimes = body.scheduledTimes.slice(0, 6).map((t: unknown) => sanitizeString(t, 10));
    }
    if (typeof body.notes === 'string') med.notes = sanitizeString(body.notes, 400);
    store.syncTodayDoses(req.account!);
    res.json(med);
  });

  router.delete('/medications/:id', requireAuth, (req: AuthenticatedRequest, res) => {
    const idx = req.account!.medications.findIndex((m) => m.id === req.params.id);
    if (idx === -1) {
      res.status(404).json({ error: 'Medication not found' });
      return;
    }
    req.account!.medications.splice(idx, 1);
    req.account!.doses = req.account!.doses.filter((d) => d.medicationId !== req.params.id);
    res.status(204).end();
  });

  router.get('/medications/doses/today', requireAuth, (req: AuthenticatedRequest, res) => {
    res.json(req.account!.doses);
  });

  router.post('/medications/doses/:doseId/status', requireAuth, (req: AuthenticatedRequest, res) => {
    const dose = req.account!.doses.find((d) => d.id === req.params.doseId);
    if (!dose) {
      res.status(404).json({ error: 'Dose not found' });
      return;
    }
    const status = String(req.body?.status || 'taken');
    if (!['taken', 'missed', 'skipped', 'pending'].includes(status)) {
      res.status(400).json({ error: 'Invalid dose status' });
      return;
    }
    const prev = dose.status;
    dose.status = status;
    dose.takenAt = status === 'taken' ? new Date().toISOString() : undefined;

    if (status === 'taken' && prev !== 'taken') {
      const med = req.account!.medications.find((m) => m.id === dose.medicationId);
      if (med && med.currentStock > 0) med.currentStock -= 1;
    }
    res.json(dose);
  });

  router.post('/medications/doses/:doseId/snooze', requireAuth, (req: AuthenticatedRequest, res) => {
    const dose = req.account!.doses.find((d) => d.id === req.params.doseId);
    if (!dose) {
      res.status(404).json({ error: 'Dose not found' });
      return;
    }
    const mins = Math.min(120, Math.max(1, Number(req.body?.minutes) || 15));
    dose.status = 'snoozed';
    dose.snoozedUntil = new Date(Date.now() + mins * 60000).toISOString();
    dose.snoozeCount = Number(dose.snoozeCount || 0) + 1;
    res.json(dose);
  });

  router.get('/medications/reminders/due', requireAuth, (_req, res) => {
    res.json([]);
  });

  // --- Appointments ---
  router.get('/appointments', requireAuth, (req: AuthenticatedRequest, res) => {
    res.json(req.account!.appointments);
  });

  router.post('/appointments', requireAuth, (req: AuthenticatedRequest, res) => {
    const body = req.body || {};
    const doctorName = sanitizeString(body.doctorName, 140);
    if (!doctorName) {
      res.status(400).json({ error: 'Doctor name is required' });
      return;
    }
    const apt = {
      id: `apt_${crypto.randomBytes(4).toString('hex')}`,
      doctorName,
      specialty: sanitizeString(body.specialty, 140) || 'General Physician',
      clinicHospital: sanitizeString(body.clinicHospital, 200) || 'City Clinic',
      dateTime: sanitizeString(body.dateTime, 40) || new Date(Date.now() + 86400000).toISOString(),
      type: ['in_person', 'teleconsult', 'home_visit'].includes(body.type) ? body.type : 'in_person',
      status: ['upcoming', 'completed', 'cancelled'].includes(body.status) ? body.status : 'upcoming',
      purpose: sanitizeString(body.purpose, 300) || 'Consultation',
      followUpReminder: body.followUpReminder !== false,
      notes: sanitizeString(body.notes, 500) || undefined,
    };
    req.account!.appointments.unshift(apt);
    res.status(201).json(apt);
  });

  router.patch('/appointments/:id', requireAuth, (req: AuthenticatedRequest, res) => {
    const apt = req.account!.appointments.find((a) => a.id === req.params.id);
    if (!apt) {
      res.status(404).json({ error: 'Appointment not found' });
      return;
    }
    const body = req.body || {};
    if (typeof body.doctorName === 'string') apt.doctorName = sanitizeString(body.doctorName, 140);
    if (typeof body.specialty === 'string') apt.specialty = sanitizeString(body.specialty, 140);
    if (typeof body.clinicHospital === 'string') apt.clinicHospital = sanitizeString(body.clinicHospital, 200);
    if (typeof body.dateTime === 'string') apt.dateTime = sanitizeString(body.dateTime, 40);
    if (['upcoming', 'completed', 'cancelled'].includes(body.status)) apt.status = body.status;
    if (typeof body.purpose === 'string') apt.purpose = sanitizeString(body.purpose, 300);
    if (typeof body.notes === 'string') apt.notes = sanitizeString(body.notes, 500);
    res.json(apt);
  });

  router.delete('/appointments/:id', requireAuth, (req: AuthenticatedRequest, res) => {
    const idx = req.account!.appointments.findIndex((a) => a.id === req.params.id);
    if (idx === -1) {
      res.status(404).json({ error: 'Appointment not found' });
      return;
    }
    req.account!.appointments.splice(idx, 1);
    res.status(204).end();
  });

  // --- Medical Reports ---
  router.get('/reports', requireAuth, (req: AuthenticatedRequest, res) => {
    res.json(req.account!.reports);
  });

  router.post('/reports/upload', requireAuth, upload.single('file'), (req: AuthenticatedRequest, res) => {
    const file = req.file;
    if (!file) {
      res.status(400).json({ error: 'Report file is required' });
      return;
    }
    const safeFileName = path.basename(file.originalname || 'report.pdf').slice(0, 180);
    const isPdf = safeFileName.toLowerCase().endsWith('.pdf');
    const category = ['blood_test', 'imaging', 'prescription', 'discharge_summary', 'cardiac'].includes(req.body?.category)
      ? req.body.category
      : 'blood_test';

    const report = {
      id: `rep_${crypto.randomBytes(4).toString('hex')}`,
      title: safeFileName.replace(/\.[^/.]+$/, '').replace(/[-_]/g, ' '),
      category,
      date: new Date().toISOString().slice(0, 10),
      fileName: safeFileName,
      fileSize: `${(file.size / (1024 * 1024)).toFixed(2)} MB`,
      fileType: isPdf ? 'pdf' : 'image',
      extractionStatus: 'completed',
      summaryNote: 'Document uploaded and stored in your clinical wellness timeline.',
      ocrRawText: `DOCUMENT: ${safeFileName}\nUPLOADED: ${new Date().toISOString()}`,
      extractedValues: [
        { name: 'Upload Status', value: 'Verified', unit: 'record', referenceRange: 'Ready', status: 'normal' },
      ],
      uploadedAt: new Date().toISOString(),
    };
    req.account!.reports.unshift(report);
    res.status(201).json(report);
  });

  router.patch('/reports/:id', requireAuth, (req: AuthenticatedRequest, res) => {
    const report = req.account!.reports.find((r) => r.id === req.params.id);
    if (!report) {
      res.status(404).json({ error: 'Report not found' });
      return;
    }
    if (typeof req.body?.title === 'string') report.title = sanitizeString(req.body.title, 200);
    if (typeof req.body?.summaryNote === 'string') report.summaryNote = sanitizeString(req.body.summaryNote, 800);
    res.json(report);
  });

  router.delete('/reports/:id', requireAuth, (req: AuthenticatedRequest, res) => {
    const idx = req.account!.reports.findIndex((r) => r.id === req.params.id);
    if (idx === -1) {
      res.status(404).json({ error: 'Report not found' });
      return;
    }
    req.account!.reports.splice(idx, 1);
    res.status(204).end();
  });

  // --- Emergency Contacts, SOS & Brevo Daily Summary ---
  router.get('/emergency/contacts', requireAuth, (req: AuthenticatedRequest, res) => {
    res.json(req.account!.emergencyContacts);
  });

  router.post('/emergency/contacts', requireAuth, (req: AuthenticatedRequest, res) => {
    const body = req.body || {};
    const name = sanitizeString(body.name, 140);
    const phone = sanitizeString(body.phone, 40);
    if (!name || !phone) {
      res.status(400).json({ error: 'Contact name and phone are required' });
      return;
    }
    const contact = {
      id: `emg_${crypto.randomBytes(4).toString('hex')}`,
      name,
      relationship: sanitizeString(body.relationship, 80) || 'Family Member',
      phone,
      email: sanitizeString(body.email, 200) || undefined,
      altPhone: sanitizeString(body.altPhone, 40) || undefined,
      isPrimary: Boolean(body.isPrimary),
      address: sanitizeString(body.address, 240) || undefined,
      canReceiveSOS: body.canReceiveSOS !== false,
      whatsappEnabled: Boolean(body.whatsappEnabled),
    };
    req.account!.emergencyContacts.push(contact);
    res.status(201).json(contact);
  });

  router.patch('/emergency/contacts/:id', requireAuth, (req: AuthenticatedRequest, res) => {
    const c = req.account!.emergencyContacts.find((x) => x.id === req.params.id);
    if (!c) {
      res.status(404).json({ error: 'Contact not found' });
      return;
    }
    const body = req.body || {};
    if (typeof body.name === 'string' && body.name.trim()) c.name = sanitizeString(body.name, 140);
    if (typeof body.relationship === 'string') c.relationship = sanitizeString(body.relationship, 80);
    if (typeof body.phone === 'string') c.phone = sanitizeString(body.phone, 40);
    if (typeof body.email === 'string') c.email = sanitizeString(body.email, 200) || undefined;
    if (typeof body.address === 'string') c.address = sanitizeString(body.address, 240);
    if (typeof body.isPrimary === 'boolean') c.isPrimary = body.isPrimary;
    if (typeof body.canReceiveSOS === 'boolean') c.canReceiveSOS = body.canReceiveSOS;
    if (typeof body.whatsappEnabled === 'boolean') c.whatsappEnabled = body.whatsappEnabled;
    res.json(c);
  });

  router.delete('/emergency/contacts/:id', requireAuth, (req: AuthenticatedRequest, res) => {
    const idx = req.account!.emergencyContacts.findIndex((x) => x.id === req.params.id);
    if (idx === -1) {
      res.status(404).json({ error: 'Contact not found' });
      return;
    }
    req.account!.emergencyContacts.splice(idx, 1);
    res.status(204).end();
  });

  router.post('/emergency/sos', requireAuth, async (req: AuthenticatedRequest, res) => {
    const acc = req.account!;
    const notes = sanitizeString(req.body?.notes, 500);
    const sosContacts = acc.emergencyContacts.filter((c) => c.canReceiveSOS);

    const dispatchResults = await Promise.all(
      sosContacts
        .filter((c) => typeof c.email === 'string' && c.email.trim())
        .map((c) =>
          sendSosEmailAlert({
            elderName: acc.user.name,
            elderPhone: acc.user.phone,
            elderAddress: acc.user.city,
            contactName: c.name,
            contactEmail: c.email,
            notes,
          })
        )
    );

    const event = {
      id: `sos_${crypto.randomBytes(4).toString('hex')}`,
      timestamp: new Date().toISOString(),
      triggeredBy: acc.user.name,
      status: 'active',
      notifiedContacts: sosContacts.map((c) => c.name),
      notes: notes || 'Manual emergency SOS triggered.',
      emailDispatch: dispatchResults,
    };
    acc.emergencyEvents.unshift(event);
    acc.notifications.unshift({
      id: `notif_${crypto.randomBytes(4).toString('hex')}`,
      title: 'Emergency SOS Alert Logged',
      message: `Notified ${sosContacts.length} emergency contact(s).`,
      category: 'emergency',
      isRead: false,
      actionUrl: '/emergency',
      createdAt: new Date().toISOString(),
    });
    res.status(201).json(event);
  });

  router.get('/emergency/events', requireAuth, (req: AuthenticatedRequest, res) => {
    res.json(req.account!.emergencyEvents);
  });

  router.post('/emergency/events/:id/resolve', requireAuth, (req: AuthenticatedRequest, res) => {
    const ev = req.account!.emergencyEvents.find((e) => e.id === req.params.id);
    if (!ev) {
      res.status(404).json({ error: 'Event not found' });
      return;
    }
    ev.status = 'resolved';
    res.json(ev);
  });

  router.get('/emergency/daily-summary', requireAuth, (req: AuthenticatedRequest, res) => {
    res.json(store.buildDailySummary(req.account!));
  });

  router.post('/emergency/daily-summary/send', requireAuth, async (req: AuthenticatedRequest, res) => {
    const acc = req.account!;
    const summary = store.buildDailySummary(acc);
    const requestedIds: string[] | undefined = Array.isArray(req.body?.contactIds)
      ? req.body.contactIds.map((id: unknown) => String(id))
      : undefined;
    const customNote = sanitizeString(req.body?.customNote, 600);

    const targetContacts = requestedIds?.length
      ? summary.eligibleEmailContacts.filter((c) => requestedIds.includes(c.id))
      : summary.eligibleEmailContacts;

    const recipients = await Promise.all(
      targetContacts.map(async (c) => {
        const result = await sendDailySummaryEmail({
          elderName: summary.elderName,
          elderPhone: summary.elderPhone,
          elderCity: summary.elderCity,
          summaryDateLabel: summary.summaryDateLabel,
          headline: summary.headline,
          plainTextSummary: summary.plainTextSummary,
          metrics: summary.metrics,
          sections: summary.sections,
          contactName: c.name,
          contactEmail: c.email,
          customNote,
        });
        return {
          contactId: c.id,
          name: c.name,
          relationship: c.relationship,
          email: c.email,
          status: result.status,
          messageId: result.messageId,
          error: result.error,
        };
      })
    );

    const sentCount = recipients.filter((r) => r.status === 'sent').length;
    const simulatedCount = recipients.filter((r) => r.status === 'simulated').length;
    const failedCount = recipients.filter((r) => r.status === 'failed').length;

    res.json({
      summaryDate: summary.summaryDate,
      summaryDateLabel: summary.summaryDateLabel,
      elderName: summary.elderName,
      totalTargeted: recipients.length,
      sentCount,
      simulatedCount,
      failedCount,
      message:
        sentCount > 0
          ? `Dispatched daily summary email to ${sentCount} contact(s) via Brevo.`
          : simulatedCount > 0
            ? `Prepared ${simulatedCount} simulated email(s). Add BREVO_API_KEY & BREVO_SENDER_EMAIL in Settings -> Secrets to enable live delivery.`
            : 'No eligible email contacts selected.',
      recipients,
      summaryPreview: summary,
    });
  });

  // --- Aura Clinical AI Companion (Groq LLM + Whisper STT + Sarvam TTS) ---
  router.get('/aura/conversations', requireAuth, (req: AuthenticatedRequest, res) => {
    res.json(req.account!.conversations);
  });

  router.get('/aura/conversations/:id/messages', requireAuth, (req: AuthenticatedRequest, res) => {
    const msgs = req.account!.messages.filter((m) => m.conversationId === req.params.id);
    res.json(msgs);
  });

  router.post('/aura/conversations/:id/messages', requireAuth, async (req: AuthenticatedRequest, res) => {
    const acc = req.account!;
    const conversationId = sanitizeString(req.params.id, 80) || 'conv_today';
    const content = sanitizeString(req.body?.content, 4000);
    const language = sanitizeString(req.body?.language, 16) || undefined;

    if (!content) {
      res.status(400).json({ error: 'Message content is required' });
      return;
    }

    if (!acc.conversations.some((c) => c.id === conversationId)) {
      acc.conversations.unshift({
        id: conversationId,
        title: content.slice(0, 48),
        lastMessageSnippet: content.slice(0, 80),
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
      });
    }

    const nowTime = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    const history = acc.messages.filter((m) => m.conversationId === conversationId);

    const userMsg = {
      id: `msg_u_${crypto.randomBytes(4).toString('hex')}`,
      conversationId,
      sender: 'user',
      content,
      timestamp: nowTime,
    };
    acc.messages.push(userMsg);

    let reply;
    try {
      reply = await generateAuraReply({
        userMessage: content,
        history: history.map((m) => ({ sender: m.sender, content: m.content })),
        patientContext: buildAuraContext(acc),
        languageHint: language,
      });
    } catch (err) {
      res.status(502).json({ error: (err as Error).message || 'Aura AI provider error' });
      return;
    }

    const auraMsg: Record<string, any> = {
      id: `msg_a_${crypto.randomBytes(4).toString('hex')}`,
      conversationId,
      sender: 'aura',
      content: reply.content,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    if (reply.isEmergency) {
      const sosAttachment = await dispatchAuraEmergencySos(acc, content);
      auraMsg.attachments = [sosAttachment];
    } else if (reply.symptomDraft) {
      const careAlertAttachment = await dispatchAuraCaregiverPainAlert(acc, content, reply.symptomDraft);
      auraMsg.attachments = [careAlertAttachment];
    }

    if (reply.symptomDraft) {
      auraMsg.structuredDraft = {
        type: 'symptom',
        data: reply.symptomDraft,
        confirmed: false,
        status: 'pending',
      };
    }

    acc.messages.push(auraMsg);
    const conv = acc.conversations.find((c) => c.id === conversationId);
    if (conv) {
      conv.lastMessageSnippet = reply.content.slice(0, 90);
      conv.updatedAt = new Date().toISOString();
    }

    res.json({ userMsg, auraMsg });
  });

  router.post('/aura/messages/:id/confirm-draft', requireAuth, (req: AuthenticatedRequest, res) => {
    const acc = req.account!;
    const msg = acc.messages.find((m) => m.id === req.params.id);
    if (!msg || !msg.structuredDraft || msg.structuredDraft.confirmed) {
      res.status(404).json({ error: 'Draft not found or already confirmed' });
      return;
    }

    const updates = (req.body?.updates && typeof req.body.updates === 'object') ? req.body.updates : {};
    const draftData = { ...msg.structuredDraft.data, ...updates };
    const createdSymptom = {
      id: `sym_${crypto.randomBytes(4).toString('hex')}`,
      regionId: sanitizeString(draftData.regionId, 60) || 'head',
      regionName: sanitizeString(draftData.regionName, 120) || 'General',
      anatomicalSide: draftData.anatomicalSide || 'midline',
      symptomName: sanitizeString(draftData.symptomName, 160) || 'Reported Discomfort',
      painScore: Math.min(10, Math.max(0, Number(draftData.painScore) || 5)),
      painType: draftData.painType || 'dull-ache',
      onsetDuration: sanitizeString(draftData.onsetDuration, 80) || 'Today',
      frequency: draftData.frequency || 'intermittent',
      status: draftData.status || 'monitoring',
      notes: sanitizeString(draftData.notes, 800) || undefined,
      loggedAt: new Date().toISOString(),
      source: 'aura_chat',
      verifiedByPatient: true,
    };

    acc.symptoms.unshift(createdSymptom);
    msg.structuredDraft.confirmed = true;
    msg.structuredDraft.status = 'confirmed';
    res.json(createdSymptom);
  });

  router.post('/chat/actions/:id/confirm', requireAuth, (_req, res) => {
    res.json({ status: 'confirmed', message: 'Action confirmed' });
  });

  router.post('/chat/actions/:id/cancel', requireAuth, (_req, res) => {
    res.json({ status: 'cancelled', message: 'Action cancelled' });
  });

  router.delete('/chat/conversations/:id', requireAuth, (req: AuthenticatedRequest, res) => {
    req.account!.conversations = req.account!.conversations.filter((c) => c.id !== req.params.id);
    req.account!.messages = req.account!.messages.filter((m) => m.conversationId !== req.params.id);
    res.status(204).end();
  });

  // --- Aura Voice STT (Groq Whisper / Sarvam Saaras / Gemini Transcribe) ---
  router.post('/aura/voice/transcribe', requireAuth, upload.single('file'), async (req: AuthenticatedRequest, res) => {
    const file = req.file;
    if (!file || !file.buffer?.length) {
      res.status(400).json({ error: 'Audio file is required.' });
      return;
    }

    const language = sanitizeString(req.body?.language, 16) || 'auto';
    const filename = path.basename(file.originalname || 'recording.webm');
    const mimeType = file.mimetype || 'audio/webm';

    try {
      if (serverConfig.sttProvider === 'sarvam' && serverConfig.sarvamApiKey) {
        const result = await transcribeWithSarvam({ audioBuffer: file.buffer, filename, mimeType, language });
        res.json(result);
        return;
      }
      if (serverConfig.llmApiKey) {
        const result = await transcribeWithGroqWhisper({ audioBuffer: file.buffer, filename, mimeType, language });
        res.json(result);
        return;
      }
      if (isGeminiConfigured()) {
        const result = await transcribeWithGemini({
          audioBuffer: file.buffer,
          mimeType,
          languageHint: language !== 'auto' ? language : undefined,
        });
        res.json(result);
        return;
      }
      res.status(503).json({
        error: 'Live voice transcription is unavailable in this browser right now. Please use Google Chrome or Microsoft Edge for built-in voice input, or type your message below.',
      });
    } catch (err) {
      res.status(502).json({ error: (err as Error).message });
    }
  });

  // --- Aura Voice TTS (Sarvam Bulbul v3 -> Gemini 3.8 Flash Lite Natural Human TTS -> Browser fallback) ---
  router.post('/aura/voice/speak', requireAuth, async (req: AuthenticatedRequest, res) => {
    const text = sanitizeString(req.body?.text, 2000);
    const language = sanitizeString(req.body?.language, 16) || serverConfig.ttsLanguage;
    if (!text) {
      res.status(400).json({ error: 'Text is required for speech synthesis.' });
      return;
    }

    try {
      const sarvamAudio = await synthesizeWithSarvam({ text, language });
      if (sarvamAudio) {
        res.setHeader('Content-Type', 'audio/wav');
        res.setHeader('X-TTS-Engine', sarvamAudio.engine);
        res.send(sarvamAudio.audioBuffer);
        return;
      }

      if (isGeminiConfigured()) {
        const geminiAudio = await synthesizeWithGeminiTts({ text, language });
        if (geminiAudio) {
          res.setHeader('Content-Type', 'audio/wav');
          res.setHeader('X-TTS-Engine', geminiAudio.engine);
          res.send(geminiAudio.audioBuffer);
          return;
        }
      }

      const multilingualAudio = await synthesizeMultilingualTts({ text, language });
      if (multilingualAudio) {
        res.setHeader('Content-Type', multilingualAudio.contentType);
        res.setHeader('X-TTS-Engine', multilingualAudio.engine);
        res.send(multilingualAudio.audioBuffer);
        return;
      }

      res.setHeader('Content-Type', 'audio/wav');
      res.setHeader('X-TTS-Engine', 'fallback_chime');
      res.send(Buffer.alloc(0));
    } catch (err) {
      console.warn('[Aura TTS] Falling back to browser speech:', (err as Error).message);
      res.setHeader('Content-Type', 'audio/wav');
      res.setHeader('X-TTS-Engine', 'fallback_chime');
      res.send(Buffer.alloc(0));
    }
  });

  // --- Aura Continuous Trilingual Voice Conversation (English, Telugu, Hindi) ---
  router.post('/aura/conversation/start', requireAuth, (req: AuthenticatedRequest, res) => {
    const acc = req.account!;
    const langHint = sanitizeString(req.body?.language, 16);
    const title = sanitizeString(req.body?.title, 120) || 'Continuous Consultation';
    const resolvedLang = detectLanguage('', langHint);
    const sessionId = `conv_${crypto.randomBytes(4).toString('hex')}`;
    const firstName = acc.user.name.split(' ')[0] || 'Friend';

    const welcomeContent =
      resolvedLang === 'te'
        ? `నమస్తే ${firstName} గారు! నేను ఆరా. చెప్పండి, ఇప్పుడు మీకు ఎలా ఉంది?`
        : resolvedLang === 'hi'
          ? `नमस्ते ${firstName} जी! मैं औरा हूँ। बताइए, अभी आप कैसा महसूस कर रहे हैं?`
          : `Hi ${firstName} ji! I'm Aura, right here with you. How are you feeling today?`;

    const welcomeMsg = {
      id: `msg_w_${crypto.randomBytes(4).toString('hex')}`,
      conversationId: sessionId,
      sender: 'aura',
      content: welcomeContent,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    acc.conversations.unshift({
      id: sessionId,
      title,
      lastMessageSnippet: welcomeMsg.content.slice(0, 80),
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    });
    acc.messages.push(welcomeMsg);

    res.json({
      sessionId,
      title,
      initialMessage: welcomeMsg,
      detectedLanguage: resolvedLang,
      conversationState: 'LISTENING',
    });
  });

  router.post('/aura/conversation/message', requireAuth, async (req: AuthenticatedRequest, res) => {
    const acc = req.account!;
    const sessionId = sanitizeString(req.body?.sessionId, 80) || 'conv_today';
    const content = sanitizeString(req.body?.content, 4000);
    const language = sanitizeString(req.body?.language, 16) || undefined;

    if (!content) {
      res.status(400).json({ error: 'Message content is required' });
      return;
    }

    const userMessage = {
      id: `msg_u_${crypto.randomBytes(4).toString('hex')}`,
      conversationId: sessionId,
      sender: 'user',
      content,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };
    acc.messages.push(userMessage);

    const explicitEnd = isExplicitEndIntent(content);
    const history = acc.messages.filter((m) => m.conversationId === sessionId);

    let reply;
    try {
      reply = await generateAuraReply({
        userMessage: content,
        history: history.map((m) => ({ sender: m.sender, content: m.content })),
        patientContext: buildAuraContext(acc),
        languageHint: language,
      });
    } catch (err) {
      res.status(502).json({ error: (err as Error).message || 'Aura AI provider error' });
      return;
    }

    const auraMessage: Record<string, any> = {
      id: `msg_a_${crypto.randomBytes(4).toString('hex')}`,
      conversationId: sessionId,
      sender: 'aura',
      content: reply.content,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };
    if (reply.isEmergency) {
      const sosAttachment = await dispatchAuraEmergencySos(acc, content);
      auraMessage.attachments = [sosAttachment];
    } else if (reply.symptomDraft) {
      const careAlertAttachment = await dispatchAuraCaregiverPainAlert(acc, content, reply.symptomDraft);
      auraMessage.attachments = [careAlertAttachment];
    }
    if (reply.symptomDraft) {
      auraMessage.structuredDraft = {
        type: 'symptom',
        data: reply.symptomDraft,
        confirmed: false,
        status: 'pending',
      };
    }
    acc.messages.push(auraMessage);

    res.json({
      sessionId,
      userMessage,
      auraMessage,
      detectedLanguage: reply.detectedLanguage,
      conversationState: explicitEnd ? 'ENDED' : 'RESPONDING',
      isExplicitEnd: explicitEnd,
      isEmergency: reply.isEmergency,
      structuredDraft: auraMessage.structuredDraft,
    });
  });

  router.post('/aura/conversation/end', requireAuth, (req: AuthenticatedRequest, res) => {
    const sessionId = sanitizeString(req.body?.sessionId, 80) || 'session_ended';
    const lang = detectLanguage('', sanitizeString(req.body?.language, 16));
    const farewellMessage =
      lang === 'te'
        ? 'ఖచ్చితంగా! మీతో మాట్లాడినందుకు చాలా సంతోషం. ఆరోగ్యాన్ని జాగ్రత్తగా చూసుకోండి. నమస్తే!'
        : lang === 'hi'
          ? 'बिल्कुल! आपसे बात करके बहुत अच्छा लगा। कृपया अपने स्वास्थ्य का ध्यान रखें। नमस्ते!'
          : 'Certainly! It was a pleasure speaking with you today. Take good care of your health. Goodbye!';
    res.json({
      sessionId,
      success: true,
      conversationState: 'ENDED',
      farewellMessage,
    });
  });

  router.get('/aura/conversation/:sessionId', requireAuth, (req: AuthenticatedRequest, res) => {
    const conv = req.account!.conversations.find((c) => c.id === req.params.sessionId);
    if (!conv) {
      res.status(404).json({ error: 'Conversation not found' });
      return;
    }
    res.json(conv);
  });

  return router;
}

async function startServer() {
  const app = express();
  app.set('trust proxy', 1);
  app.use(express.json({ limit: '2mb' }));

  // Mount API routes
  app.use(serverConfig.apiPrefix, createApiRouter());

  // API 404 fallback
  app.use(serverConfig.apiPrefix, (_req, res) => {
    res.status(404).json({ error: 'API endpoint not found' });
  });

  const isProd = process.env.NODE_ENV === 'production';
  const frontendRoot = path.resolve(__dirname, 'frontend');

  if (!isProd) {
    const frontendRequire = createRequire(path.resolve(frontendRoot, 'package.json'));
    const vitePkgDir = path.dirname(frontendRequire.resolve('vite/package.json'));
    const viteEsmUrl = pathToFileURL(path.resolve(vitePkgDir, 'dist/node/index.js')).href;
    const { createServer: createViteServer } = await import(viteEsmUrl);
    const vite = await createViteServer({
      root: frontendRoot,
      configFile: path.resolve(frontendRoot, 'vite.config.ts'),
      server: {
        middlewareMode: true,
        allowedHosts: true,
        hmr: false,
        ws: false,
      },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  } else {
    const distDir = path.resolve(frontendRoot, 'dist');
    app.use(express.static(distDir));
    app.get('/{*splat}', (_req, res) => {
      res.sendFile(path.resolve(distDir, 'index.html'));
    });
  }

  const port = serverConfig.port;
  app.listen(port, '0.0.0.0', () => {
    console.log(`[Senior Sathi] Server listening on http://0.0.0.0:${port} (${isProd ? 'production' : 'development'})`);
  });
}

startServer().catch((err) => {
  console.error('[Senior Sathi] Failed to start server:', err);
  process.exit(1);
});
