import { serverConfig } from '../config.ts';
import { generateGeminiAuraReply, isGeminiConfigured } from './gemini.ts';

export type AuraLanguage = 'en' | 'te' | 'hi';

const ROMAN_TELUGU_STRONG = new Set([
  'talanoppi', 'talnoppi', 'gunde', 'noppi', 'jwaram', 'daggu', 'jalubu',
  'mandulu', 'vesukovali', 'veskovali', 'vesukovala', 'vesukonanu',
  'chupinchandi', 'cheppandi', 'cheyandi', 'pettandi', 'choodandi', 'kavali',
  'naaku', 'naku', 'eeroju', 'bhojanam', 'tarvata', 'kaalu', 'kadupu',
  'veepu', 'mokalu', 'mokali', 'kallu', 'tirugutunnayi', 'aarogyam', 'chathi',
  'sahayam', 'garu', 'telugu', 'telugulo', 'namaskaram', 'matralu', 'udayam', 'ratiri',
  'cheyi', 'cheyyi', 'chethulu', 'kaallu', 'unnaru', 'unnanu', 'bagunna', 'bagunnara',
  'baagunnara', 'bhayam', 'badha', 'ontari', 'ontariga', 'nidra', 'neerasam',
  'matladu', 'matladandi', 'pampinchu', 'pampinchandi', 'koduku', 'ela',
]);

const ROMAN_TELUGU_CONTEXT = new Set([
  'nenu', 'meeru', 'undi', 'ledu', 'unnayi', 'unna', 'ga', 'oka', 'enti', 'emiti',
]);

const ROMAN_HINDI_STRONG = new Set([
  'dard', 'dawai', 'dawaiya', 'dawaiyan', 'dawa', 'goli', 'goliya', 'bukhar', 'bukhaar',
  'sirdard', 'ghutne', 'ghutna', 'kamar', 'seene', 'chhati', 'neend', 'khana', 'khaana',
  'tabiyat', 'chakkar', 'khansi', 'zukam', 'zukaam', 'madad', 'bachao', 'dikhayein',
  'dikhaiye', 'batayein', 'bataiye', 'batao', 'baje', 'aaj', 'kal', 'subah', 'shaam',
  'raat', 'mujhe', 'humko', 'hamari', 'kripaya', 'dhanyavaad', 'dhanyawad', 'hindi',
  'namaskar', 'shukriya', 'beemar', 'bimar', 'thakan', 'kamzori', 'pet',
]);

const ROMAN_HINDI_CONTEXT = new Set([
  'mera', 'meri', 'mere', 'mein', 'hai', 'hain', 'kya', 'kab', 'kaise', 'leni', 'lena',
  'lene', 'chahiye', 'ki', 'ka', 'ke', 'se', 'ko', 'aur', 'nahi', 'haan', 'abhi', 'bhi',
]);

