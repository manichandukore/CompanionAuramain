import { serverConfig } from '../config.ts';

function escapeHtml(raw: unknown): string {
  return String(raw ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function isValidEmail(email: string): boolean {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

export interface BrevoDispatchResult {
  status: 'sent' | 'simulated' | 'failed' | 'skipped';
  recipient: string;
  name: string;
  messageId?: string;
  error?: string;
}

export function isBrevoConfigured(): boolean {
  return Boolean(
    serverConfig.brevoEnabled &&
      serverConfig.brevoApiKey &&
      serverConfig.brevoSenderEmail &&
      isValidEmail(serverConfig.brevoSenderEmail)
  );
}

async function dispatchBrevoEmail(params: {
  contactName: string;
  contactEmail: string;
  subject: string;
  htmlContent: string;
  textContent?: string;
}): Promise<BrevoDispatchResult> {
  const recipientEmail = (params.contactEmail || '').trim();
  const recipientName = (params.contactName || 'Caregiver').trim();

  if (!recipientEmail || !isValidEmail(recipientEmail)) {
    return { status: 'skipped', recipient: recipientEmail, name: recipientName, error: 'Invalid or missing email' };
  }

  if (!isBrevoConfigured()) {
    return {
      status: 'simulated',
      recipient: recipientEmail,
      name: recipientName,
    };
  }

  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 12000);
    const response = await fetch(serverConfig.brevoApiUrl, {
      method: 'POST',
      headers: {
        'api-key': serverConfig.brevoApiKey,
        'Content-Type': 'application/json',
        Accept: 'application/json',
      },
      body: JSON.stringify({
        sender: {
          name: serverConfig.brevoSenderName,
          email: serverConfig.brevoSenderEmail,
        },
        to: [{ email: recipientEmail, name: recipientName }],
        subject: params.subject,
        htmlContent: params.htmlContent,
        ...(params.textContent ? { textContent: params.textContent } : {}),
      }),
      signal: controller.signal,
    });
    clearTimeout(timeoutId);

    if (response.ok) {
      const data = (await response.json().catch(() => ({}))) as { messageId?: string };
      return {
        status: 'sent',
        recipient: recipientEmail,
        name: recipientName,
        messageId: data.messageId || 'ok',
      };
    }

    const errBody = await response.text().catch(() => '');
    return {
      status: 'failed',
      recipient: recipientEmail,
      name: recipientName,
      error: `Brevo HTTP ${response.status}: ${errBody.slice(0, 180)}`,
    };
  } catch (err) {
    return {
      status: 'failed',
      recipient: recipientEmail,
      name: recipientName,
      error: (err as Error).message,
    };
  }
}

export async function sendSosEmailAlert(params: {
  elderName: string;
  elderPhone: string;
  elderAddress?: string;
  contactName: string;
  contactEmail: string;
  notes?: string;
}): Promise<BrevoDispatchResult> {
  const elderName = escapeHtml(params.elderName || 'Senior Elder');
  const elderPhone = escapeHtml(params.elderPhone || 'Not listed');
  const safeTel = String(params.elderPhone || '').replace(/[^+\d]/g, '');
  const address = escapeHtml(params.elderAddress || 'Registered Residence');
  const contactName = escapeHtml(params.contactName || 'Caregiver');
  const notes = escapeHtml(params.notes?.trim() || 'Manual emergency SOS alert triggered from Senior Sathi.');
  const timeStr = escapeHtml(new Date().toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' }));

  const htmlContent = `<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>Emergency SOS Alert</title></head>
<body style="margin:0;padding:0;background:#F7F9FC;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;color:#24364B;">
  <div style="max-width:600px;margin:20px auto;background:#FFFFFF;border-radius:16px;overflow:hidden;border:2px solid #BA1A1A;">
    <div style="background:#BA1A1A;color:#FFFFFF;padding:24px 20px;text-align:center;">
      <h1 style="margin:0;font-size:22px;font-weight:800;">CRITICAL HEALTH ALERT: SOS TRIGGERED</h1>
      <p style="margin:6px 0 0;font-size:13px;">Senior Sathi Rapid Safety Protocol</p>
    </div>
    <div style="padding:24px;">
      <p style="font-size:16px;font-weight:600;margin:0 0 12px;">Dear ${contactName},</p>
      <p style="font-size:14px;line-height:1.5;color:#526274;margin:0 0 18px;">
        <strong>${elderName}</strong> has triggered an <strong>Emergency SOS alert</strong> from Senior Sathi.
      </p>
      <div style="background:#EFF5FB;border:1px solid #DCE4EC;border-radius:12px;padding:16px;margin-bottom:18px;font-size:13px;">
        <div style="padding:6px 0;border-bottom:1px solid #DCE4EC;"><strong>Elder Name:</strong> ${elderName}</div>
        <div style="padding:6px 0;border-bottom:1px solid #DCE4EC;"><strong>Telephone:</strong> ${elderPhone}</div>
        <div style="padding:6px 0;border-bottom:1px solid #DCE4EC;"><strong>Location:</strong> ${address}</div>
        <div style="padding:6px 0;border-bottom:1px solid #DCE4EC;"><strong>Recorded At:</strong> ${timeStr} (IST)</div>
        <div style="padding:6px 0;"><strong>Notes:</strong> ${notes}</div>
      </div>
      ${safeTel ? `<a href="tel:${safeTel}" style="display:block;text-align:center;background:#BA1A1A;color:#FFFFFF;text-decoration:none;font-weight:700;font-size:15px;padding:14px 20px;border-radius:10px;margin-bottom:18px;">CALL ${elderName.toUpperCase()} DIRECTLY</a>` : ''}
      <div style="background:#F7F9FC;border:1px solid #DCE4EC;border-radius:10px;padding:12px 16px;font-size:12px;color:#526274;">
        <strong>Emergency Hotlines:</strong> 112 (National Emergency) • 102 / 108 (Ambulance) • 14567 (Senior Citizen Helpline)
      </div>
    </div>
  </div>
</body>
</html>`;

  return dispatchBrevoEmail({
    contactName: params.contactName,
    contactEmail: params.contactEmail,
    subject: `URGENT HEALTH ALERT: ${params.elderName} triggered Emergency SOS`,
    htmlContent,
    textContent: `EMERGENCY SOS ALERT: ${params.elderName} (${params.elderPhone}) triggered SOS at ${timeStr}. Notes: ${params.notes || 'Manual SOS alert.'}`,
  });
}

export async function sendCaregiverPainAlertEmail(params: {
  elderName: string;
  elderPhone: string;
  elderAddress?: string;
  contactName: string;
  contactEmail: string;
  symptomName: string;
  regionName: string;
  painScore: number;
  reportedMessage: string;
  vitalsSummary?: string;
  medicationsSummary?: string;
}): Promise<BrevoDispatchResult> {
  const elderName = escapeHtml(params.elderName || 'Senior Elder');
  const elderPhone = escapeHtml(params.elderPhone || 'Not listed');
  const safeTel = String(params.elderPhone || '').replace(/[^+\d]/g, '');
  const address = escapeHtml(params.elderAddress || 'Registered Residence');
  const contactName = escapeHtml(params.contactName || 'Family Caregiver');
  const symptomName = escapeHtml(params.symptomName || 'Health Discomfort');
  const regionName = escapeHtml(params.regionName || 'General');
  const painScore = Math.min(10, Math.max(1, Number(params.painScore) || 5));
  const reportedMessage = escapeHtml(params.reportedMessage || 'Reported pain or discomfort to Aura.');
  const vitalsSummary = escapeHtml(params.vitalsSummary || 'No recent vitals recorded.');
  const medicationsSummary = escapeHtml(params.medicationsSummary || 'Active prescription schedule on file.');
  const timeStr = escapeHtml(new Date().toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' }));

  const isHighSeverity = painScore >= 7;
  const headerBg = isHighSeverity ? '#C2410C' : '#006269';
  const severityLabel = isHighSeverity ? 'URGENT PROBLEM / HEALTH ALERT' : 'HEALTH PROBLEM UPDATE';

  const htmlContent = `<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>${severityLabel}: ${symptomName}</title></head>
<body style="margin:0;padding:0;background:#F7F9FC;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;color:#24364B;">
  <div style="max-width:620px;margin:20px auto;background:#FFFFFF;border-radius:16px;overflow:hidden;border:2px solid ${headerBg};">
    <div style="background:${headerBg};color:#FFFFFF;padding:22px 20px;text-align:center;">
      <div style="font-size:11px;font-weight:700;letter-spacing:1.2px;text-transform:uppercase;opacity:0.9;">Senior Sathi Automatic Caregiver Alert</div>
      <h1 style="margin:6px 0 0;font-size:21px;font-weight:800;">${severityLabel}: ${symptomName}</h1>
    </div>
    <div style="padding:24px;">
      <p style="font-size:16px;font-weight:600;margin:0 0 10px;">Dear ${contactName},</p>
      <p style="font-size:14px;line-height:1.55;color:#334155;margin:0 0 14px;">
        <strong>${elderName}</strong> just shared a health problem with Aura and may need your care.
      </p>
      <div style="background:#FFF7ED;border:1px solid #FDBA74;border-left:5px solid ${headerBg};border-radius:10px;padding:14px 16px;margin-bottom:16px;">
        <div style="font-size:11px;font-weight:800;text-transform:uppercase;color:${headerBg};margin-bottom:4px;">Problem Added to This Email</div>
        <div style="font-size:16px;font-weight:800;color:#0F172A;margin-bottom:4px;">${symptomName} (${regionName}) — Intensity ${painScore}/10</div>
        <div style="font-size:13px;color:#334155;"><em>&ldquo;${reportedMessage}&rdquo;</em></div>
      </div>
      <div style="background:#F8FAFC;border:1px solid #DCE4EC;border-radius:12px;padding:16px;margin-bottom:18px;font-size:13px;">
        <div style="padding:6px 0;border-bottom:1px solid #E2E8F0;"><strong>Elder Name:</strong> ${elderName}</div>
        <div style="padding:6px 0;border-bottom:1px solid #E2E8F0;"><strong>Latest Vitals:</strong> ${vitalsSummary}</div>
        <div style="padding:6px 0;border-bottom:1px solid #E2E8F0;"><strong>Current Medications:</strong> ${medicationsSummary}</div>
        <div style="padding:6px 0;"><strong>Recorded At:</strong> ${timeStr} (IST) • ${address}</div>
      </div>
      ${safeTel ? `<a href="tel:${safeTel}" style="display:block;text-align:center;background:${headerBg};color:#FFFFFF;text-decoration:none;font-weight:700;font-size:15px;padding:13px 20px;border-radius:10px;margin-bottom:14px;">CALL ${elderName.toUpperCase()} (${elderPhone})</a>` : ''}
      <p style="font-size:12px;color:#64748B;margin:0;">Sent automatically by Aura on Senior Sathi based on ${elderName}&apos;s live health conversation.</p>
    </div>
  </div>
</body>
</html>`;

  return dispatchBrevoEmail({
    contactName: params.contactName,
    contactEmail: params.contactEmail,
    subject: `${isHighSeverity ? 'URGENT ' : ''}Problem Alert for ${params.elderName}: ${params.symptomName} (${painScore}/10)`,
    htmlContent,
    textContent: `Senior Sathi Health Alert — Problem: ${params.symptomName} (${params.regionName}, ${painScore}/10). ${params.elderName} said: "${params.reportedMessage}" at ${timeStr}. Vitals: ${params.vitalsSummary || 'N/A'}. Phone: ${params.elderPhone}`,
  });
}

export async function sendDailySummaryEmail(params: {
  elderName: string;
  elderPhone?: string;
  elderCity?: string;
  summaryDateLabel: string;
  headline: string;
  plainTextSummary: string;
  metrics: {
    dosesTaken: number;
    dosesTotal: number;
    newPainsToday: number;
    painsResolvedToday: number;
    reportsAddedToday: number;
    chatMessagesToday: number;
  };
  sections: Array<{ title: string; summaryLine: string; status: string; items: string[] }>;
  contactName: string;
  contactEmail: string;
  customNote?: string;
}): Promise<BrevoDispatchResult> {
  const elderName = escapeHtml(params.elderName);
  const elderPhone = escapeHtml(params.elderPhone || 'Not listed');
  const elderCity = escapeHtml(params.elderCity || 'Registered Residence');
  const dateLabel = escapeHtml(params.summaryDateLabel);
  const headline = escapeHtml(params.headline);
  const recipient = escapeHtml(params.contactName || 'Caregiver');

  const noteHtml = params.customNote?.trim()
    ? `<div style="background:#f0fdfa;border:1px solid #99f6e4;border-left:5px solid #006269;padding:14px 16px;border-radius:8px;margin-bottom:20px;">
        <div style="font-size:12px;font-weight:700;text-transform:uppercase;color:#006269;margin-bottom:4px;">Personal Note</div>
        <div style="font-size:15px;color:#0f172a;line-height:1.5;">${escapeHtml(params.customNote.trim()).replace(/\n/g, '<br>')}</div>
      </div>`
    : '';

  const sectionsHtml = params.sections
    .map((sec) => {
      const itemsLi = sec.items
        .map((item) => `<li style="margin:6px 0;color:#1e293b;font-size:14px;line-height:1.5;">${escapeHtml(item)}</li>`)
        .join('');
      return `<div style="border:1px solid #e2e8f0;border-radius:12px;padding:16px 18px;margin-bottom:14px;background:#ffffff;">
        <h3 style="margin:0 0 6px;font-size:16px;font-weight:700;color:#0f172a;">${escapeHtml(sec.title)}</h3>
        <div style="font-size:13px;font-weight:600;color:#006269;margin-bottom:8px;">${escapeHtml(sec.summaryLine)}</div>
        <ul style="margin:0;padding-left:18px;">${itemsLi}</ul>
      </div>`;
    })
    .join('');

  const htmlContent = `<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>Daily Health Summary — ${elderName}</title></head>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;color:#1e293b;">
  <div style="max-width:680px;margin:24px auto;background:#ffffff;border-radius:16px;overflow:hidden;border:1px solid #cbd5e1;">
    <div style="background:#006269;color:#ffffff;padding:24px 28px;">
      <div style="font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:1.2px;color:#ccf3f4;margin-bottom:6px;">Senior Sathi Caregiver Update</div>
      <h1 style="margin:0;font-size:24px;font-weight:800;">Daily Health Summary for ${elderName}</h1>
      <p style="margin:8px 0 0;font-size:14px;color:#e2f8f8;">${dateLabel} • ${elderCity} • Phone: ${elderPhone}</p>
    </div>
    <div style="padding:24px 28px;">
      <p style="margin:0 0 14px;font-size:15px;color:#334155;">Dear <strong>${recipient}</strong>,</p>
      <p style="margin:0 0 18px;font-size:15px;color:#0f172a;line-height:1.55;">
        Here is today&apos;s wellness update for <strong>${elderName}</strong>: <strong>${headline}</strong>
      </p>
      ${noteHtml}
      <div style="display:flex;gap:8px;margin-bottom:18px;font-size:13px;">
        <div style="flex:1;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:12px;text-align:center;">
          <div style="font-size:18px;font-weight:800;color:#006269;">${params.metrics.dosesTaken}/${params.metrics.dosesTotal}</div>
          <div>Doses Taken</div>
        </div>
        <div style="flex:1;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:12px;text-align:center;">
          <div style="font-size:18px;font-weight:800;color:#006269;">${params.metrics.newPainsToday}/${params.metrics.painsResolvedToday}</div>
          <div>Pain New/Res.</div>
        </div>
        <div style="flex:1;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:12px;text-align:center;">
          <div style="font-size:18px;font-weight:800;color:#006269;">${params.metrics.reportsAddedToday}</div>
          <div>New Reports</div>
        </div>
      </div>
      ${sectionsHtml}
    </div>
  </div>
</body>
</html>`;

  const plainText = params.customNote?.trim()
    ? `Personal Note: ${params.customNote.trim()}\n\n${params.plainTextSummary}`
    : params.plainTextSummary;

  return dispatchBrevoEmail({
    contactName: params.contactName,
    contactEmail: params.contactEmail,
    subject: `Senior Sathi Daily Health Summary — ${params.elderName} (${params.summaryDateLabel})`,
    htmlContent,
    textContent: plainText,
  });
}
