import os
import json
import logging
import csv
from datetime import datetime, timedelta

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("compliance_agent")

class ComplianceIntelligenceAgent:
    def __init__(self):
        pass

    def run_compliance_check(self) -> dict:
        """
        Scans datasets (incidents, maintenance_logs, equipment_master) to:
        - Detect missing records
        - Flag safety violations
        - Verify expired certificates or audit intervals
        - Calculate overall compliance score
        """
        logger.info("Starting compliance assessment...")
        
        violations = []
        warnings = []
        compliant_records = 0
        total_checks = 0

        # Load equipment master
        eq_file = "datasets/equipment_master.csv"
        maint_file = "datasets/maintenance_logs.csv"
        inc_file = "datasets/incidents.csv"
        
        if not os.path.exists(eq_file):
            return {"error": "Dataset files missing. Cannot execute audit."}

        # Read datasets
        equipment = []
        with open(eq_file, "r") as f:
            reader = csv.DictReader(f)
            for r in reader:
                equipment.append(r)

        maintenance = []
        if os.path.exists(maint_file):
            with open(maint_file, "r") as f:
                reader = csv.DictReader(f)
                for r in reader:
                    maintenance.append(r)

        incidents = []
        if os.path.exists(inc_file):
            with open(inc_file, "r") as f:
                reader = csv.DictReader(f)
                for r in reader:
                    incidents.append(r)

        # 1. Audit Check: Check for Critical Equipment Maintenance Intervals (OISD standards)
        # Critical equipment must have maintenance at least once every 180 days.
        today = datetime.now()
        for eq in equipment:
            total_checks += 1
            if eq["criticality"] in ["High", "Critical"]:
                # Find latest maintenance
                eq_maint = [m for m in maintenance if m["equipment_id"] == eq["equipment_id"]]
                if not eq_maint:
                    violations.append({
                        "asset_id": eq["equipment_id"],
                        "regulation": "OISD-117 (Fire & Safety)",
                        "severity": "High",
                        "finding": f"No maintenance record found for high-criticality asset {eq['name']}.",
                        "action_required": "Schedule immediate preventive service and update compliance log."
                    })
                else:
                    # Parse dates and check latest
                    dates = [datetime.strptime(m["maintenance_date"], "%Y-%m-%d") for m in eq_maint]
                    latest = max(dates)
                    days_since = (today - latest).days
                    if days_since > 180:
                        violations.append({
                            "asset_id": eq["equipment_id"],
                            "regulation": "OISD-117 (Fire & Safety)",
                            "severity": "Medium",
                            "finding": f"Last maintenance for critical asset was {days_since} days ago. Maximum allowed interval is 180 days.",
                            "action_required": "Schedule priority maintenance audit within 7 days."
                        })
                    else:
                        compliant_records += 1
            else:
                compliant_records += 1

        # 2. Audit Check: PESO Pressure Vessel Certifications (PESO regulations)
        # Boiler types must undergo pressure checks and safety valve certifications.
        for eq in equipment:
            if eq["type"] == "Boiler":
                total_checks += 1
                # Check for hydrostatic test / safety valve test in maintenance description
                eq_maint = [m for m in maintenance if m["equipment_id"] == eq["equipment_id"]]
                has_safety_test = any("safety valve" in m["description"].lower() or "pressure test" in m["description"].lower() or "tube" in m["description"].lower() for m in eq_maint)
                
                if not has_safety_test:
                    violations.append({
                        "asset_id": eq["equipment_id"],
                        "regulation": "PESO Pressure Vessels Rules 2002",
                        "severity": "Critical",
                        "finding": f"No certified pressure/hydrostatic test log found for Boiler {eq['equipment_id']}.",
                        "action_required": "Arrange immediate inspector witness test to certify vessel pressure rating."
                    })
                else:
                    compliant_records += 1

        # 3. Audit Check: Incidents Regulatory Reporting (Factory Act)
        # Any 'Critical' severity incident must notify regulatory agencies.
        for inc in incidents:
            if inc["severity"] == "Critical":
                total_checks += 1
                if inc["regulatory_notified"] == "False":
                    violations.append({
                        "asset_id": inc["equipment_id"],
                        "regulation": "Factory Act 1948 - Section 88 (Reportable Accidents)",
                        "severity": "High",
                        "finding": f"Critical incident ID {inc['incident_id']} (date: {inc['incident_date']}) was not notified to the inspectorate.",
                        "action_required": "File Form 18 with local Industrial Safety & Health authorities immediately."
                    })
                else:
                    compliant_records += 1

        # Calculate score (percentage of checks that passed)
        score = round((compliant_records / total_checks) * 100, 1) if total_checks > 0 else 100.0

        report = {
            "compliance_score": score,
            "audit_date": today.strftime("%Y-%m-%d"),
            "total_checks_run": total_checks,
            "violations_detected": len(violations),
            "violations": violations,
            "warnings": warnings,
            "status": "compliant" if score >= 90.0 else "risk"
        }
        return report

if __name__ == "__main__":
    agent = ComplianceIntelligenceAgent()
    rep = agent.run_compliance_check()
    print(json.dumps(rep, indent=4))
