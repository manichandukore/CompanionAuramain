"""
Senior Sathi - Brevo (Sendinblue) Transactional Email Service.
Dispatches critical emergency alerts and daily health summaries to caregivers and family contacts.
"""

import html
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import httpx

from app.core.config import settings

logger = logging.getLogger("senior_sathi.brevo")


class BrevoEmailService:
    """
    Transactional email delivery client using Brevo's v3 REST API.
    Does not require third-party SDKs; uses httpx with native connection pooling.
    """

    BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"

    @property
    def is_configured(self) -> bool:
        return bool(
            settings.BREVO_ENABLED
            and settings.BREVO_API_KEY
            and settings.BREVO_API_KEY.strip()
        )

    def _build_sos_html(
        self,
        elder_name: str,
        elder_phone: str,
        elder_address: Optional[str],
        contact_name: str,
        notes: Optional[str],
        alert_time_str: str,
    ) -> str:
        """Constructs a responsive, high-urgency clinical HTML email alert."""
        address_display = elder_address or "Registered Home Address (New Delhi)"
        notes_display = notes.strip() if notes else "Manual emergency SOS broadcast triggered by senior user."

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Emergency SOS Alert</title>
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
      margin: 0;
      padding: 0;
      background-color: #F7F9FC;
      color: #24364B;
    }}
    .email-container {{
      max-width: 600px;
      margin: 20px auto;
      background: #FFFFFF;
      border-radius: 16px;
      overflow: hidden;
      border: 2px solid #BA1A1A;
      box-shadow: 0 4px 16px rgba(186, 26, 26, 0.12);
    }}
    .alert-banner {{
      background-color: #BA1A1A;
      color: #FFFFFF;
      padding: 24px 20px;
      text-align: center;
    }}
    .alert-banner h1 {{
      margin: 0;
      font-size: 22px;
      font-weight: 800;
      letter-spacing: 0.5px;
    }}
    .alert-banner p {{
      margin: 6px 0 0 0;
      font-size: 13px;
      opacity: 0.95;
    }}
    .content-body {{
      padding: 24px 24px;
    }}
    .salutation {{
      font-size: 16px;
      font-weight: 600;
      color: #24364B;
      margin-bottom: 12px;
    }}
    .intro-text {{
      font-size: 14px;
      line-height: 1.5;
      color: #526274;
      margin-bottom: 20px;
    }}
    .patient-card {{
      background-color: #EFF5FB;
      border: 1px solid #DCE4EC;
      border-radius: 12px;
      padding: 16px;
      margin-bottom: 20px;
    }}
    .info-row {{
      display: flex;
      justify-content: space-between;
      padding: 6px 0;
      border-bottom: 1px solid #DCE4EC;
      font-size: 13px;
    }}
    .info-row:last-child {{
      border-bottom: none;
    }}
    .info-label {{
      color: #526274;
      font-weight: 600;
    }}
    .info-val {{
      color: #24364B;
      font-weight: 700;
      text-align: right;
    }}
    .call-btn {{
      display: block;
      width: 100%;
      box-sizing: border-box;
      text-align: center;
      background-color: #BA1A1A;
      color: #FFFFFF !important;
      text-decoration: none;
      font-weight: 700;
      font-size: 15px;
      padding: 14px 20px;
      border-radius: 10px;
      margin: 16px 0 20px 0;
    }}
    .action-box {{
      background-color: #FFF8E1;
      border-left: 4px solid #FFA000;
      padding: 14px;
      border-radius: 8px;
      margin-bottom: 20px;
      font-size: 13px;
      line-height: 1.5;
      color: #5D4037;
    }}
    .hotlines-grid {{
      background-color: #F7F9FC;
      border: 1px solid #DCE4EC;
      border-radius: 10px;
      padding: 12px 16px;
      margin-bottom: 20px;
      font-size: 12px;
      color: #526274;
    }}
    .footer {{
      text-align: center;
      padding: 16px;
      background-color: #F7F9FC;
      border-top: 1px solid #DCE4EC;
      font-size: 11px;
      color: #72777A;
    }}
  </style>
