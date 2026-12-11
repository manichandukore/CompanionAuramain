import React from 'react';
import { AlertTriangle, MailCheck, PhoneCall } from 'lucide-react';
import type { ChatMessage } from '../../types';

export interface EmailedContactSummary {
  name: string;
  email: string;
  phone?: string;
}

export function extractSosAttachmentInfo(msg: ChatMessage): {
  isSosAttachment: boolean;
  emailedContacts: EmailedContactSummary[];
  sosEventId?: string;
  reportedProblem?: string;
} {
  const sosAtt = msg.attachments?.find((a) => a.type === 'sos');
  if (!sosAtt) {
    return { isSosAttachment: false, emailedContacts: [] };
  }
  try {
    const parsed = JSON.parse(sosAtt.name);
    return {
      isSosAttachment: true,
      sosEventId: parsed?.sosEventId,
      reportedProblem: parsed?.reportedProblem,
      emailedContacts: Array.isArray(parsed?.emailedContacts) ? parsed.emailedContacts : [],
    };
  } catch {
    return { isSosAttachment: true, emailedContacts: [] };
  }
}

export function isEmergencyMessage(msg: ChatMessage): boolean {
  if (msg.sender === 'user') return false;
  if (msg.attachments?.some((a) => a.type === 'sos')) return true;
  return (
    msg.content.includes('URGENT HEALTH ALERT') ||
    msg.content.includes('EMERGENCY MEDICAL WARNING') ||
    msg.content.includes('అత్యవసర ఆరోగ్య హెచ్చరిక') ||
    msg.content.includes('आपातकालीन स्वास्थ्य चेतावनी') ||
    msg.content.includes('आपातकालीन चिकित्सा चेतावनी') ||
    (msg.content.includes('112') && msg.content.includes('Ambulance'))
  );
}

interface AuraEmergencyBannerProps {
  message: ChatMessage;
  language?: 'en' | 'te' | 'hi';
}

