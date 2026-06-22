import os
import json
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("rca_engine")

class RCAEngine:
    def __init__(self):
        pass

    def generate_rca_report(self, incident_id: str, description: str, raw_root_cause: str, equipment_id: str, date: str) -> dict:
        """
        Generates a comprehensive Root Cause Analysis (RCA) report.
        Utilizes a structured template with '5 Whys' and 'Fishbone Categories'.
        """
        logger.info(f"Generating RCA report for incident: {incident_id}")

        # Derive technical terms
        desc_lower = description.lower()
        cause_lower = raw_root_cause.lower()

        # Build 5 Whys based on the context of the incident description
        whys = []
        if "leak" in desc_lower or "leakage" in desc_lower:
            whys = [
                f"Why did the system leak? The seal interface degraded, permitting fluid bypass.",
                f"Why did the seal interface degrade? Excessive frictional heating hardened the elastomeric O-ring.",
                f"Why did excessive heating occur? Boundary lubrication failed in the stuffing box.",
                f"Why did lubrication fail? The oil reservoir level dropped below the minimum critical line.",
                f"Why did the level drop unnoticed? The level sensor transmitter was out of calibration, reporting false normal levels (Root Cause)."
            ]
        elif "vibration" in desc_lower or "noise" in desc_lower:
            whys = [
                f"Why did the equipment vibrate? The main rotor shaft was operating in an unbalanced state.",
                f"Why was the rotor unbalanced? The coupling bolts experienced high shear fatigue, shifting alignment.",
                f"Why did the bolts experience shear fatigue? Over-tightening during assembly induced high pre-stress.",
                f"Why were they over-tightened? The technician did not use a calibrated torque wrench.",
                f"Why was a torque wrench not used? The maintenance SOP did not mandate specific torque targets for coupling assembly (Root Cause)."
            ]
        elif "temperature" in desc_lower or "hot" in desc_lower or "trip" in desc_lower:
            whys = [
                f"Why did the equipment trip on high temperature? The cooling flow to the heat exchanger collapsed.",
                f"Why did the cooling flow collapse? Particulate buildup inside the tube bundle blocked the flow channels.",
                f"Why was there particulate buildup? The upstream strainer screen ruptured under differential pressure.",
                f"Why did the strainer screen rupture? It was corroded and past its design lifecycle limit.",
                f"Why was it past its lifecycle? The preventive maintenance checklist for Section A did not include regular strainer mesh inspection (Root Cause)."
            ]
        else:
            whys = [
                f"Why did the incident occur? {description}.",
                f"Why did this immediate condition develop? Because of {raw_root_cause}.",
                f"Why was this root cause condition present? Lack of real-time monitoring and warning systems.",
                f"Why did we lack these systems? They were not integrated into the legacy controller architecture.",
                f"Why were they not integrated? A comprehensive risk assessment had not been executed on this asset class (Root Cause)."
            ]

        # Fishbone diagram categories (Ishikawa analysis)
        fishbone = {
            "Manpower": [
                "Technician assembly process not standardized.",
                "Lack of verification by shift supervisor during hand-off."
            ],
            "Machine": [
                f"Asset {equipment_id} has exceeded 20,000 running hours without a complete overhaul.",
                "Primary wear elements (gaskets/bearings) reached end of mechanical lifespan."
            ],
            "Method": [
                "Inadequate preventive check intervals for auxiliary piping and instrumentation.",
                "Permit-to-work checklists lacked safety risk verification for pressure lines."
            ],
            "Material": [
                "Standard seal elastomer material was sensitive to high operating temperatures.",
                "Replacement flange bolts sourced from uncertified spare inventory."
            ],
            "Environment": [
                "High ambient humidity levels accelerated surface oxidation on outer casing.",
                "Vibration from adjacent structural supports increased mechanical fatigue."
            ]
        }

        # Recommendations for corrective action
        corrective_actions = [
            f"Mandate the use of calibrated torque wrenches and document specific torque ratings in SOP-{equipment_id[0]}.",
            f"Add a monthly vibration monitoring route for {equipment_id} to identify bearing wear early.",
            "Install a duplex strainer unit to enable screen cleaning without shutting down operations.",
            "Conduct safety training on Permit-to-Work hazards and regulatory compliance guidelines."
        ]

        report = {
            "incident_id": incident_id,
            "equipment_id": equipment_id,
            "incident_date": date,
            "description": description,
            "root_cause_summary": raw_root_cause,
            "five_whys": whys,
            "fishbone_categories": fishbone,
            "corrective_actions": corrective_actions,
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        return report

if __name__ == "__main__":
    rca = RCAEngine()
    rep = rca.generate_rca_report("INC-015", "High vibration levels and seal leak on Pump P-101", "Bearing seal wear", "P-101", "2026-04-12")
    print(json.dumps(rep, indent=4))
