"""
Aura Action Executor.
Executes READ and NAVIGATION operations via canonical domain services.
"""
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from sqlalchemy.orm import Session

from app.services.medication_service import medication_service
from app.services.symptom_service import symptom_service
from app.services.appointment_service import appointment_service
from app.services.report_service import report_service
from app.services.check_in_service import check_in_service
from app.services.analytics_service import analytics_service
from app.services.emergency_service import emergency_service
from app.services.aura.fixtures import explain_medical_report


class ActionExecutor:
    """
    Executes authorized read queries and navigation instructions.
    Enforces user isolation on every call.
    """

    @staticmethod
    def execute_read_tool(
        tool_name: str,
        arguments: Dict[str, Any],
        user_id: str,
        db: Session,
    ) -> Dict[str, Any]:
        try:
            if tool_name == "get_medications":
                is_active = arguments.get("is_active")
                meds = medication_service.list_medications(db, user_id, is_active=is_active)
                intel = medication_service.get_schedule_intelligence(db, user_id)
                return {
                    "count": len(meds),
                    "medications": [m.model_dump(by_alias=True) for m in meds],
                    "scheduleSummary": intel,
                }

            elif tool_name == "get_medication_schedule":
                target_date = arguments.get("date")
                intel = medication_service.get_schedule_intelligence(db, user_id, target_date=target_date)
                return {
                    "date": intel["focusDate"],
                    "count": len(intel["focusDoses"]),
                    "doses": intel["focusDoses"],
                    "scheduleIntelligence": intel,
                }

            elif tool_name == "get_body_map":
                status = arguments.get("status")
                symptoms = symptom_service.list_symptoms(db, user_id, status=None if status == "all" else status)
                regions = symptom_service.get_body_regions(db)
                return {
                    "symptoms_count": len(symptoms),
                    "active_symptoms": [s.model_dump(by_alias=True) for s in symptoms],
                    "total_regions": len(regions),
                }

            elif tool_name == "get_appointments":
                status = arguments.get("status")
                appointments = appointment_service.list_appointments(
                    db, user_id, status=None if status == "all" else status
                )
                return {
                    "count": len(appointments),
                    "appointments": [a.model_dump(by_alias=True) for a in appointments],
                }

            elif tool_name == "get_medical_reports":
                category = arguments.get("category")
                reports = report_service.list_reports(db, user_id, category=category)
                return {
                    "count": len(reports),
                    "reports": [r.model_dump(by_alias=True) for r in reports],
                }

            elif tool_name == "get_report_details":
                report_id = arguments.get("report_id")
                report = report_service.get_report(db, user_id, report_id)
                observations = report_service.get_observations(db, user_id, report_id)
                return {
                    "report": report.model_dump(by_alias=True),
                    "observations": [o.model_dump(by_alias=True) for o in observations],
                }

            elif tool_name == "explain_medical_report":
                report_id = arguments.get("report_id")
                explanation = explain_medical_report(report_id, user_id, db)
                return explanation

            elif tool_name == "get_checkin_history":
                start_date = arguments.get("start_date")
                end_date = arguments.get("end_date")
                checkins = check_in_service.list_checkins(db, user_id, start_date=start_date, end_date=end_date)
                return {
                    "count": len(checkins),
                    "checkins": [c.model_dump(by_alias=True) for c in checkins],
                }

            elif tool_name == "get_dashboard_summary":
                summary = analytics_service.get_dashboard_summary(db, user_id)
                return summary.model_dump(by_alias=True)

            elif tool_name == "get_health_analytics":
                period = arguments.get("period", "7d")
                overview = analytics_service.get_overview(db, user_id, period=period)
                return overview.model_dump(by_alias=True)

            elif tool_name == "get_emergency_contacts":
                contacts = emergency_service.list_contacts(db, user_id)
                guidance = emergency_service.get_emergency_guidance()
                return {
                    "contacts": [c.model_dump(by_alias=True) for c in contacts],
                    "guidance": guidance.model_dump(by_alias=True),
                }

            else:
                return {"error": f"Unknown read tool: {tool_name}"}

        except Exception as e:
            return {"error": f"Failed to execute {tool_name}: {str(e)}"}

    @staticmethod
    def execute_navigation_tool(
        tool_name: str,
        arguments: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Generates navigation directive for the frontend.
        """
        if tool_name == "navigate_to_screen":
            screen = arguments.get("screen", "/dashboard")
            reason = arguments.get("reason", "Requested by elder")
            return {
                "action": "navigate_screen",
                "screen": screen,
                "reason": reason,
            }
        elif tool_name == "open_module_form":
            module = arguments.get("module", "medication")
            prefilled = arguments.get("prefilled_data", {})
            return {
                "action": "open_module_form",
                "module": module,
                "prefilled_data": prefilled,
            }
        elif tool_name == "end_conversation":
            reason = arguments.get("reason", "Requested by elder")
            return {
                "action": "end_conversation",
                "reason": reason,
                "status": "ended",
            }
        return {}


action_executor = ActionExecutor()