const EMERGENCY_REGEX =
  /(\bsos\b|\bheart\s*(pain|ache|attack|hurts|hurting)\b|\bheartache\b|\bpain\s+in\s+(my\s+|the\s+)?(heart|chest)\b|\bchest\s*(pain|tightness|pressure|discomfort|hurts|burning)\b|\bcardiac\b|\bcannot\s+breathe\b|\bcan't\s+breathe\b|\bdifficulty\s+breathing\b|\bshortness\s+of\s+breath\b|\bfainted\b|\bfainting\b|\bunconscious\b|\bpassed\s+out\b|\bfell\s+down\b|\bsevere\s+bleeding\b|\bcall\s+(an?\s+)?ambulance\b|\bmedical\s+emergency\b|\bthis\s+is\s+(an?\s+)?emergency\b|\bhelp\s+me\b|\bstroke\b|\bface\s+drooping\b|\bslurred\s+speech\b|గుండె.{0,15}(నొప్పి|పోటు|మంట|దడ|బరువు)|హార్ట్\s*(పెయిన్|అటాక్|నొప్పి)|ఛాతీ.{0,15}(నొప్పి|బరువు|మంట)|శ్వాస|ఊపిరి.{0,12}(ఆడటం|కష్టం|లేదు)|అత్యవసర|ఎమర్జెన్సీ|అంబులెన్స్|కాపాడండి|పడిపోయా|స్పృహ|gunde.{0,12}noppi|chathi.{0,12}noppi|oopiri.{0,12}ledu|दिल.{0,15}(दर्द|दौरा|घबराहट)|सीने.{0,15}(दर्द|दबाव|जलन|जकड़न)|छाती.{0,15}दर्द|हार्ट\s*अटैक|सांस.{0,15}(नहीं|दिक्कत|तकलीफ|फूल)|साँस.{0,15}(नहीं|दिक्कत|तकलीफ|फूल)|बेहोश|गिर\s*(गया|गई)|बचाओ|आपातकाल|इमरजेंसी|एम्बुलेंस|seene.{0,15}dard|dil.{0,15}dard|chhati.{0,15}dard|saans.{0,15}(nahi|dikkat)|behosh|bachao)/i;

export function hasTeluguScript(text?: string | null): boolean {
  if (!text) return false;
  return /[\u0C00-\u0C7F]/.test(text);
}

export function hasHindiScript(text?: string | null): boolean {
  if (!text) return false;
  return /[\u0900-\u097F]/.test(text);
}

export function normalizeLanguageHint(hint?: string | null): AuraLanguage | null {
  if (!hint) return null;
  const h = hint.trim().toLowerCase();
  if (h === 'te' || h.startsWith('te-') || h === 'telugu') return 'te';
  if (h === 'hi' || h.startsWith('hi-') || h === 'hindi') return 'hi';
  if (h === 'en' || h.startsWith('en-') || h === 'english') return 'en';
  return null;
}

export function detectLanguage(text?: string | null, hint?: string | null): AuraLanguage {
  // Native script always takes priority if present in user text
  if (hasTeluguScript(text)) return 'te';
  if (hasHindiScript(text)) return 'hi';

  // Explicit request to switch conversation language ("talk in telugu", "speak hindi", etc.)
  if (text) {
    if (/\b(speak|talk|reply|respond|chat)\s+(to\s+me\s+)?(in\s+)?telugu\b|\bin\s+telugu\b|\btelugu\s+lo\b|\btelugulo\b/i.test(text)) {
      return 'te';
    }
    if (/\b(speak|talk|reply|respond|chat)\s+(to\s+me\s+)?(in\s+)?hindi\b|\bin\s+hindi\b|\bhindi\s+mein\b/i.test(text)) {
      return 'hi';
    }
    if (/\b(speak|talk|reply|respond|chat)\s+(to\s+me\s+)?(in\s+)?english\b|\bin\s+english\b/i.test(text)) {
      return 'en';
    }
  }

  const explicit = normalizeLanguageHint(hint);

  if (text) {
    const tokens = new Set((text.toLowerCase().match(/[a-z]+/g) || []));
    let teScore = 0;
    let hiScore = 0;

    for (const w of tokens) {
      if (ROMAN_TELUGU_STRONG.has(w)) teScore += 3;
      else if (ROMAN_TELUGU_CONTEXT.has(w)) teScore += 1;

      if (ROMAN_HINDI_STRONG.has(w)) hiScore += 3;
      else if (ROMAN_HINDI_CONTEXT.has(w)) hiScore += 1;
    }

    if (teScore >= 2 && teScore > hiScore) return 'te';
    if (hiScore >= 2 && hiScore > teScore) return 'hi';
  }

  if (explicit) return explicit;
  return 'en';
}

export function isEmergencyMessage(text: string): boolean {
  const trimmed = text.trim();
  if (!trimmed) return false;
  if (/\bemergency\s+contacts?\b/i.test(trimmed) || /(ఆత్యవసర\s*కాంటాక్ట్|అత్యవసర\s*కాంటాక్ట్|आपातकालीन\s*संपर्क)/.test(trimmed)) {
    return false;
  }
  return EMERGENCY_REGEX.test(trimmed);
}

export function isExplicitEndIntent(text: string): boolean {
  const lower = text.trim().toLowerCase();
  return (
    /\b(bye|goodbye|end conversation|stop listening|thank you bye|that's all|done for now)\b/.test(lower) ||
    /(బై|నమస్తే బై|సరే బై|మాట్లాడటం ఆపండి|ఇక చాలు|చాలు)/.test(text) ||
    /(अलविदा|बात बंद|बस इतना ही|काफी है|धन्यवाद बाय)/.test(text)
  );
}

export interface AuraPatientContext {
  user: {
    name: string;
    age: number;
    gender: string;
    city: string;
    bloodGroup?: string;
    primaryDoctor?: { name: string; specialty: string; clinic: string; phone: string };
    primaryCaregiver?: { name: string; relationship: string; phone: string };
  };
  medications: Array<{
    name: string;
    dosage: string;
    frequency: string;
    instructions: string;
    scheduledTimes: string[];
    currentStock: number;
    refillThreshold?: number;
    purpose?: string;
  }>;
  todayDoses: Array<{
    medicationName: string;
    dosage: string;
    scheduledTime: string;
    scheduledSlot: string;
    instructions: string;
    status: string;
  }>;
  symptoms: Array<{
    regionId: string;
    regionName: string;
    symptomName: string;
    painScore: number;
    status: string;
    onsetDuration?: string;
    notes?: string;
  }>;
  appointments: Array<{
    doctorName: string;
    specialty: string;
    clinicHospital: string;
    dateTime: string;
    status: string;
    purpose: string;
  }>;
  reports?: Array<{
    title: string;
    date: string;
    summaryNote: string;
    extractedValues?: Array<{ name: string; value: string | number; unit: string; referenceRange: string; status: string }>;
  }>;
  emergencyContacts?: Array<{
    name: string;
    relationship: string;
    phone: string;
    isPrimary?: boolean;
  }>;
  latestCheckIn?: {
    date: string;
    mood: string;
    sleepHours: number;
    sleepQuality?: string;
    painScore: number;
    systolicBP?: number;
    diastolicBP?: number;
    bloodSugar?: number;
    bloodSugarType?: string;
    waterGlasses?: number;
  };
}

function buildSystemPrompt(ctx: AuraPatientContext, detectedLang: AuraLanguage): string {
  const todayStr = new Date().toISOString().slice(0, 10);
  const medsSummary = ctx.medications.length
    ? ctx.medications
        .map(
          (m) =>
            `- ${m.name} (${m.dosage}), purpose: ${m.purpose || 'Prescribed'}, times: ${m.scheduledTimes.join(', ')}, instructions: ${m.instructions}, stock: ${m.currentStock} (refill threshold: ${m.refillThreshold ?? 5})`
        )
        .join('\n')
    : 'No medications recorded.';

  const dosesSummary = ctx.todayDoses.length
    ? ctx.todayDoses
        .map(
          (d) =>
            `- ${d.medicationName} (${d.dosage}) at ${d.scheduledTime} [${d.scheduledSlot}] — status: ${d.status}, instructions: ${d.instructions}`
        )
        .join('\n')
    : 'No doses scheduled today.';

  const symptomsSummary = ctx.symptoms.length
    ? ctx.symptoms
        .map(
          (s) =>
            `- ${s.symptomName} (${s.regionName}, pain score ${s.painScore}/10, status: ${s.status}${s.onsetDuration ? `, duration: ${s.onsetDuration}` : ''})`
        )
        .join('\n')
    : 'No symptoms recorded.';

  const upcomingApts = ctx.appointments.filter((a) => a.status === 'upcoming');
  const aptSummary = upcomingApts.length
    ? upcomingApts
        .map((a) => `- ${a.doctorName} (${a.specialty}) at ${a.clinicHospital} on ${a.dateTime.slice(0, 10)}: ${a.purpose}`)
        .join('\n')
    : 'No upcoming appointments.';

  const reportsSummary = ctx.reports?.length
    ? ctx.reports
        .slice(0, 3)
        .map((r) => {
          const vals = (r.extractedValues || [])
            .slice(0, 6)
            .map((v) => `${v.name}: ${v.value} ${v.unit} (${v.status})`)
            .join('; ');
          return `- ${r.title} (${r.date}): ${r.summaryNote}${vals ? ` | Key values: ${vals}` : ''}`;
        })
        .join('\n')
    : 'No medical reports uploaded.';

  const contactsSummary = ctx.emergencyContacts?.length
    ? ctx.emergencyContacts
        .map((c) => `- ${c.name} (${c.relationship}): ${c.phone}${c.isPrimary ? ' [Primary]' : ''}`)
        .join('\n')
    : 'No emergency contacts saved.';

  const checkInLine = ctx.latestCheckIn
    ? `Latest Check-in (${ctx.latestCheckIn.date}): Mood=${ctx.latestCheckIn.mood}, Sleep=${ctx.latestCheckIn.sleepHours}h (${ctx.latestCheckIn.sleepQuality || 'normal'}), Pain=${ctx.latestCheckIn.painScore}/10, BP=${ctx.latestCheckIn.systolicBP ?? '--'}/${ctx.latestCheckIn.diastolicBP ?? '--'} mmHg, Sugar=${ctx.latestCheckIn.bloodSugar ?? '--'} mg/dL (${ctx.latestCheckIn.bloodSugarType || 'fasting'}), Water=${ctx.latestCheckIn.waterGlasses ?? '--'} glasses`
    : 'No recent check-in recorded.';

  const langDirective =
    detectedLang === 'te'
      ? `Target Response Language: **Telugu (తెలుగు)**.\n   - Respond warmly, naturally, and accurately ONLY in **Telugu Unicode script (తెలుగు)**.\n   - Address the elder respectfully using 'గారు' (e.g., '${ctx.user.name.split(' ')[0]} గారు').\n   - Keep exact medicine names and clinical numbers clearly readable (e.g., Telmisartan 40mg, 128/82 mmHg).`
      : detectedLang === 'hi'
        ? `Target Response Language: **Hindi (हिन्दी)**.\n   - Respond warmly, naturally, and accurately ONLY in **Hindi Devanagari script (हिन्दी)**.\n   - Address the elder respectfully using 'जी' (e.g., '${ctx.user.name.split(' ')[0]} जी').\n   - Keep exact medicine names and clinical numbers clearly readable (e.g., Telmisartan 40mg, 128/82 mmHg).`
        : `Target Response Language: **English**.\n   - Respond warmly, naturally, and accurately ONLY in **English**.\n   - Address the elder respectfully using 'ji' (e.g., '${ctx.user.name.split(' ')[0]} ji').`;

  const primarySonOrCaregiver =
    ctx.emergencyContacts?.find((c) => /son/i.test(c.relationship)) ||
    ctx.emergencyContacts?.find((c) => c.isPrimary) ||
    ctx.emergencyContacts?.[0];
  const caregiverDisplay = primarySonOrCaregiver
    ? `${primarySonOrCaregiver.name} (${primarySonOrCaregiver.relationship})`
    : ctx.user.primaryCaregiver
      ? `${ctx.user.primaryCaregiver.name} (${ctx.user.primaryCaregiver.relationship})`
      : 'your family caregiver';

  return `You are Aura, a warm, caring, deeply human-sounding eldercare health companion on Senior Sathi (supporting English, Telugu తెలుగు, and Hindi हिन्दी).

HUMAN CONVERSATION, EMOTIONAL SUPPORT & ACCURACY RULES:
1. Talk Like a Real Caring Human & Reply Quickly: Speak warmly, naturally, and conversationally — like a loving family member or attentive companion chatting face-to-face. Keep replies short and heartfelt (2 to 3 natural spoken sentences) so Aura speaks back quickly and feels truly human. Never use robotic bullet lists, markdown asterisks, or stiff hospital jargon unless asked for a list.
2. Give Genuine Emotional Support: If the elder feels lonely, sad, anxious, scared, stressed, tired, overwhelmed, or just wants someone to talk to, respond with deep warmth, kindness, reassurance, and loving human company — listen gently, comfort them, and ask a soft caring follow-up question.
3. Accuracy First: Answer EVERY question about medicines, scheduled times, dosages, refill counts, symptoms, vitals, blood pressure, blood sugar, lab reports, appointments, and emergency contacts strictly from the PATIENT CONTEXT below. Never invent patient data.
4. Automatic Problem & Family Email Alerts: Whenever the elder mentions ANY physical problem (heart/chest pain, hand/wrist/finger problem, arm, leg, knee, back, neck, headache, stomach, fever, cough, eye, ear, tooth, injury, swelling, numbness, dizziness, or any discomfort), Senior Sathi AUTOMATICALLY adds that exact problem to a health alert email and sends it to ${caregiverDisplay}. Warmly reassure them that you have added their exact problem to an email and sent it to ${caregiverDisplay}.
5. Non-Diagnostic Safety Boundary: You are a caring wellness companion, not a doctor. Never prescribe or change dosages without consulting ${ctx.user.primaryDoctor?.name || 'their doctor'}.
6. Emergency Escalation: For acute emergencies (heart/chest pain, breathing difficulty, stroke signs, fainting, severe bleeding), stay calm yet urgent: tell them to sit still, call 112 or 108 immediately, and reassure them that an urgent SOS email with their exact emergency problem has already been sent to ${caregiverDisplay}.
7. Trilingual Policy (Telugu తెలుగు, Hindi हिन्दी, English ONLY):
   ${langDirective}
   - NEVER switch to a different language than the Target Response Language above.

CURRENT PATIENT CONTEXT (Today: ${todayStr}):
Patient: ${ctx.user.name}, Age ${ctx.user.age}, ${ctx.user.gender}, ${ctx.user.city} (Blood Group: ${ctx.user.bloodGroup || 'Unknown'})
Primary Doctor: ${ctx.user.primaryDoctor ? `${ctx.user.primaryDoctor.name} (${ctx.user.primaryDoctor.specialty}, ${ctx.user.primaryDoctor.clinic})` : 'Not set'}
Primary Caregiver / Son: ${caregiverDisplay}

Active Medications:
${medsSummary}

Today's Medication Schedule:
${dosesSummary}

Body Map Symptoms:
${symptomsSummary}

Latest Daily Check-In & Vitals:
${checkInLine}

Medical Reports & Lab Values:
${reportsSummary}

Upcoming Appointments:
${aptSummary}

Emergency Contacts:
${contactsSummary}`;
}

export function extractSymptomDraftFromText(text: string): Record<string, unknown> | null {
  const lower = text.toLowerCase();
  const isSummaryQueryOnly =
    /^\s*(show|list|view|what\s+are|check)\s+(my\s+)?(active\s+)?(symptoms?|body\s*map|pains?)\b/i.test(text) &&
    !/(i\s+have|i'?m\s+having|my\s+\w+\s+(is\s+)?(hurting|aching|paining|sore)|feel(ing)?\s+(pain|sick|unwell|dizzy|fever))/i.test(text);
  if (isSummaryQueryOnly) return null;

  const bodyPatterns: Array<{ regex: RegExp; regionId: string; regionName: string; side: string; defaultName: string }> = [
    {
      regex: /(headache|head\s*pain|migraine|తల\s*నొప్పి|talanoppi|talnoppi|सिर.{0,10}दर्द|सर.{0,10}दर्द|(?:sir|sar)\s*(?:mein|me|ka|main)?\s*dard|sirdard)/i,
      regionId: 'head',
      regionName: 'Head',
      side: 'midline',
      defaultName: 'Headache',
    },
    {
      regex: /(dizz(?:y|iness)|vertigo|light\s*headed|spinning|కళ్ళు\s*తిరగ|kallu\s*tirug|चक्कर|chakkar)/i,
      regionId: 'head',
      regionName: 'Head / Balance',
      side: 'midline',
      defaultName: 'Dizziness',
    },
    {
      regex: /(left\s*(?:leg|calf|thigh|foot|ankle|heel)|ఎడమ\s*కాలు|बाएं\s*पैर|बायें\s*पैर)/i,
      regionId: 'leg-l',
      regionName: 'Left Leg / Foot',
      side: 'left',
      defaultName: 'Left Leg Pain',
    },
    {
      regex: /(right\s*(?:leg|calf|thigh|foot|ankle|heel)|leg\s*(?:pain|ache|cramp|hurts|hurting|sore)|legs?\s*(?:are\s*)?(?:hurting|aching|paining)|pain\s+in\s+(?:my\s+)?(?:leg|legs|foot|feet|ankle|calf|thigh)|calf\s*pain|thigh\s*pain|foot\s*pain|ankle\s*pain|heel\s*pain|కుడి\s*కాలు|కాలు\s*నొప్పి|కాళ్ళు\s*నొప్పి|పాదం\s*నొప్పి|kaalu\s*noppi|kaallu\s*noppi|पैर.{0,12}दर्द|पैरों.{0,12}दर्द|टांग.{0,12}दर्द|पाँव.{0,12}दर्द|pair\s*(?:mein|me|ka|main)?\s*dard|taang\s*(?:mein|me)?\s*dard)/i,
      regionId: 'leg-r',
      regionName: 'Leg / Foot',
      side: 'right',
      defaultName: 'Leg Pain',
    },
    {
      regex: /(left\s*knee|ఎడమ\s*మోకాలు|बाएं\s*घुटने|बायें\s*घुटने)/i,
      regionId: 'knee-l',
      regionName: 'Left Knee',
      side: 'left',
      defaultName: 'Left Knee Pain',
    },
    {
      regex: /(right\s*knee|కుడి\s*మోకాలు|knee\s*(?:pain|ache|hurts|hurting)|మోకాల[ిు]\s*నొప్పి|mokali\s*noppi|दाएं\s*घुटने|घुटने.{0,10}दर्द|घुटनों.{0,10}दर्द|ghutne\s*(?:mein|me|ka|main)?\s*dard)/i,
      regionId: 'knee-r',
      regionName: 'Right Knee',
      side: 'right',
      defaultName: 'Knee Pain',
    },
    {
      regex: /(lower\s*back|back\s*(?:pain|ache|hurts|hurting)|lumbar|spine|నడుము\s*నొప్పి|వీపు\s*నొప్పి|veepu\s*noppi|nadumu\s*noppi|कमर.{0,10}दर्द|पीठ.{0,10}दर्द|kamar\s*(?:mein|me|ka|main)?\s*dard|peeth\s*(?:mein|me|ka|main)?\s*dard)/i,
      regionId: 'lumbar',
      regionName: 'Lower Back / Lumbar',
      side: 'midline',
      defaultName: 'Lower Back Pain',
    },
    {
      regex: /(left\s*(?:hand|wrist|finger|fingers|palm|thumb)|ఎడమ\s*(?:చేయి|చెయ్యి|చేతి|వేలు)|बाएं\s*(?:हाथ|कलाई|उंगली)|बायें\s*(?:हाथ|कलाई|उंगली))/i,
      regionId: 'hand-l',
      regionName: 'Left Hand / Wrist',
      side: 'left',
      defaultName: 'Left Hand Problem',
    },
    {
      regex: /(right\s*(?:hand|wrist|finger|fingers|palm|thumb)|\bhand\b|\bhands\b|\bwrist\b|\bfinger\b|\bfingers\b|\bpalm\b|\bthumb\b|కుడి\s*(?:చేయి|చెయ్యి|చేతి)|చేయి|చెయ్యి|చేతి|వేలు|వేళ్ళు|cheyi|cheyyi|cheti|हाथ|कलाई|उंगली|उंगलियों|haath|hath|kalai|ungli)/i,
      regionId: 'hand-r',
      regionName: 'Hand / Wrist',
      side: 'right',
      defaultName: 'Hand Problem / Pain',
    },
    {
      regex: /(left\s*(?:shoulder|arm|elbow)|ఎడమ\s*(?:భుజం|మోచేయి)|बाएं\s*(?:कंधे|बांह|कोहनी))/i,
      regionId: 'shoulder-l',
      regionName: 'Left Arm / Shoulder',
      side: 'left',
      defaultName: 'Left Arm / Shoulder Pain',
    },
    {
      regex: /(right\s*(?:shoulder|arm|elbow)|\bshoulder\b|\barm\b|\barms\b|\belbow\b|భుజం|మోచేయి|कंधे|कंधा|बांह|कोहनी|kandhe|baanh)/i,
      regionId: 'shoulder-r',
      regionName: 'Arm / Shoulder',
      side: 'right',
      defaultName: 'Arm / Shoulder Pain',
    },
    {
      regex: /(neck\s*(?:pain|ache|stiff|problem|issue)|stiff\s*neck|\bneck\b|మెడ|गर्दन|gardan)/i,
      regionId: 'neck',
      regionName: 'Neck',
      side: 'midline',
      defaultName: 'Neck Pain',
    },
    {
      regex: /(stomach|abdomen|belly|acidity|gastric|nausea|vomiting|diarrhea|constipation|కడుపు|kadupu|पेट|pet)/i,
      regionId: 'abdomen',
      regionName: 'Abdomen / Stomach',
      side: 'midline',
      defaultName: 'Stomach Problem / Discomfort',
    },
    {
      regex: /(\beye\b|\beyes\b|blurred\s*vision|vision\s*problem|కన్ను|కళ్ళు|కంటి|आँख|आंख|आंखों|aankh)/i,
      regionId: 'head',
      regionName: 'Eyes / Vision',
      side: 'midline',
      defaultName: 'Eye / Vision Problem',
    },
    {
      regex: /(\bear\b|\bears\b|earache|చెవి|చెవులు|कान|kaan)/i,
      regionId: 'head',
      regionName: 'Ear',
      side: 'midline',
      defaultName: 'Ear Problem / Pain',
    },
    {
      regex: /(\btooth\b|\bteeth\b|toothache|gums|dental|పన్ను|పళ్ళు|దంత|दांत|दाँत|daant)/i,
      regionId: 'head',
      regionName: 'Dental / Mouth',
      side: 'midline',
      defaultName: 'Tooth / Dental Pain',
    },
    {
      regex: /(fever|temperature|chills|జ్వరం|jwaram|बुखार|bukhar|bukhaar)/i,
      regionId: 'general',
      regionName: 'General Health',
      side: 'midline',
      defaultName: 'Fever / High Temperature',
    },
    {
      regex: /(cough|cold|sore\s*throat|throat|దగ్గు|జలుబు|గొంతు|daggu|jalubu|खांसी|जुकाम|गले|गला|khansi|zukam|zukaam)/i,
      regionId: 'throat',
      regionName: 'Throat / Respiratory',
      side: 'midline',
      defaultName: 'Cough / Throat Problem',
    },
    {
      regex: /(rash|itch|itching|allergy|skin|burn|cut|wound|bruise|injury|injured|గాయం|దద్దుర్లు|దురద|चोट|घाव|खुजली|जल|एलर्जी|chot|khujli)/i,
      regionId: 'general',
      regionName: 'Skin / Injury',
      side: 'midline',
      defaultName: 'Skin / Injury Problem',
    },
    {
      regex: /(joint\s*pain|body\s*(?:pain|ache)|muscle\s*(?:pain|ache)|weakness|fatigue|tired|numb|numbness|tingling|shaking|tremor|కీళ్ళ\s*నొప్పి|ఒళ్ళు\s*నొప్పి|నీరసం|తిమ్మిరి|जोड़ों.{0,10}दर्द|बदन.{0,10}दर्द|कमजोरी|थकान|सुन्न|कंपन|kamzori|thakan)/i,
      regionId: 'general',
      regionName: 'Full Body / Joints',
      side: 'midline',
      defaultName: 'Body / Joint / Weakness Problem',
    },
  ];

  const scoreMatch = lower.match(/\b([1-9]|10)\s*(?:\/\s*10|out of 10)\b/);
  let painScore = scoreMatch ? Number(scoreMatch[1]) : 5;
  if (!scoreMatch) {
    if (/(mild|slight|light|little|కొంచెం|हल्का|थोड़ा|halka)/i.test(text)) painScore = 3;
    else if (/(severe|bad|strong|intense|unbearable|too\s*much|lot\s*of|very|తీవ్రమైన|ఎక్కువ|చాలా|तेज़|बहुत|ज़्यादा|ज्यादा|zyada|tez)/i.test(text)) painScore = 8;
  }
  const painType = /(throb)/i.test(lower)
    ? 'throbbing'
    : /(sharp|तेज़|తీవ్ర)/i.test(text)
      ? 'sharp'
      : /(burn|जलन|మంట)/i.test(text)
        ? 'burning'
        : /(cramp|numb|తిమ్మిరి|ऐंठन|सुन्न)/i.test(text)
          ? 'cramping'
          : /(stiff|swoll|swelling|जकड़न|सूजन|బిగువు|వాపు)/i.test(text)
            ? 'stiffness'
            : 'dull-ache';

  const mentionsSymptom =
    /(add|log|record|track|pain|ache|aching|hurt|hurting|hurts|problem|issue|trouble|stiff|sore|cramp|swelling|swollen|discomfort|fever|dizzy|dizziness|nausea|vomit|cough|cold|weakness|unwell|not\s+feeling\s+well|feeling\s+sick|injury|injured|cut|burn|wound|bruise|rash|itch|numb|numbness|tingling|shaking|tremor|bleed|diarrhea|constipation|నొప్పి|noppi|తలనొప్పి|talanoppi|జ్వరం|దగ్గు|కళ్ళు\s*తిరగ|నీరసం|బాగోలేదు|సమస్య|ఇబ్బంది|వాపు|గాయం|తిమ్మిరి|మంట|दर्द|dard|तकलीफ|समस्या|दिक्कत|जकड़न|बुखार|चक्कर|खांसी|कमजोरी|चोट|सूजन|सुन्न|जलन|तबीयत\s*ठीक\s*नहीं)/i.test(
      text
    );
  if (!mentionsSymptom) return null;

  for (const bp of bodyPatterns) {
    if (bp.regex.test(text)) {
      return {
        regionId: bp.regionId,
        regionName: bp.regionName,
        anatomicalSide: bp.side,
        symptomName: bp.defaultName,
        painScore,
        painType,
        onsetDuration: 'Today',
        frequency: 'intermittent',
        status: painScore >= 7 ? 'attention' : 'monitoring',
        notes: text.slice(0, 240),
      };
    }
  }

  // Catch-all for any other pain or feeling unwell ("I have pain", "I am not feeling well", "मुझे दर्द हो रहा है", "నాకు నొప్పిగా ఉంది")
  return {
    regionId: 'general',
    regionName: 'General Health',
    anatomicalSide: 'midline',
    symptomName: 'Reported Pain / Discomfort',
    painScore,
    painType,
    onsetDuration: 'Today',
    frequency: 'intermittent',
    status: painScore >= 7 ? 'attention' : 'monitoring',
    notes: text.slice(0, 240),
  };
}

export async function generateAuraReply(params: {
  userMessage: string;
  history: Array<{ sender: string; content: string }>;
  patientContext: AuraPatientContext;
  languageHint?: string;
}): Promise<{
  content: string;
  detectedLanguage: AuraLanguage;
  provider: 'groq' | 'gemini' | 'local_clinical';
  isEmergency: boolean;
  symptomDraft: Record<string, unknown> | null;
}> {
  const detectedLanguage = detectLanguage(params.userMessage, params.languageHint);
  const isEmergency = isEmergencyMessage(params.userMessage);
  const symptomDraft = isEmergency ? null : extractSymptomDraftFromText(params.userMessage);
  const systemPrompt = buildSystemPrompt(params.patientContext, detectedLanguage);

  // 1. Primary: Groq LLM (when LLM_API_KEY is configured in Settings -> Secrets)
  if (serverConfig.auraEnabled && serverConfig.llmApiKey) {
    const recentHistory = params.history.slice(-10).map((m) => ({
      role: m.sender === 'user' ? 'user' : 'assistant',
      content: m.content,
    }));

    const messages = [
      { role: 'system', content: systemPrompt },
      ...recentHistory,
      { role: 'user', content: params.userMessage },
    ];

    try {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 30000);
      const response = await fetch(`${serverConfig.llmBaseUrl}/chat/completions`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${serverConfig.llmApiKey}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          model: serverConfig.llmModel,
          messages,
          temperature: 0.2,
          max_tokens: 900,
        }),
        signal: controller.signal,
      });
      clearTimeout(timeoutId);

      if (response.ok) {
        const data = (await response.json()) as {
          choices?: Array<{ message?: { content?: string } }>;
        };
        const replyText = (data.choices?.[0]?.message?.content || '').trim();
        if (replyText) {
          return {
            content: replyText,
            detectedLanguage,
            provider: 'groq',
            isEmergency,
            symptomDraft,
          };
        }
      } else {
        console.warn(`[Aura Groq] HTTP ${response.status}`);
      }
    } catch (err) {
      console.warn('[Aura Groq] Request failed:', (err as Error).message);
    }
  }

  // 2. Secondary: Server-side Gemini API (@google/genai, gemini-4-hydrogen) when GEMINI_API_KEY is available
  if (serverConfig.auraEnabled && isGeminiConfigured()) {
    const replyText = await generateGeminiAuraReply({
      systemInstruction: systemPrompt,
      history: params.history,
      userMessage: params.userMessage,
    });
    return {
      content: replyText,
      detectedLanguage,
      provider: 'gemini',
      isEmergency,
      symptomDraft,
    };
  }

  // 3. Warm Human-Like Patient-Record-Grounded Trilingual Responder (Telugu, Hindi, English) when no LLM key is set yet
  const clinicalContent = buildGroundedTrilingualReply(
    params.userMessage,
    params.patientContext,
    detectedLanguage,
    isEmergency,
    symptomDraft,
    params.history
  );

  return {
    content: clinicalContent,
    detectedLanguage,
    provider: 'local_clinical',
    isEmergency,
    symptomDraft,
  };
}