export const AuraEmergencyBanner: React.FC<AuraEmergencyBannerProps> = ({
  message,
  language = 'en',
}) => {
  const { emailedContacts, reportedProblem } = extractSosAttachmentInfo(message);

  return (
    <div className="mt-3 p-3 rounded-xl bg-white border border-red-300 shadow-xs space-y-2.5">
      <div className="flex items-center gap-2 text-red-700 font-bold text-xs pb-1.5 border-b border-red-100">
        <AlertTriangle className="w-4 h-4 shrink-0" />
        <span>
          {language === 'te'
            ? 'తక్షణ అత్యవసర వైద్య సహాయం (India Hotlines)'
            : language === 'hi'
            ? 'तत्काल आपातकालीन चिकित्सा सहायता (India Hotlines)'
            : 'Immediate Medical Hotlines (India)'}
        </span>
      </div>

      {emailedContacts.length > 0 && (
        <div className="p-2.5 rounded-lg bg-emerald-50 border border-emerald-200 text-xs text-emerald-900">
          <div className="flex items-center gap-1.5 font-bold text-emerald-800 mb-1">
            <MailCheck className="w-4 h-4 text-emerald-700 shrink-0" />
            <span>
              {language === 'te'
                ? 'అత్యవసర కుటుంబ సభ్యులకు ఇమెయిల్ పంపబడింది:'
                : language === 'hi'
                ? 'परिवार के आपातकालीन संपर्कों को ईमेल भेजा गया:'
                : 'Emergency Email Alerts Sent Automatically:'}
            </span>
          </div>
          {reportedProblem && (
            <div className="mb-1 text-[11px] font-medium text-emerald-950 bg-white/80 rounded px-2 py-1 border border-emerald-200">
              <span className="font-bold">
                {language === 'te' ? 'ఇమెయిల్‌లో చేర్చిన సమస్య: ' : language === 'hi' ? 'ईमेल में जोड़ी गई समस्या: ' : 'Problem added to email: '}
              </span>
              &ldquo;{reportedProblem}&rdquo;
            </div>
          )}
          <ul className="space-y-0.5 pl-5 list-disc text-[11px]">
            {emailedContacts.map((c, idx) => (
              <li key={idx}>
                <span className="font-semibold">{c.name}</span> ({c.email})
                {c.phone ? ` • ${c.phone}` : ''}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 text-xs">
        <a
          href="tel:112"
          className="p-2 rounded-lg bg-red-50 hover:bg-red-100 text-red-800 font-bold text-center border border-red-200 transition-colors flex items-center justify-center gap-1.5"
        >
          <PhoneCall className="w-3.5 h-3.5 shrink-0" />
          <span>112 (Emergency)</span>
        </a>
        <a
          href="tel:102"
          className="p-2 rounded-lg bg-red-50 hover:bg-red-100 text-red-800 font-bold text-center border border-red-200 transition-colors flex items-center justify-center gap-1.5"
        >
          <PhoneCall className="w-3.5 h-3.5 shrink-0" />
          <span>102 / 108 (Ambulance)</span>
        </a>
        <a
          href="tel:14567"
          className="p-2 rounded-lg bg-red-50 hover:bg-red-100 text-red-800 font-bold text-center border border-red-200 transition-colors flex items-center justify-center gap-1.5"
        >
          <PhoneCall className="w-3.5 h-3.5 shrink-0" />
          <span>14567 (Elderline)</span>
        </a>
      </div>
    </div>
  );
};

export interface CaregiverAlertInfo {
  hasAlert: boolean;
  symptomName?: string;
  regionName?: string;
  painScore?: number;
  reportedProblem?: string;
  alertLevel?: string;
  deliveryMode?: string;
  emailedContacts: EmailedContactSummary[];
}

export function extractCaregiverAlertInfo(msg: ChatMessage): CaregiverAlertInfo {
  const att = msg.attachments?.find((a) => a.type === 'caregiver_alert');
  if (!att) {
    return { hasAlert: false, emailedContacts: [] };
  }
  try {
    const parsed = JSON.parse(att.name);
    return {
      hasAlert: true,
      symptomName: parsed?.symptomName,
      regionName: parsed?.regionName,
      painScore: parsed?.painScore,
      reportedProblem: parsed?.reportedProblem,
      alertLevel: parsed?.alertLevel,
      deliveryMode: parsed?.deliveryMode,
      emailedContacts: Array.isArray(parsed?.emailedContacts) ? parsed.emailedContacts : [],
    };
  } catch {
    return { hasAlert: true, emailedContacts: [] };
  }
}

export function hasCaregiverEmailAlert(msg: ChatMessage): boolean {
  if (msg.sender === 'user') return false;
  return Boolean(msg.attachments?.some((a) => a.type === 'caregiver_alert'));
}

export const AuraCaregiverEmailCard: React.FC<AuraEmergencyBannerProps> = ({
  message,
  language = 'en',
}) => {
  const info = extractCaregiverAlertInfo(message);
  if (!info.hasAlert) return null;

  const isHigh = info.alertLevel === 'high_pain' || (info.painScore ?? 0) >= 7;

  return (
    <div
      className={`mt-2.5 p-2.5 rounded-xl border text-xs ${
        isHigh
          ? 'bg-amber-50 border-amber-300 text-amber-950'
          : 'bg-emerald-50 border-emerald-200 text-emerald-950'
      }`}
    >
      <div className="flex items-center justify-between gap-2 font-bold mb-1">
        <span className="flex items-center gap-1.5">
          <MailCheck className={`w-4 h-4 shrink-0 ${isHigh ? 'text-amber-700' : 'text-emerald-700'}`} />
          <span>
            {language === 'te'
              ? 'మీ అబ్బాయి / కుటుంబ సభ్యులకు ఆటోమేటిక్ హెల్త్ ఇమెయిల్ పంపబడింది'
              : language === 'hi'
              ? 'आपके बेटे / परिवार को ऑटोमैटिक हेल्थ ईमेल भेजा गया'
              : 'Automatic Health Email Sent to Son / Caregiver'}
          </span>
        </span>
        {info.painScore !== undefined && (
          <span
            className={`px-1.5 py-0.5 rounded-md text-[10px] font-bold shrink-0 ${
              isHigh ? 'bg-amber-200 text-amber-900' : 'bg-emerald-200 text-emerald-900'
            }`}
          >
            {info.painScore}/10
          </span>
        )}
      </div>

      {info.symptomName && (
        <div className="text-[11px] font-semibold opacity-95 mb-1">
          {language === 'te' ? 'ఇమెయిల్‌లో చేర్చిన సమస్య: ' : language === 'hi' ? 'ईमेल में जोड़ी गई समस्या: ' : 'Problem added to email: '}
          <span className="font-bold">{info.symptomName}</span>
          {info.regionName ? ` • ${info.regionName}` : ''}
        </div>
      )}

      {info.reportedProblem && (
        <div className="text-[11px] italic opacity-90 mb-1.5 bg-white/75 rounded px-2 py-1 border border-black/10">
          &ldquo;{info.reportedProblem}&rdquo;
        </div>
      )}

      {info.emailedContacts.length > 0 && (
        <ul className="space-y-0.5 pl-4 list-disc text-[11px]">
          {info.emailedContacts.map((c, idx) => (
            <li key={idx}>
              <span className="font-semibold">{c.name}</span> ({c.email})
            </li>
          ))}
        </ul>
      )}
    </div>
  );
};

export default AuraEmergencyBanner;