</head>
<body>
  <div class="email-container">
    <div class="alert-banner">
      <h1>🚨 CRITICAL HEALTH ALERT: SOS TRIGGERED</h1>
      <p>Senior Sathi Rapid Safety Protocol • Automated Dispatch</p>
    </div>

    <div class="content-body">
      <div class="salutation">Dear {contact_name},</div>
      <div class="intro-text">
        Your family member, <strong>{elder_name}</strong>, has just broadcast an <strong>Emergency SOS alert</strong> from their Senior Sathi wellness application.
      </div>

      <div class="patient-card">
        <div class="info-row">
          <span class="info-label">Elder Name:</span>
          <span class="info-val">{elder_name}</span>
        </div>
        <div class="info-row">
          <span class="info-label">Primary Telephone:</span>
          <span class="info-val">{elder_phone}</span>
        </div>
        <div class="info-row">
          <span class="info-label">Location / Address:</span>
          <span class="info-val">{address_display}</span>
        </div>
        <div class="info-row">
          <span class="info-label">Alert Recorded At:</span>
          <span class="info-val">{alert_time_str} (IST)</span>
        </div>
        <div class="info-row">
          <span class="info-label">Situation Notes:</span>
          <span class="info-val">{notes_display}</span>
        </div>
      </div>

      <a href="tel:{elder_phone}" class="call-btn">📞 CALL {elder_name.upper()} DIRECTLY</a>

      <div class="action-box">
        <strong>Recommended Immediate Action Protocol:</strong>
        <ol style="margin: 6px 0 0 16px; padding: 0;">
          <li>Contact {elder_name} immediately on their phone number above.</li>
          <li>If unreachable, immediately alert a local neighbor or family member nearby.</li>
          <li>In the event of acute distress, call the national emergency lines below right away.</li>
        </ol>
      </div>

      <div class="hotlines-grid">
        <strong>Indian Emergency Hotlines (Direct Dial):</strong><br>
        • <strong>112</strong> — National Single Emergency Response (Medical, Police, Fire)<br>
        • <strong>102 / 108</strong> — Government Rapid Ambulance Services<br>
        • <strong>14567</strong> — National Senior Citizen Helpline (Elder Line)<br>
        • <strong>(011) 2651-5050</strong> — Example Clinic Saket Emergency Desk (Dr. Example)
      </div>
    </div>

    <div class="footer">
      This is an automated priority clinical notification dispatched by Senior Sathi.<br>
      © 2026 Senior Sathi Healthcare Technologies. Elder Care Ecosystem.
    </div>
  </div>
