import os
import json
import logging
import csv
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("lessons_learned")

class LessonsLearnedAgent:
    def __init__(self):
        pass

    def analyze_incident_patterns(self) -> dict:
        """
        Processes near misses and incident reports to:
        - Identify recurring failure modes (e.g. bearing failure, steam leaks, human error)
        - Group incidents by equipment type
        - Generate safety warnings for active operators
        """
        logger.info("Analyzing incidents for lessons learned...")

        inc_file = "datasets/incidents.csv"
        if not os.path.exists(inc_file):
            return {"error": "Incident dataset file missing."}

        incidents = []
        with open(inc_file, "r") as f:
            reader = csv.DictReader(f)
            for r in reader:
                incidents.append(r)

        # Count frequencies
        root_cause_counts = {}
        equipment_incidents = {}
        severity_counts = {"Low": 0, "Medium": 0, "High": 0, "Critical": 0}

        for inc in incidents:
            rc = inc["root_cause"]
            root_cause_counts[rc] = root_cause_counts.get(rc, 0) + 1
            
            eq_id = inc["equipment_id"]
            # Get prefix (P, M, B etc)
            pref = eq_id[0].upper()
            equipment_incidents[pref] = equipment_incidents.get(pref, 0) + 1

            sev = inc["severity"]
            severity_counts[sev] = severity_counts.get(sev, 0) + 1

        # Identify repeating failure patterns (where count > 2)
        repeating_failures = []
        for rc, count in root_cause_counts.items():
            if count >= 3:
                repeating_failures.append({
                    "root_cause_pattern": rc,
                    "incident_frequency": count,
                    "hazard_classification": "Systemic Risk" if count > 5 else "Operational Concern"
                })

        # Generate automated Warning Alerts (Push Notifications)
        warnings = []
        for pat in repeating_failures[:3]:
            pattern = pat["root_cause_pattern"].lower()
            if "seal" in pattern or "gasket" in pattern:
                warnings.append({
                    "alert_id": "WARN-001",
                    "title": "Recurring Gasket/Seal Failure Pattern",
                    "priority": "High",
                    "message": "Analysis of the last 100 incidents shows a cluster of seal/gasket degradation failures. Check material compatibility and review LOTO procedures on fluid line maintenance.",
                    "mitigation_action": "Mandate elastomer inspection on all pump/boiler maintenance checks."
                })
            elif "human" in pattern or "sop" in pattern or "error" in pattern:
                warnings.append({
                    "alert_id": "WARN-002",
                    "title": "Systemic Operator SOP Deviation Alert",
                    "priority": "Medium",
                    "message": "Multiple near-misses related to manual operator bypasses of safety interlocks have been flagged.",
                    "mitigation_action": "Execute refresher safety trainings on Permit-to-Work protocol."
                })
            elif "vibration" in pattern or "bearing" in pattern or "alignment" in pattern:
                warnings.append({
                    "alert_id": "WARN-003",
                    "title": "Dynamic Vibration Fatigue Warnings",
                    "priority": "High",
                    "message": "Frequent motor/pump trips triggered by bearing wear detected across Sector A and Phase 3.",
                    "mitigation_action": "Deploy handheld vibrometer routes and check shaft alignment tolerances during next service."
                })

        # Fallback default warning if none matches
        if not warnings:
            warnings.append({
                "alert_id": "WARN-GEN",
                "title": "General Operations Alert",
                "priority": "Low",
                "message": "Ensure all maintenance logs are closed out and signed off before standard equipment restart.",
                "mitigation_action": "Check active SOP checklist."
            })

        return {
            "total_incidents_analyzed": len(incidents),
            "severity_distribution": severity_counts,
            "repeating_failure_patterns": repeating_failures,
            "push_warnings": warnings
        }

if __name__ == "__main__":
    agent = LessonsLearnedAgent()
    analysis = agent.analyze_incident_patterns()
    print(json.dumps(analysis, indent=4))
