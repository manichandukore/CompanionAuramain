export type UserRole = 'patient' | 'caregiver' | 'clinician';

export interface User {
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

export type MoodType = 'great' | 'good' | 'neutral' | 'low';
export type SleepQuality = 'sound' | 'restless' | 'interrupted' | 'insomnia';
export type EnergyLevel = 'high' | 'normal' | 'low' | 'exhausted';

export interface HealthCheckIn {
  id: string;
  date: string; // ISO date string YYYY-MM-DD
  timestamp: string; // ISO timestamp
  timeOfDay: 'morning' | 'evening';
  mood: MoodType;
  sleepHours: number;
  sleepQuality: SleepQuality;
  energyLevel: EnergyLevel;
  painScore: number; // 0 to 10
  painLocation?: string;
  systolicBP?: number;
  diastolicBP?: number;
  bloodSugar?: number;
  bloodSugarType?: 'fasting' | 'post-prandial' | 'random';
  weightKg?: number;
  symptomNotes?: string;
  medsTakenConfirmed: boolean;
  waterGlasses: number;
  isDraft?: boolean;
}

export type SymptomSeverity = 'mild' | 'moderate' | 'severe';
export type SymptomStatus = 'monitoring' | 'attention' | 'resolved';

export interface BodyRegion {
  id: string;
  name: string;
  anatomicalSide?: 'left' | 'right' | 'midline';
  view: 'anterior' | 'posterior' | 'both';
  svgPathId?: string;
  pinCoordinates?: { x: number; y: number };
}

export interface Symptom {
  id: string;
  regionId: string;
  regionName: string;
  anatomicalSide?: 'left' | 'right' | 'bilateral' | 'midline';
  symptomName: string;
  painScore: number; // 0 - 10
  painType: 'throbbing' | 'sharp' | 'dull-ache' | 'burning' | 'stiffness' | 'tingling';
  onsetDuration: string; // e.g. "3 days", "2 weeks"
  frequency: 'constant' | 'intermittent' | 'on-movement' | 'morning-only';
  status: SymptomStatus; // monitoring (orange), attention (red), resolved (green)
  aggravatingFactors?: string;
  relievingFactors?: string;
  notes?: string;
  loggedAt: string;
  resolvedAt?: string;
  source: 'aura_chat' | 'manual_entry' | 'check_in';
  verifiedByPatient: boolean;
}

export type MedicationFrequency = 'once_daily' | 'twice_daily' | 'thrice_daily' | 'as_needed' | 'custom';
export type FoodInstruction = 'before_meal' | 'with_meal' | 'after_meal' | 'empty_stomach';

export interface Medication {
  id: string;
  name: string;
  dosage: string; // e.g. "40mg"
  form: 'tablet' | 'capsule' | 'syrup' | 'injection' | 'drops';
  frequency: MedicationFrequency;
  instructions: FoodInstruction;
  purpose: string; // e.g. "Blood pressure control"
  prescribedBy: string;
  startDate: string;
  endDate?: string;
  scheduledTimes: string[]; // e.g. ["09:00", "21:00"]
  currentStock: number;
  refillThreshold: number;
  colorTag?: string;
  notes?: string;
}

export interface MedicationDose {
  id: string;
  medicationId: string;
  medicationName: string;
  dosage: string;
  scheduledTime: string; // "13:00"
  scheduledSlot: 'morning' | 'afternoon' | 'evening' | 'night';
  instructions: FoodInstruction;
  status: 'taken' | 'missed' | 'skipped' | 'pending' | 'snoozed';
  takenAt?: string;
  snoozedUntil?: string;
  snoozeCount?: number;
  date: string; // YYYY-MM-DD
}

export interface DueMedicationReminder {
  doseId: string;
  medicationId: string;
  medicationName: string;
  dosage: string;
  scheduledTime: string;
  scheduledSlot: 'morning' | 'afternoon' | 'evening' | 'night';
  instructions: FoodInstruction;
  status: 'pending' | 'snoozed';
  doseDate: string;
  snoozedUntil?: string;
  snoozeCount: number;
  isOverdue: boolean;
  minutesOverdue: number;
  defaultSnoozeMinutes: number;
}

export interface ExtractedLabValue {
  name: string;
  value: number | string;
  unit: string;
  referenceRange: string;
  status: 'normal' | 'high' | 'low' | 'critical';
  confidenceScore?: number;
}

export interface MedicalReport {
  id: string;
  title: string;
  category: 'blood_test' | 'imaging' | 'prescription' | 'discharge_summary' | 'cardiac';
  date: string;
  labName?: string;
  doctorName?: string;
  fileUrl?: string;
  fileName: string;
  fileSize: string;
  fileType: 'pdf' | 'image';
  extractionStatus: 'processing' | 'completed' | 'manual_review_needed' | 'failed';
  extractedValues: ExtractedLabValue[];
  summaryNote: string;
  ocrRawText?: string;
  uploadedAt: string;
}

export interface Appointment {
  id: string;
  doctorName: string;
  specialty: string;
  clinicHospital: string;
  dateTime: string; // ISO
  type: 'in_person' | 'teleconsult' | 'home_visit';
  status: 'upcoming' | 'completed' | 'cancelled';
  purpose: string;
  followUpReminder: boolean;
  notes?: string;
  prescriptionsProvided?: string[];
}

export interface EmergencyContact {
  id: string;
  name: string;
  relationship: string;
  phone: string;
  email?: string;
  altPhone?: string;
  isPrimary: boolean;
  address?: string;
  canReceiveSOS: boolean;
  whatsappEnabled: boolean;
}

export interface EmergencyEvent {
  id: string;
  timestamp: string;
  triggeredBy: string;
  status: 'active' | 'caregiver_acknowledged' | 'resolved' | 'test_call';
  notifiedContacts: string[];
  notes?: string;
}

export interface ChatMessage {
  id: string;
  conversationId: string;
  sender: 'user' | 'aura' | 'system';
  content: string;
  timestamp: string;
  structuredDraft?: {
    type: 'symptom' | 'appointment' | 'medication' | 'medication_reminder' | 'dose' | 'emergency_contact' | 'check_in' | string;
    data: any;
    confirmed: boolean;
    status: 'pending' | 'confirmed' | 'discarded';
    actionId?: string;
  };
  attachments?: {
    type: 'report' | 'image' | 'navigation' | string;
    id: string;
    name: string;
  }[];
}

export interface ChatConversation {
  id: string;
  title: string;
  lastMessageSnippet: string;
  updatedAt: string;
  createdAt: string;
}

export interface WellnessSummary {
  period: '7d' | '30d' | '90d';
  adherencePercentage: number;
  totalDosesScheduled: number;
  totalDosesTaken: number;
  checkInCompletionRate: number;
  averageSleepHours: number;
  averagePainScore: number;
  topReportedSymptoms: { symptom: string; count: number }[];
  clinicalObservations: string[];
}

export interface DailySummaryHighlight {
  category: string;
  title: string;
  status: 'good' | 'attention' | 'info' | string;
  summaryLine: string;
  items: string[];
}

export interface DailySummaryMetrics {
  dosesTotal: number;
  dosesTaken: number;
  dosesUpcoming: number;
  dosesMissed: number;
  medicationsAddedToday: number;
  checkinsToday: number;
  newPainsToday: number;
  painChangesToday: number;
  painsResolvedToday: number;
  activePainsTotal: number;
  reportsAddedToday: number;
  reportUpdatesToday: number;
  appointmentsToday: number;
  chatMessagesToday: number;
  chatbotActionsToday: number;
  sosEventsToday: number;
}

export interface DailySummaryContactInfo {
  id: string;
  name: string;
  relationship: string;
  email: string;
  phone: string;
  isPrimary: boolean;
}

export interface DailySummaryPreview {
  summaryDate: string;
  summaryDateLabel: string;
  generatedAt: string;
  elderName: string;
  elderPhone?: string;
  elderCity?: string;
  headline: string;
  plainTextSummary: string;
  metrics: DailySummaryMetrics;
  sections: DailySummaryHighlight[];
  eligibleEmailContacts: DailySummaryContactInfo[];
}

export interface DailySummaryRecipientResult {
  contactId?: string;
  name: string;
  relationship?: string;
  email: string;
  status: string;
  messageId?: string;
  error?: string;
}

export interface DailySummarySendResult {
  summaryDate: string;
  summaryDateLabel: string;
  elderName: string;
  totalTargeted: number;
  sentCount: number;
  simulatedCount: number;
  failedCount: number;
  message: string;
  recipients: DailySummaryRecipientResult[];
  summaryPreview: DailySummaryPreview;
}

export type ConversationState =
  | 'IDLE'
  | 'STARTING'
  | 'LISTENING'
  | 'PROCESSING'
  | 'RESPONDING'
  | 'INTERRUPTED'
  | 'PAUSED'
  | 'ENDING'
  | 'ENDED'
  | 'ERROR';

export type AuraLanguage = 'en' | 'te' | 'hi';
export type AuraLanguagePreference = 'auto' | AuraLanguage;

export interface ContinuousConversationSession {
  sessionId: string;
  title: string;
  initialMessage: ChatMessage;
  detectedLanguage: AuraLanguage;
  conversationState: ConversationState;
}

export interface ContinuousConversationMessageResult {
  sessionId: string;
  userMessage: ChatMessage;
  auraMessage: ChatMessage;
  detectedLanguage: AuraLanguage;
  conversationState: ConversationState;
  isExplicitEnd: boolean;
  structuredDraft?: any;
  actionResult?: any;
}


export * from './smartwatch';