</body>
</html>"""

    def _dispatch_brevo_email(
        self,
        contact_name: str,
        contact_email: str,
        subject: str,
        html_content: str,
        text_content: Optional[str] = None,
        email_kind: str = "email",
    ) -> Dict[str, Any]:
        """Shared Brevo REST v3 transactional dispatch with dev simulation & safe error handling."""
        if not contact_email or not contact_email.strip():
            logger.warning(f"Skipping Brevo {email_kind}: No email provided for {contact_name}")
            return {"status": "skipped", "reason": "empty_email"}

        recipient_email = contact_email.strip()
        recipient_name = contact_name.strip() or "Caregiver"

        if not self.is_configured:
            logger.warning(
                f"[BREVO SIMULATION] Brevo API Key not configured. "
                f"Simulated {email_kind} prepared for {recipient_name} <{recipient_email}>."
            )
            return {
                "status": "simulated",
                "recipient": recipient_email,
                "name": recipient_name,
                "message": "Brevo API key not configured; simulated in development",
            }

        headers = {
            "api-key": settings.BREVO_API_KEY.strip(),
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        payload: Dict[str, Any] = {
            "sender": {
                "name": settings.BREVO_SENDER_NAME,
                "email": settings.BREVO_SENDER_EMAIL,
            },
            "to": [
                {
                    "email": recipient_email,
                    "name": recipient_name,
                }
            ],
            "subject": subject,
            "htmlContent": html_content,
        }
        if text_content:
            payload["textContent"] = text_content

        try:
            with httpx.Client(timeout=12.0) as client:
                response = client.post(self.BREVO_API_URL, headers=headers, json=payload)
                if response.status_code in (200, 201, 202):
                    res_data = response.json()
                    message_id = res_data.get("messageId", "ok")
                    logger.info(
                        f"Brevo {email_kind} successfully dispatched to {recipient_email} (messageId: {message_id})"
                    )
                    return {
                        "status": "sent",
                        "recipient": recipient_email,
                        "name": recipient_name,
                        "messageId": message_id,
                    }
                logger.error(
                    f"Brevo API error ({response.status_code}) on {email_kind}: {response.text}"
                )
                return {
                    "status": "failed",
                    "recipient": recipient_email,
                    "name": recipient_name,
                    "statusCode": response.status_code,
                    "error": response.text,
                }
        except httpx.TimeoutException:
            logger.error(f"Brevo API timed out while sending {email_kind} to {recipient_email}")
            return {"status": "timeout", "recipient": recipient_email, "name": recipient_name, "error": "Request timed out"}
        except Exception as e:
            logger.error(f"Unexpected error sending Brevo {email_kind} to {recipient_email}: {str(e)}")
            return {"status": "error", "recipient": recipient_email, "name": recipient_name, "error": str(e)}

    def _build_daily_summary_html(
        self,
        summary_data: Dict[str, Any],
        contact_name: str,
        custom_note: Optional[str] = None,
    ) -> str:
        """Build a clean, calm, high-contrast teal HTML email for the elder's daily health summary."""
        elder_name = html.escape(str(summary_data.get("elder_name") or "Senior Elder"))
        elder_phone = html.escape(str(summary_data.get("elder_phone") or "Not listed"))
        elder_city = html.escape(str(summary_data.get("elder_city") or "Registered Residence"))
        date_label = html.escape(str(summary_data.get("summary_date_label") or summary_data.get("summary_date") or "Today"))
        headline = html.escape(str(summary_data.get("headline") or ""))
        recipient = html.escape(contact_name or "Caregiver")
        metrics = summary_data.get("metrics") or {}
        sections = summary_data.get("sections") or []

        custom_note_html = ""
        if custom_note and custom_note.strip():
            escaped_note = html.escape(custom_note.strip()).replace("\n", "<br>")
            custom_note_html = f"""
            <div style="background-color:#f0fdfa;border:1px solid #99f6e4;border-left:5px solid #006269;padding:14px 16px;border-radius:8px;margin-bottom:20px;">
              <div style="font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:0.6px;color:#006269;margin-bottom:4px;">Personal Note</div>
              <div style="font-size:15px;color:#0f172a;line-height:1.5;">{escaped_note}</div>
            </div>
            """

        badge_palette = {
            "good": ("#ecfdf5", "#047857", "#a7f3d0", "All Good"),
            "attention": ("#fef2f2", "#b91c1c", "#fecaca", "Needs Attention"),
            "info": ("#f8fafc", "#334155", "#cbd5e1", "Update"),
        }

        sections_html_parts: List[str] = []
        for sec in sections:
            sec_title = html.escape(str(sec.get("title") or "Summary"))
            sec_line = html.escape(str(sec.get("summary_line") or ""))
            sec_status = str(sec.get("status") or "info")
            bg, fg, border, status_label = badge_palette.get(sec_status, badge_palette["info"])
            items = sec.get("items") or []
            items_li = "".join(
                f'<li style="margin:6px 0;color:#1e293b;font-size:14px;line-height:1.5;">{html.escape(str(item))}</li>'
                for item in items
            )
            sections_html_parts.append(
                f"""
                <div style="border:1px solid #e2e8f0;border-radius:12px;padding:16px 18px;margin-bottom:14px;background-color:#ffffff;">
                  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;flex-wrap:wrap;gap:8px;">
                    <h3 style="margin:0;font-size:16px;font-weight:700;color:#0f172a;">{sec_title}</h3>
                    <span style="display:inline-block;padding:3px 10px;border-radius:999px;font-size:12px;font-weight:700;background-color:{bg};color:{fg};border:1px solid {border};">{status_label}</span>
                  </div>
                  <div style="font-size:13px;font-weight:600;color:#006269;margin-bottom:8px;">{sec_line}</div>
                  <ul style="margin:0;padding-left:18px;">{items_li}</ul>
                </div>
                """
            )

        sections_html = "\n".join(sections_html_parts)
        doses_taken = int(metrics.get("doses_taken", 0))
        doses_total = int(metrics.get("doses_total", 0))
        reports_added = int(metrics.get("reports_added_today", 0))
        new_pains = int(metrics.get("new_pains_today", 0))
        resolved_pains = int(metrics.get("pains_resolved_today", 0))
        chat_msgs = int(metrics.get("chat_messages_today", 0))

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Daily Health Summary — {elder_name}</title>
</head>
<body style="margin:0;padding:0;background-color:#f1f5f9;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#1e293b;">
  <div style="max-width:680px;margin:24px auto;background-color:#ffffff;border-radius:16px;overflow:hidden;box-shadow:0 4px 16px rgba(15,23,42,0.08);border:1px solid #cbd5e1;">
    <div style="background-color:#006269;color:#ffffff;padding:24px 28px;">
      <div style="font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:1.2px;color:#ccf3f4;margin-bottom:6px;">
        Senior Sathi Caregiver Update
      </div>
      <h1 style="margin:0;font-size:24px;font-weight:800;line-height:1.25;">Daily Health Summary for {elder_name}</h1>
      <p style="margin:8px 0 0;font-size:14px;color:#e2f8f8;">{date_label} • {elder_city} • Phone: {elder_phone}</p>
    </div>

    <div style="padding:24px 28px;">
      <p style="margin:0 0 14px;font-size:15px;color:#334155;">Dear <strong>{recipient}</strong>,</p>
      <p style="margin:0 0 18px;font-size:15px;color:#0f172a;line-height:1.55;">
        Here is today&apos;s complete wellness update for <strong>{elder_name}</strong>: <strong>{headline}</strong>
      </p>

      {custom_note_html}

      <table role="presentation" style="width:100%;border-collapse:separate;border-spacing:8px;margin:0 -8px 20px;">
        <tr>
          <td style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:12px;text-align:center;width:25%;">
            <div style="font-size:20px;font-weight:800;color:#006269;">{doses_taken}/{doses_total}</div>
            <div style="font-size:11px;font-weight:700;color:#475569;text-transform:uppercase;margin-top:2px;">Doses Taken</div>
          </td>
          <td style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:12px;text-align:center;width:25%;">
            <div style="font-size:20px;font-weight:800;color:#006269;">{new_pains} / {resolved_pains}</div>
            <div style="font-size:11px;font-weight:700;color:#475569;text-transform:uppercase;margin-top:2px;">Pain New / Res.</div>
          </td>
          <td style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:12px;text-align:center;width:25%;">
            <div style="font-size:20px;font-weight:800;color:#006269;">{reports_added}</div>
            <div style="font-size:11px;font-weight:700;color:#475569;text-transform:uppercase;margin-top:2px;">New Reports</div>
          </td>
          <td style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:12px;text-align:center;width:25%;">
            <div style="font-size:20px;font-weight:800;color:#006269;">{chat_msgs}</div>
            <div style="font-size:11px;font-weight:700;color:#475569;text-transform:uppercase;margin-top:2px;">Aura Chat Msgs</div>
          </td>
        </tr>
      </table>

      {sections_html}
    </div>

    <div style="background-color:#f8fafc;padding:16px 28px;border-top:1px solid #e2e8f0;font-size:12px;color:#64748b;text-align:center;">
      Sent by <strong>Senior Sathi</strong> Elder Care Platform • Please reach out to {elder_name} directly if any section is marked Needs Attention.
    </div>
  </div>