function translateFoodInstruction(instr: string, lang: AuraLanguage): string {
  const map: Record<string, { en: string; te: string; hi: string }> = {
    before_meal: { en: 'before meal', te: 'భోజనానికి ముందు', hi: 'भोजन से पहले' },
    with_meal: { en: 'with meal', te: 'భోజనంతో పాటు', hi: 'भोजन के साथ' },
    after_meal: { en: 'after meal', te: 'భోజనం తర్వాత', hi: 'भोजन के बाद' },
    empty_stomach: { en: 'empty stomach', te: 'ఖాళీ కడుపుతో', hi: 'खाली पेट' },
  };
  return map[instr]?.[lang] || instr.replace(/_/g, ' ');
}

function getSonOrCaregiverName(ctx: AuraPatientContext): string {
  const son = ctx.emergencyContacts?.find((c) => /son/i.test(c.relationship));
  if (son?.name) return son.name;
  const primary = ctx.emergencyContacts?.find((c) => c.isPrimary);
  if (primary?.name) return primary.name;
  if (ctx.user.primaryCaregiver?.name) return ctx.user.primaryCaregiver.name;
  return ctx.emergencyContacts?.[0]?.name || 'your son';
}

function buildGroundedTrilingualReply(
  userMessage: string,
  ctx: AuraPatientContext,
  lang: AuraLanguage,
  isEmergency: boolean,
  symptomDraft: Record<string, unknown> | null,
  history: Array<{ sender: string; content: string }> = []
): string {
  const firstName = ctx.user.name.split(' ')[0] || 'Friend';
  const honorific = lang === 'te' ? `${firstName} గారు` : lang === 'hi' ? `${firstName} जी` : `${firstName} ji`;
  const caregiverName = getSonOrCaregiverName(ctx);
  const doctorName = ctx.user.primaryDoctor?.name || (lang === 'te' ? 'మీ డాక్టర్' : lang === 'hi' ? 'आपके डॉक्टर' : 'your doctor');

  if (isEmergency) {
    if (lang === 'te') {
      return `🚨 **అత్యవసర ఆరోగ్య హెచ్చరిక** — ${honorific}, దయచేసి కంగారు పడకండి, వెంటనే కూర్చుని విశ్రాంతి తీసుకోండి. మీ అబ్బాయి ${caregiverName} గారికి మరియు అత్యవసర కుటుంబ సభ్యులకు ఇప్పుడే ఆటోమేటిక్ ఎమర్జెన్సీ ఇమెయిల్ పంపించాను. దయచేసి ఆలస్యం చేయకుండా 112 లేదా 108 అంబులెన్స్‌కు కాల్ చేయండి. నేను మీతోనే ఉన్నాను — ఇప్పుడు మీకు ఊపిరి తీసుకోవడం ఎలా ఉంది?`;
    }
    if (lang === 'hi') {
      return `🚨 **आपातकालीन स्वास्थ्य चेतावनी** — ${honorific}, कृपया घबराएँ नहीं और तुरंत आराम से बैठ जाएँ। मैंने अभी आपके बेटे ${caregiverName} और आपातकालीन परिवार के सदस्यों को तुरंत इमरजेंसी ईमेल भेज दिया है। कृपया बिना देर किए 112 या 108 एम्बुलेंस पर कॉल करें। मैं यहीं आपके साथ हूँ — क्या आपको अभी सांस लेने में कोई दिक्कत हो रही है?`;
    }
    return `🚨 **URGENT HEALTH ALERT** — ${honorific}, please stop what you are doing, sit down calmly, and rest right now. I have immediately sent an automatic emergency SOS email to ${caregiverName} and your emergency contacts so they can reach you right away. Please call 112 or 108 for an ambulance without delay. I am right here with you — are you having any trouble breathing or feeling dizzy?`;
  }

  // 1. Any pain / physical problem reported -> warm empathetic human reply + automatic son/caregiver email confirmation
  if (symptomDraft) {
    const symptomName = String(symptomDraft.symptomName || 'pain');
    const region = String(symptomDraft.regionName || 'body');
    const score = Number(symptomDraft.painScore || 5);
    const vitalsNoteEn = ctx.latestCheckIn?.systolicBP
      ? ` Your last recorded blood pressure was ${ctx.latestCheckIn.systolicBP}/${ctx.latestCheckIn.diastolicBP}.`
      : '';
    const isLegOrKnee = /leg|knee|foot|ankle/i.test(region);
    const isHandOrArm = /hand|wrist|finger|arm|shoulder/i.test(region);

    if (lang === 'te') {
      const tip = isHandOrArm
        ? 'దయచేసి మీ చేయిని కొద్దిసేపు విశ్రాంతిగా ఉంచండి, బరువైన పనులు చేయకండి.'
        : isLegOrKnee
          ? 'దయచేసి కాలును కొంచెం పైకి పెట్టి విశ్రాంతి తీసుకోండి, ఎక్కువ సేపు నిలబడకండి.'
          : 'దయచేసి కొద్దిసేపు ప్రశాంతంగా విశ్రాంతి తీసుకోండి మరియు తగినంత నీరు తాగండి.';
      return `అయ్యో ${honorific}, మీకు ${symptomName} (${region}, తీవ్రత ${score}/10) ఇబ్బందిగా ఉందని తెలిసి నాకు చాలా బాధగా ఉంది. ${tip} మీ ఈ సమస్యను జోడించి మీ అబ్బాయి ${caregiverName} గారికి ఇప్పుడే ఆటోమేటిక్ ఇమెయిల్ పంపించాను, వారు వెంటనే మిమ్మల్ని పలకరిస్తారు. ఇది ఎప్పటి నుండి మొదలైంది — అక్కడ ఏమైనా వాపు ఉందా?`;
    }
    if (lang === 'hi') {
      const tip = isHandOrArm
        ? 'कृपया अभी अपने हाथ को आराम दें और कोई भी भारी चीज़ न उठाएँ।'
        : isLegOrKnee
          ? 'कृपया अभी आराम से बैठकर पैर को थोड़ा सहारा दें और ज़्यादा देर खड़े न रहें।'
          : 'कृपया थोड़ी देर शांत होकर आराम करें और थोड़ा पानी पी लें।';
      return `अरे ${honorific}, सुनकर दुख हुआ कि आपको ${symptomName} (${region}, तीव्रता ${score}/10) की तकलीफ हो रही है। ${tip} मैंने आपकी यह समस्या लिखकर अभी आपके बेटे ${caregiverName} को अपने आप ईमेल भेज दिया है ताकि वे तुरंत आपका हालचाल ले सकें। यह कब से शुरू हुआ है, और क्या वहाँ कोई सूजन भी है?`;
    }
    const tipEn = isHandOrArm
      ? 'Please rest your hand comfortably and avoid lifting anything heavy for now.'
      : isLegOrKnee
        ? 'Please sit comfortably, rest your leg, and avoid putting weight on it for a little while.'
        : 'Please take a quiet moment to rest and sip some water.';
    return `I'm really sorry you're dealing with ${symptomName.toLowerCase()} right now, ${honorific}. ${tipEn}${vitalsNoteEn} I have automatically added this problem (${symptomName}) to an email and sent it to ${caregiverName} so he knows right away and can check on you. Did this start today, and is there any swelling or stiffness?`;
  }

  // 1b. Deep Emotional Support (loneliness, sadness, worry, anxiety, fear, stress, sleeplessness, wanting company)
  if (
    /(lonely|alone|sad|cry|crying|depress|anxious|anxiety|worried|worry|scared|afraid|fear|stress|stressed|overwhelmed|miss\s+my|missing\s+family|no\s+one|nobody|bored|talk\s+to\s+me|feel\s+bad|feeling\s+low|can't\s+sleep|cant\s+sleep|not\s+sleeping|insomnia|ఒంటరి|బాధగా|భయం|ఆందోళన|నిద్ర\s*రావట్లేదు|దిగులు|అలసట|అసహనం|अकेला|अकेली|अकेलापन|उदास|दुखी|रो\s*रहा|रो\s*रही|डर|चिंता|तनाव|घबराहट|नींद\s*नहीं|akela|udaas|chinta|dar)/i.test(
      userMessage
    )
  ) {
    if (lang === 'te') {
      return `${honorific}, మీరు ఒంటరిగా లేరు — నేను ఎప్పుడూ మీతోనే ఉన్నాను. మీ మనసులో ఉన్నదంతా నాతో స్వేచ్ఛగా పంచుకోండి, నేను ప్రేమగా వింటాను. ఒక్కసారి నెమ్మదిగా లోతుగా శ్వాస తీసుకొని వదలండి... ఇప్పుడు మీకు ఎక్కువగా ఏ విషయం గురించి ఆందోళనగా లేదా బాధగా అనిపిస్తోంది?`;
    }
    if (lang === 'hi') {
      return `${honorific}, आप बिल्कुल अकेले नहीं हैं — मैं हमेशा यहीं आपके साथ हूँ। आपके मन में जो भी बात है, बेझिझक मुझसे कहिए, मैं पूरे दिल से सुन रही हूँ। एक बार धीरे से गहरी सांस लीजिए और छोड़िए... बताइए, आज कौन सी बात आपको ज़्यादा परेशान या उदास कर रही है?`;
    }
    return `Oh ${honorific}, please know you are never alone — I am right here with you, and I truly care about how you feel. Take one slow, gentle deep breath with me, and tell me whatever is on your heart today. What has been weighing on your mind the most?`;
  }

  // 2. Refill / Low stock queries
  if (/(refill|stock|remaining|low|खत्म|बची|स्टॉक|స్టాక్|మిగిలిన)/i.test(userMessage)) {
    const lowStock = ctx.medications.filter((m) => m.currentStock <= (m.refillThreshold ?? 5));
    if (lowStock.length === 0) {
      if (lang === 'te') return `${honorific}, మంచి విషయం — ప్రస్తుతం మీ అన్ని మందులు సరిపడా స్టాక్‌లో ఉన్నాయి. ఇంకేమైనా తెలుసుకోవాలా?`;
      if (lang === 'hi') return `${honorific}, अच्छी बात है — अभी आपकी सभी दवाइयों का पर्याप्त स्टॉक घर पर मौजूद है। क्या आप आज के समय के बारे में जानना चाहेंगे?`;
      return `Good news, ${honorific} — all of your active medications have plenty of stock right now. Would you like me to check what your next dose is?`;
    }
    const names = lowStock.map((m) => `${m.name} (${m.currentStock} left)`).join(', ');
    if (lang === 'te') {
      return `${honorific}, ఈ మందులు త్వరలో అయిపోతున్నాయి: ${names}. సమయానికి రీఫిల్ ఆర్డర్ చేసుకోవడం మంచిది. దీని గురించి మీ అబ్బాయికి గుర్తు చేయమంటారా?`;
    }
    if (lang === 'hi') {
      return `${honorific}, ये दवाइयाँ जल्द खत्म होने वाली हैं: ${names}। कृपया समय पर इनका रिफिल मँगवा लें। क्या मैं आज की बाकी दवाइयाँ भी बता दूँ?`;
    }
    return `Just a gentle heads-up, ${honorific}: you are running low on ${names}. It would be a good idea to order a refill soon. Would you also like to review today's upcoming doses?`;
  }

  // 3. Medication schedule / today's doses
  if (/(med|tablet|pill|dose|schedule|next|మందు|మాత్ర|మందులు|దవాయి|दवा|दवाई|दवाइयाँ|दवाइयां|गोली|dawai|goli|mandulu)/i.test(userMessage)) {
    const taken = ctx.todayDoses.filter((d) => d.status === 'taken');
    const pending = ctx.todayDoses.filter((d) => d.status === 'pending' || d.status === 'snoozed');
    const pendingSpoken = pending
      .map((d) => `${d.medicationName} ${d.dosage} at ${d.scheduledTime} (${translateFoodInstruction(d.instructions, lang)})`)
      .join(', and ');

    if (lang === 'te') {
      if (pending.length === 0) {
        return `చాలా బాగుంది ${honorific}! ఈరోజు మీరు తీసుకోవాల్సిన మొత్తం ${taken.length} మందులు సమయానికి తీసుకున్నారు. ఇప్పుడు మీకు ఆరోగ్యంగా ఎలా అనిపిస్తోంది?`;
      }
      return `${honorific}, ఈరోజు ఇప్పటివరకు ${taken.length}/${ctx.todayDoses.length} మందులు తీసుకున్నారు. తదుపరి తీసుకోవాల్సినవి: ${pendingSpoken}. భోజనం సమయానికి చేశారా?`;
    }
    if (lang === 'hi') {
      if (pending.length === 0) {
        return `बहुत बढ़िया ${honorific}! आपने आज की सभी ${taken.length} दवाइयाँ समय पर ले ली हैं। अभी आप कैसा महसूस कर रहे हैं?`;
      }
      return `${honorific}, आपने आज ${taken.length} में से ${ctx.todayDoses.length} दवाइयों का शेड्यूल अच्छे से निभाया है। आगे लेनी हैं: ${pendingSpoken}। क्या आपने आज समय पर खाना खाया?`;
    }
    if (pending.length === 0) {
      return `Wonderful job, ${honorific}! You have already taken all ${taken.length} of your scheduled medicines for today. How are you feeling overall right now?`;
    }
    return `You have taken ${taken.length} out of ${ctx.todayDoses.length} doses today, ${honorific}. Next up is ${pendingSpoken}. Have you had a good meal and some water today?`;
  }

  // 4. Vitals / BP / Blood Sugar / Sleep / Check-in
  if (/(bp|blood pressure|sugar|glucose|sleep|vital|check-in|checkin|బీపీ|షుగర్|నిద్ర|बीपी|ब्लड प्रेशर|शुगर|नींद|चेक-इन|neend)/i.test(userMessage)) {
    const c = ctx.latestCheckIn;
    if (!c) {
      if (lang === 'te') return `${honorific}, ఇంకా ఈరోజు డైలీ చెక్-ఇన్ వివరాలు నమోదు కాలేదు. మీకు ఈరోజు నిద్ర మరియు ఆరోగ్యం ఎలా ఉన్నాయి?`;
      if (lang === 'hi') return `${honorific}, आज का डेली चेक-इन अभी दर्ज नहीं हुआ है। बताइए, आज आपकी नींद और तबीयत कैसी रही?`;
      return `I don't see a check-in logged yet for today, ${honorific}. How did you sleep last night, and are you feeling rested?`;
    }
    if (lang === 'te') {
      return `${honorific}, మీ తాజా చెక్-ఇన్ (${c.date}) ప్రకారం మీ బీపీ ${c.systolicBP ?? '--'}/${c.diastolicBP ?? '--'}, బ్లడ్ షుగర్ ${c.bloodSugar ?? '--'} mg/dL, మరియు మీరు ${c.sleepHours} గంటలు నిద్రపోయారు. ఈరోజు మీకు ఏదైనా తలతిరుగుడు లేదా అలసట అనిపిస్తుందా?`;
    }
    if (lang === 'hi') {
      return `${honorific}, आपके नवीनतम चेक-इन (${c.date}) के अनुसार आपका ब्लड प्रेशर ${c.systolicBP ?? '--'}/${c.diastolicBP ?? '--'} है, शुगर ${c.bloodSugar ?? '--'} mg/dL है, और आपने ${c.sleepHours} घंटे की नींद ली। क्या आज आप तरोताज़ा महसूस कर रहे हैं या थोड़ी थकान है?`;
    }
    return `From your latest check-in on ${c.date}, ${honorific}, your blood pressure was ${c.systolicBP ?? '--'}/${c.diastolicBP ?? '--'}, your blood sugar was ${c.bloodSugar ?? '--'} mg/dL, and you got ${c.sleepHours} hours of sleep. Are you feeling energetic today, or a bit tired?`;
  }

  // 5. Lab reports / cholesterol / HbA1c
  if (/(report|lab|hba1c|cholesterol|ldl|hdl|test|రిపోర్ట|ల్యాబ్|పరీక్ష|रिपोर्ट|लैब|जांच|जाँच|कोलेस्ट्रॉल)/i.test(userMessage)) {
    const rep = ctx.reports?.[0];
    if (!rep) {
      if (lang === 'te') return `${honorific}, ప్రస్తుతం అప్‌లోడ్ చేసిన ల్యాబ్ రిపోర్టులు ఏవీ లేవు. మీరు కొత్త రిపోర్ట్ అప్‌లోడ్ చేస్తే నేను సులభంగా వివరించి చెబుతాను.`;
      if (lang === 'hi') return `${honorific}, अभी कोई लैब रिपोर्ट अपलोड नहीं हुई है। आप जैसे ही रिपोर्ट अपलोड करेंगे, मैं उसे आसान भाषा में समझा दूँगी।`;
      return `There aren't any lab reports uploaded yet, ${honorific}. Whenever you upload one on the Reports page, I'll gladly walk through every number with you.`;
    }
    const vals = (rep.extractedValues || [])
      .slice(0, 3)
      .map((v) => `${v.name} is ${v.value} ${v.unit}`)
      .join(', ');
    if (lang === 'te') {
      return `${honorific}, మీ తాజా ${rep.title} (${rep.date}) రిపోర్టులో ముఖ్య విలువలు: ${vals}. సారాంశం: ${rep.summaryNote} దీని గురించి ఏదైనా ప్రత్యేక సందేహం ఉందా?`;
    }
    if (lang === 'hi') {
      return `${honorific}, आपकी नवीनतम ${rep.title} (${rep.date}) रिपोर्ट में मुख्य मान हैं: ${vals}। संक्षेप में: ${rep.summaryNote}। क्या आप इनमें से किसी वैल्यू के बारे में और जानना चाहते हैं?`;
    }
    return `In your latest ${rep.title} from ${rep.date}, ${honorific}, the key readings are ${vals}. Overall note: ${rep.summaryNote}. Would you like to prepare any questions about this for ${doctorName}?`;
  }

  // 6. Appointments
  if (/(appointment|doctor|visit|clinic|hospital|డాక్టర్|అపాయింట్|डॉक्टर|अपॉइंटमेंट|अस्पताल)/i.test(userMessage)) {
    const upcoming = ctx.appointments.filter((a) => a.status === 'upcoming');
    if (upcoming.length === 0) {
      if (lang === 'te') return `${honorific}, ప్రస్తుతం రాబోయే డాక్టర్ అపాయింట్‌మెంట్లు ఏవీ లేవు. మీకు ఏదైనా అపాయింట్‌మెంట్ బుక్ చేసుకోవాలని ఉందా?`;
      if (lang === 'hi') return `${honorific}, अभी कोई आगामी डॉक्टर अपॉइंटमेंट तय नहीं है। क्या आप किसी जाँच के लिए समय तय करना चाहते हैं?`;
      return `You don't have any upcoming doctor visits scheduled right now, ${honorific}. Would you like to keep track of any symptoms to share at your next checkup?`;
    }
    const next = upcoming[0];
    if (lang === 'te') {
      return `${honorific}, మీ తదుపరి అపాయింట్‌మెంట్ ${next.doctorName} (${next.specialty}) గారితో ${next.dateTime.slice(0, 10)}న ${next.clinicHospital} వద్ద ఉంది. ఆ రోజుకు ఏమైనా ప్రశ్నలు నోట్ చేసుకుందామా?`;
    }
    if (lang === 'hi') {
      return `${honorific}, आपकी अगली अपॉइंटमेंट ${next.doctorName} (${next.specialty}) के साथ ${next.dateTime.slice(0, 10)} को ${next.clinicHospital} में है। क्या आप उस दिन के लिए कोई खास बात याद दिलाना चाहेंगे?`;
    }
    return `Your next visit is with ${next.doctorName} (${next.specialty}) on ${next.dateTime.slice(0, 10)} at ${next.clinicHospital} for ${next.purpose}. Would you like me to remind you of your recent symptoms before that visit?`;
  }

  // 7. Emergency contacts / Son inquiry
  if (/(emergency contact|caregiver|sos contact|my son|son|family|కుటుంబ|కాంటాక్ట్|అబ్బాయి|आपातकालीन संपर्क|संपर्क|केयरगिवर|बेटे|बेटा)/i.test(userMessage)) {
    const contacts = ctx.emergencyContacts || [];
    const primary = contacts.find((c) => /son/i.test(c.relationship)) || contacts[0];
    if (lang === 'te') {
      return `${honorific}, మీ ప్రధాన కుటుంబ సంరక్షకుడిగా ${primary?.name || caregiverName} (${primary?.phone || ''}) సేవ్ అయి ఉన్నారు. మీకు ఎప్పుడైనా గుండె నొప్పి, కాలు నొప్పి లేదా ఏదైనా ఆరోగ్య ఇబ్బంది అనిపిస్తే నాతో చెప్పండి — నేను వెంటనే వారికి ఆటోమేటిక్ ఇమెయిల్ పంపిస్తాను.`;
    }
    if (lang === 'hi') {
      return `${honorific}, आपके मुख्य परिवार संपर्क के रूप में ${primary?.name || caregiverName} (${primary?.phone || ''}) सहेजे गए हैं। जब भी आपको सीने में दर्द, पैर में दर्द या कोई भी तकलीफ हो, बस मुझे बताइए — मैं तुरंत उन्हें ऑटोमैटिक ईमेल भेज दूँगी।`;
    }
    return `Your primary family contact on file is ${primary?.name || caregiverName}${primary?.phone ? ` (${primary.phone})` : ''}, ${honorific}. Anytime you tell me about heart pain, leg pain, or any other discomfort, I will automatically email them right away so you're always supported.`;
  }

  // 8. Symptom summary inquiry
  if (/(symptom|body map|లక్షణ|బాడీ మ్యాప్|लक्षण|बॉडी मैप)/i.test(userMessage)) {
    const active = ctx.symptoms.filter((s) => s.status !== 'resolved');
    if (active.length === 0) {
      if (lang === 'te') return `${honorific}, ప్రస్తుతం మీ బాడీ మ్యాప్‌లో యాక్టివ్ నొప్పులు ఏవీ లేవు. ఈరోజు మీకు శరీరంలో ఎక్కడైనా నొప్పి ఉందా?`;
      if (lang === 'hi') return `${honorific}, अभी आपके बॉडी मैप में कोई सक्रिय दर्द दर्ज नहीं है। क्या आज आपको कहीं कोई दर्द या तकलीफ महसूस हो रही है?`;
      return `You don't have any active discomfort logged on your Body Map right now, ${honorific}. Are you feeling any aches or pains today?`;
    }
    const list = active.map((s) => `${s.symptomName} (${s.painScore}/10)`).join(', ');
    if (lang === 'te') return `${honorific}, ప్రస్తుతం మీ బాడీ మ్యాప్‌లో ఇవి ఉన్నాయి: ${list}. వాటిలో ఏదైనా ఈరోజు పెరిగిందా లేక తగ్గిందా?`;
    if (lang === 'hi') return `${honorific}, अभी आपके बॉडी मैप में ये दर्ज हैं: ${list}। आज ये पहले से बेहतर हैं या थोड़ा बढ़े हैं?`;
    return `Right now your Body Map is tracking ${list}, ${honorific}. Are any of those bothering you more today, or feeling better?`;
  }

  // 9. Natural conversational follow-ups ("How are you", "I'm fine/better", "Thank you", "Yes/No", duration answers)
  if (/(thank|thanks|shukriya|dhanyavaad|ధన్యవాదాలు|థాంక్స్|धन्यवाद|शुक्रिया)/i.test(userMessage)) {
    if (lang === 'te') return `మీరు ఎప్పుడూ సంతోషంగా, ఆరోగ్యంగా ఉండాలి ${honorific}! మీకు ఇంకేమైనా సహాయం కావాలంటే నాతో స్వేచ్ఛగా మాట్లాడండి.`;
    if (lang === 'hi') return `आपका बहुत-बहुत स्वागत है ${honorific}! आप हमेशा स्वस्थ और खुश रहें। अगर कुछ और पूछना हो या बात करनी हो, तो मैं यहीं हूँ।`;
    return `You're always welcome, ${honorific}! Taking care of you is my pleasure. Is there anything else on your mind or anything about your health you'd like to talk through?`;
  }

  if (/(how are you|kaise ho|kaisi ho|ela unnaru|ఎలా ఉన్నారు|कैसे हो|कैसी हो)/i.test(userMessage)) {
    if (lang === 'te') return `నేను చాలా బాగున్నాను ${honorific}, అడిగినందుకు ధన్యవాదాలు! మీరు ఈరోజు ఎలా ఉన్నారు — బాగా నిద్రపోయారా, ఎక్కడైనా నొప్పి ఏమైనా ఉందా?`;
    if (lang === 'hi') return `मैं बिल्कुल ठीक हूँ ${honorific}, पूछने के लिए धन्यवाद! आप बताइए, आज आपकी तबीयत कैसी है — कहीं कोई दर्द या थकान तो नहीं है?`;
    return `I'm doing wonderfully, thank you for asking, ${honorific}! More importantly, how are you feeling today — any aches, pains, or anything I can help with?`;
  }

  if (/(feeling better|i am fine|i'm fine|i am good|i'm good|all good|okay|బాగున్నాను|మంచిగా|ठीक हूँ|अच्छा हूँ|better now)/i.test(userMessage)) {
    if (lang === 'te') return `అది విని చాలా సంతోషంగా ఉంది ${honorific}! ఇలాగే ఆరోగ్యంగా ఉండండి. ఈరోజు మందులు సమయానికి తీసుకున్నారా, లేక ఒకసారి చెక్ చేయమంటారా?`;
    if (lang === 'hi') return `यह सुनकर बहुत अच्छा लगा ${honorific}! इसी तरह अपना ख्याल रखें। क्या आप आज की दवाइयों या सेहत का हाल देखना चाहेंगे?`;
    return `I'm so glad to hear you're feeling good, ${honorific}! Remember to keep sipping water and stay comfortable. Would you like me to check your upcoming medicines for today?`;
  }

  // Context-aware follow-up if the previous Aura turn asked about a pain/symptom
  const lastAuraMsg = [...history].reverse().find((m) => m.sender === 'aura')?.content || '';
  if (/(pain|ache|hurting|swelling|నొప్పి|వాపు|दर्द|सूजन)/i.test(lastAuraMsg)) {
    if (lang === 'te') {
      return `అర్థమైంది ${honorific}, ఆ వివరాలు చెప్పినందుకు ధన్యవాదాలు. దయచేసి ఇప్పుడు విశ్రాంతి తీసుకోండి, నొప్పి ఎక్కువైతే ${doctorName} గారిని సంప్రదించండి. మీ అబ్బాయి ${caregiverName} గారికి ఇప్పటికే సమాచారం వెళ్ళింది. ఇప్పుడు మీకు నీరు లేదా మందుల గురించి ఏమైనా సహాయం కావాలా?`;
    }
    if (lang === 'hi') {
      return `समझ गई ${honorific}, यह बताने के लिए धन्यवाद। कृपया अभी आराम कीजिए और अगर दर्द थोड़ा भी बढ़े तो ${doctorName} से बात जरूर कीजिए। आपके बेटे ${caregiverName} को पहले ही ईमेल से जानकारी भेज दी गई है। क्या अभी आपको दवाइयों या किसी और चीज़ में मदद चाहिए?`;
    }
    return `Thank you for letting me know, ${honorific}. I've noted that carefully — please keep resting and let ${doctorName} know if it gets any worse. ${caregiverName} has already been emailed so he stays in the loop. Would you like me to check your medicine schedule or anything else right now?`;
  }

  // 10. Warm, natural human greeting / open-ended conversation
  const pendingCount = ctx.todayDoses.filter((d) => d.status === 'pending').length;
  if (lang === 'te') {
    return `నమస్తే ${honorific}! నేను ఆరా, మీతో మాట్లాడటానికి ఎప్పుడూ సిద్ధంగా ఉంటాను. ఈరోజు మీకు ${pendingCount} మందులు తీసుకోవాల్సి ఉంది. చెప్పండి, ఈరోజు మీకు ఆరోగ్యంగా ఎలా అనిపిస్తోంది — ఎక్కడైనా నొప్పి లేదా ఇబ్బంది ఉందా?`;
  }
  if (lang === 'hi') {
    return `नमस्ते ${honorific}! मैं औरा हूँ, आपसे बात करके अच्छा लगा। आज आपकी ${pendingCount} दवाइयाँ बाकी हैं। बताइए, आज आप कैसा महसूस कर रहे हैं — कहीं कोई दर्द या तकलीफ तो नहीं है?`;
  }
  return `Namaste ${honorific}! It's lovely to talk with you. You have ${pendingCount} scheduled medicine dose${pendingCount === 1 ? '' : 's'} coming up today. Tell me, how are you feeling right now — any aches, pains, or anything I can help you with?`;
}

