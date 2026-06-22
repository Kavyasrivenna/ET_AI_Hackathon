import re
import json
from datetime import datetime

# Regex patterns
EQUIPMENT_PATTERN = re.compile(r'\b([P|M|B|V|C|T|E]-\d{3}|[P|M|B|V|C|T|E]\d{3})\b', re.IGNORECASE)
TEMP_PATTERN = re.compile(r'\b(\d+(?:\.\d+)?)\s*(?:°C|deg\s*C|celsius|C)\b', re.IGNORECASE)
PRESS_PATTERN = re.compile(r'\b(\d+(?:\.\d+)?)\s*(?:bar|psi|kpa|mpa|pressure)\b', re.IGNORECASE)
DATE_PATTERN = re.compile(r'\b(\d{4}[-/]\d{2}[-/]\d{2}|\d{2}[-/]\d{2}[-/]\d{4})\b')

OPERATORS = ["John Doe", "Mike Miller", "Sarah Connor", "Alex Mercer", "Dave Clark", "James Wilson", "Robert Chen",
             "David Attenborough", "Jane Goodall", "Arthur Dent", "Ford Prefect", "Ellen Ripley", "Leonard McCoy"]

COMPLIANCE_KEYWORDS = {
    "Factory Act": r"\b(Factory\s*Act|Section\s*\d+\s*of\s*Factory\s*Act)\b",
    "OISD Standards": r"\b(OISD|OISD-\d+|OISD\s*Standard)\b",
    "PESO Regulations": r"\b(PESO|Explosives\s*Department|PESO\s*guidelines)\b"
}

def extract_entities(text: str) -> dict:
    """
    Scans document text to extract structured industrial metadata.
    """
    if not text:
        return {}

    # Extract unique Equipment IDs (standardized to uppercase with hyphen, e.g., P101 -> P-101)
    raw_equip = EQUIPMENT_PATTERN.findall(text)
    equipment_ids = []
    for eq in raw_equip:
        eq_upper = eq.upper()
        if "-" not in eq_upper and len(eq_upper) >= 4:
            eq_standardized = f"{eq_upper[0]}-{eq_upper[1:]}"
        else:
            eq_standardized = eq_upper
        if eq_standardized not in equipment_ids:
            equipment_ids.append(eq_standardized)

    # Extract temperatures and pressures
    temperatures = [float(t) for t in TEMP_PATTERN.findall(text)]
    pressures = [float(p) for p in PRESS_PATTERN.findall(text)]
    
    # Extract Dates
    dates = DATE_PATTERN.findall(text)
    
    # Extract Operators mentioned
    operators_found = []
    for op in OPERATORS:
        if re.search(r'\b' + re.escape(op) + r'\b', text, re.IGNORECASE):
            if op not in operators_found:
                operators_found.append(op)

    # Extract Compliance & Safety standards references
    compliance_standards = []
    for standard, pattern in COMPLIANCE_KEYWORDS.items():
        if re.search(pattern, text, re.IGNORECASE):
            compliance_standards.append(standard)

    # Simple logic for safety warnings
    safety_references = []
    safety_terms = ["hazard", "fire", "leak", "shutdown", "PPE", "safety valve", "isolation", "permit to work", "LOTO"]
    for term in safety_terms:
        if re.search(r'\b' + re.escape(term) + r'\b', text, re.IGNORECASE):
            safety_references.append(term)

    return {
        "equipment_ids": equipment_ids,
        "parameters": {
            "temperatures": temperatures,
            "pressures": pressures,
            "max_extracted_temp": max(temperatures) if temperatures else None,
            "max_extracted_press": max(pressures) if pressures else None
        },
        "dates": dates,
        "operators": operators_found,
        "compliance_standards": compliance_standards,
        "safety_references": list(set(safety_references))
    }

if __name__ == "__main__":
    # Test text
    sample_text = """
    MAINTENANCE ORDER FOR CENTRIFUGAL PUMP P-101.
    On 2026-04-12, Operator Sarah Connor observed high vibration.
    The bearing temperature reached 87.5 C and system pressure rose to 12.4 bar.
    This constitutes a safety hazard. We followed OISD-117 regulations to shut down the plant.
    Permit to work was issued by John Doe.
    """
    entities = extract_entities(sample_text)
    print(json.dumps(entities, indent=4))