</body>
</html>"""

    def send_daily_summary(
        self,
        summary_data: Dict[str, Any],
        contact_name: str,
        contact_email: str,
        custom_note: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Send today's complete health & activity summary email to a single caregiver/contact."""
        elder_name = str(summary_data.get("elder_name") or "Senior Elder")
        date_label = str(summary_data.get("summary_date_label") or summary_data.get("summary_date") or "Today")
        subject = f"Senior Sathi Daily Health Summary — {elder_name} ({date_label})"
        html_content = self._build_daily_summary_html(
            summary_data=summary_data,
            contact_name=contact_name,
            custom_note=custom_note,
        )
        plain_text = str(summary_data.get("plain_text_summary") or "")
        if custom_note and custom_note.strip():
            plain_text = f"Personal Note: {custom_note.strip()}\n\n{plain_text}"

        return self._dispatch_brevo_email(
            contact_name=contact_name,
            contact_email=contact_email,
            subject=subject,
            html_content=html_content,
            text_content=plain_text,
            email_kind="daily health summary",
        )

    def send_daily_summary_batch(
        self,
        summary_data: Dict[str, Any],
        contacts: List[Dict[str, Optional[str]]],
        custom_note: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Send today's complete health & activity summary email to a list of contacts."""
        results: List[Dict[str, Any]] = []
        for contact in contacts:
            c_email = contact.get("email")
            if not c_email or not c_email.strip():
                continue
            res = self.send_daily_summary(
                summary_data=summary_data,
                contact_name=contact.get("name") or "Caregiver",
                contact_email=c_email,
                custom_note=custom_note,
            )
            res["contactId"] = contact.get("id")
            res["relationship"] = contact.get("relationship")
            results.append(res)
        return results

    def send_sos_alert(
        self,
        elder_name: str,
        elder_phone: str,
        elder_address: Optional[str],
        contact_name: str,
        contact_email: str,
        notes: Optional[str] = None,
        timestamp: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """
        Sends an emergency SOS email alert to a single contact via Brevo REST API.
        Safe for background execution; logs errors without raising unhandled exceptions.
        """
        if not timestamp:
            timestamp = datetime.now(timezone.utc)

        alert_time_str = timestamp.strftime("%A, %d %b %Y, %I:%M %p")
        subject = f"🚨 URGENT HEALTH ALERT: {elder_name} triggered Emergency SOS"
        html_content = self._build_sos_html(
            elder_name=elder_name,
            elder_phone=elder_phone,
            elder_address=elder_address,
            contact_name=contact_name,
            notes=notes,
            alert_time_str=alert_time_str,
        )
        return self._dispatch_brevo_email(
            contact_name=contact_name,
            contact_email=contact_email,
            subject=subject,
            html_content=html_content,
            email_kind="SOS alert",
        )

    def send_symptom_alert(
        self,
        elder_name: str,
        contact_name: str,
        contact_email: str,
        symptom_name: str,
        body_region: Optional[str] = None,
        pain_score: Optional[int] = None,
        onset_duration: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Send a brief, non-emergency symptom update to an opted-in caregiver."""
        safe_elder = html.escape(elder_name)
        safe_contact = html.escape(contact_name)
        safe_symptom = html.escape(symptom_name)
        safe_region = html.escape(body_region or "")
        safe_duration = html.escape(onset_duration or "Not specified")
        timestamp = datetime.now(timezone.utc).strftime("%d %b %Y, %I:%M %p UTC")
        detail_rows = ""
        if body_region:
            detail_rows += f"<li><strong>Area:</strong> {safe_region}</li>"
        if pain_score is not None:
            detail_rows += f"<li><strong>Reported pain intensity:</strong> {pain_score}/10</li>"
        if onset_duration:
            detail_rows += f"<li><strong>Duration:</strong> {safe_duration}</li>"
        subject = f"Health update for {elder_name}: {symptom_name}"
        html_content = f"""<!DOCTYPE html>
<html lang="en">
  <body style="font-family:Arial,sans-serif;color:#24364B;line-height:1.5">
    <h2 style="color:#006269">Health update from Senior Sathi</h2>
    <p>Dear {safe_contact},</p>
    <p>{safe_elder} reported a health concern through Aura. This is a routine update, not an emergency dispatch.</p>
    <ul>
      <li><strong>Concern:</strong> {safe_symptom}</li>
      {detail_rows}
      <li><strong>Reported at:</strong> {timestamp}</li>
    </ul>
    <p>Please contact {safe_elder} directly if you need more information. For urgent symptoms, call local emergency services.</p>
    <p style="font-size:12px;color:#526274">This message was sent because caregiver sharing is enabled in Senior Sathi.</p>
  </body>
</html>"""
        text_content = (
            f"Health update from Senior Sathi\n"
            f"{elder_name} reported: {symptom_name}.\n"
            + (f"Area: {body_region}.\n" if body_region else "")
            + (f"Reported pain intensity: {pain_score}/10.\n" if pain_score is not None else "")
            + (f"Duration: {onset_duration}.\n" if onset_duration else "")
            + f"Reported at: {timestamp}.\n"
            + "This is a routine update, not an emergency dispatch."
        )
        return self._dispatch_brevo_email(
            contact_name=contact_name,
            contact_email=contact_email,
            subject=subject,
            html_content=html_content,
            text_content=text_content,
            email_kind="symptom alert",
        )

    def send_sos_alerts_batch(
        self,
        elder_name: str,
        elder_phone: str,
        elder_address: Optional[str],
        contacts: List[Dict[str, str]],
        notes: Optional[str] = None,
        timestamp: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        """
        Dispatches emergency SOS emails to a batch of contacts.
        Used by FastAPI BackgroundTasks.
        """
        results = []
        for contact in contacts:
            c_name = contact.get("name", "Emergency Contact")
            c_email = contact.get("email")
            if c_email:
                res = self.send_sos_alert(
                    elder_name=elder_name,
                    elder_phone=elder_phone,
                    elder_address=elder_address,
                    contact_name=c_name,
                    contact_email=c_email,
                    notes=notes,
                    timestamp=timestamp,
                )
                results.append(res)
        return results


brevo_service = BrevoEmailService()