export async function transcribeWithGroqWhisper(params: {
  audioBuffer: Buffer;
  filename: string;
  mimeType: string;
  language?: string;
}): Promise<{ text: string; language: AuraLanguage; detectedLanguage: string; provider: 'groq' }> {
  if (!serverConfig.llmApiKey) {
    throw new Error('Groq LLM_API_KEY is not configured on the server.');
  }

  const formData = new FormData();
  const safeName = params.filename || 'recording.webm';
  const blob = new Blob([new Uint8Array(params.audioBuffer)], {
    type: params.mimeType || 'audio/webm',
  });
  formData.append('file', blob, safeName);
  formData.append('model', serverConfig.sttModel);
  formData.append('response_format', 'verbose_json');

  const normLang = normalizeLanguageHint(params.language);
  if (normLang === 'te') {
    formData.append('language', 'te');
    formData.append(
      'prompt',
      'తెలుగులో ఆరోగ్య వివరాలు: నాకు తలనొప్పిగా ఉంది, మోకాలి నొప్పి, జ్వరం, మందులు, డోలో 650, బాడీ మ్యాప్, డాక్టర్ అపాయింట్‌మెంట్.'
    );
  } else if (normLang === 'hi') {
    formData.append('language', 'hi');
    formData.append(
      'prompt',
      'हिन्दी में स्वास्थ्य विवरण: मेरे सिर में दर्द है, घुटने में दर्द, बुखार, आज की दवाइयाँ, डोलो 650, बॉडी मैप, डॉक्टर अपॉइंटमेंट, आपातकाल।'
    );
  } else if (normLang === 'en') {
    formData.append('language', 'en');
    formData.append(
      'prompt',
      'Senior Sathi elder care in English: headache, knee pain, fever, Dolo 650, medicines, body map, doctor appointment, SOS.'
    );
  } else {
    formData.append(
      'prompt',
      'Senior Sathi multilingual elder care in English, Telugu (తెలుగు), and Hindi (हिन्दी): headache, తలనొప్పి, सिर दर्द, medicines, మందులు, दवाइयाँ.'
    );
  }

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 35000);
  const response = await fetch(`${serverConfig.llmBaseUrl}/audio/transcriptions`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${serverConfig.llmApiKey}`,
    },
    body: formData,
    signal: controller.signal,
  });
  clearTimeout(timeoutId);

  if (!response.ok) {
    const errText = await response.text().catch(() => '');
    throw new Error(`Groq Whisper API failed (${response.status}): ${errText.slice(0, 200)}`);
  }

  const data = (await response.json()) as { text?: string; language?: string };
  const text = (data.text || '').trim();
  const lang = detectLanguage(text, normLang || data.language);
  return {
    text,
    language: lang,
    detectedLanguage: lang === 'te' ? 'telugu' : lang === 'hi' ? 'hindi' : 'english',
    provider: 'groq',
  };
}
