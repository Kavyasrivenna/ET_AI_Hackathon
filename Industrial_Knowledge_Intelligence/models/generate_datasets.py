import csv
import random
import os
from datetime import datetime, timedelta

# Create datasets directory if not exists
os.makedirs("datasets", exist_ok=True)

# Seed for reproducibility
random.seed(42)

# Helper lists
criticalities = ["Low", "Medium", "High", "Critical"]
locations = ["Sector A", "Sector B", "Area 1", "Area 2", "Phase 3", "Utility Yard"]
eq_types = ["Pump", "Compressor", "Motor", "Boiler", "Turbine", "Exchanger", "Valve"]
eq_names = {
    "Pump": "Centrifugal Pump",
    "Compressor": "Reciprocating Compressor",
    "Motor": "Induction Motor",
    "Boiler": "Steam Boiler",
    "Turbine": "Gas Turbine",
    "Exchanger": "Shell & Tube Heat Exchanger",
    "Valve": "Control Valve"
}
eq_models = {
    "Pump": "TX-100 Flow",
    "Compressor": "SuperFlow C20",
    "Motor": "PowerMax M400",
    "Boiler": "Vulcan-S Boiler",
    "Turbine": "Zephyr-3 Turbine",
    "Exchanger": "ThermoX Exchanger",
    "Valve": "FlowControl V80"
}
manufacturers = {
    "Pump": "Flowserve",
    "Compressor": "Ingersoll Rand",
    "Motor": "Siemens",
    "Boiler": "Babcock & Wilcox",
    "Turbine": "General Electric",
    "Exchanger": "Alfa Laval",
    "Valve": "Emerson"
}

operators = ["John Doe", "Mike Miller", "Sarah Connor", "Alex Mercer", "Dave Clark", "James Wilson", "Robert Chen"]
inspectors = ["David Attenborough", "Jane Goodall", "Arthur Dent", "Ford Prefect", "Ellen Ripley", "Leonard McCoy"]
maintenance_actions = {
    "Pump": ["Seal replacement", "Impeller alignment", "Oil replacement", "Bearing overhaul"],
    "Compressor": ["Piston ring replacement", "Valve replacement", "Oil filtration", "Intercooler cleaning"],
    "Motor": ["Stator winding cleanup", "Bearing lubrication", "Shaft alignment", "Carbon brush replacement"],
    "Boiler": ["Tube descaling", "Refractory repair", "Burner calibration", "Safety valve testing"],
    "Turbine": ["Blade inspection", "Rotor balancing", "Fuel nozzle cleaning", "Lube oil flush"],
    "Exchanger": ["Tube bundle cleaning", "Gasket replacement", "Pressure test", "Backwash"],
    "Valve": ["Actuator calibration", "Packing replacement", "Seat cleaning", "Positioner tuning"]
}

incident_types = ["Near Miss", "Minor Incident", "Major Accident", "Regulatory Breach"]
incident_descriptions = [
    ("Small steam leak observed on flange", "Flange bolt loosening", "Bolts tightened and gasket replaced"),
    ("High temperature trip during peak load", "Cooling water valve malfunction", "Valve serviced and system restarted"),
    ("Transient electrical surge caused motor trip", "External grid fluctuation", "Breaker reset and checks performed"),
    ("Operator bypassed standard safety interlock", "Human error / SOP deviation", "Operator retrained and warning issued"),
    ("Small lubricant spill during oil top-up", "Handling spill", "Spill kit used, cleanup completed"),
    ("High vibration detected on main shaft", "Misalignment / bearing wear", "Bearing replaced and aligned"),
    ("Safety valve popped early during operation", "Calibration drift", "Valve recalibrated and certified"),
    ("Minor gas leak from seal ring", "O-ring degradation", "O-ring replaced"),
    ("Control signal loss for 5 minutes", "Loose wiring harness", "Terminals tightened"),
    ("External paint blistering due to heat transfer", "Insulation breakdown", "Refractory insulation patched")
]

# Generate Equipment Master (100 rows)
equipment_list = []
equipment_ids = []
for i in range(1, 101):
    eq_type = random.choice(eq_types)
    eq_id = f"{eq_type[0]}-{100 + i}"
    equipment_ids.append(eq_id)
    name = f"{eq_names[eq_type]} {eq_id}"
    model = eq_models[eq_type]
    manufacturer = manufacturers[eq_type]
    
    # Installation date between 2015 and 2024
    start_date = datetime(2015, 1, 1)
    inst_date = start_date + timedelta(days=random.randint(0, 3200))
    inst_date_str = inst_date.strftime("%Y-%m-%d")
    
    loc = random.choice(locations)
    crit = random.choice(criticalities)
    
    # Operating parameters
    max_temp = round(random.uniform(60.0, 450.0), 2)
    max_press = round(random.uniform(2.0, 150.0), 2)
    
    equipment_list.append([
        eq_id, name, eq_type, model, manufacturer, inst_date_str, loc, crit, max_temp, max_press
    ])

with open("datasets/equipment_master.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow([
        "equipment_id", "name", "type", "model", "manufacturer", "installation_date", 
        "location", "criticality", "max_temperature_c", "operating_pressure_bar"
    ])
    writer.writerows(equipment_list)

# Generate Maintenance Logs (120 rows)
maintenance_logs = []
for i in range(1, 121):
    eq_id = random.choice(equipment_ids)
    # Find matching equipment type
    eq_type = [e[2] for e in equipment_list if e[0] == eq_id][0]
    
    log_date = datetime(2024, 1, 1) + timedelta(days=random.randint(0, 850))
    log_date_str = log_date.strftime("%Y-%m-%d")
    
    m_type = random.choice(["Preventive", "Corrective", "Predictive"])
    desc = random.choice(maintenance_actions[eq_type])
    performer = random.choice(operators)
    cost = round(random.uniform(100.0, 8500.0), 2)
    downtime = round(random.uniform(0.5, 18.0), 1)
    
    # 90% successful, 8% incomplete, 2% failed
    outcome = random.choices(["Successful", "Incomplete", "Failed"], weights=[90, 8, 2])[0]
    
    maintenance_logs.append([
        i, eq_id, log_date_str, m_type, desc, performer, cost, downtime, outcome
    ])

with open("datasets/maintenance_logs.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow([
        "log_id", "equipment_id", "maintenance_date", "maintenance_type", "description", 
        "performed_by", "cost", "downtime_hours", "outcome"
    ])
    writer.writerows(maintenance_logs)

# Generate Inspection Reports (110 rows)
inspection_reports = []
for i in range(1, 111):
    eq_id = random.choice(equipment_ids)
    insp_date = datetime(2024, 1, 1) + timedelta(days=random.randint(0, 850))
    insp_date_str = insp_date.strftime("%Y-%m-%d")
    inspector = random.choice(inspectors)
    
    # Parameters checked based on random ranges
    temp = round(random.uniform(40.0, 100.0), 1)
    press = round(random.uniform(1.0, 15.0), 1)
    vibe = round(random.uniform(0.5, 8.5), 2)
    param_checked = f'{{"temperature": {temp}, "pressure": {press}, "vibration": {vibe}}}'
    
    status = "Pass"
    findings = "Normal operation. All parameters within design thresholds."
    actions = "None"
    
    if vibe > 5.5 or temp > 85.0:
        status = random.choice(["Warning", "Fail"])
        if vibe > 5.5:
            findings = "High vibration levels detected on drive shaft."
            actions = "Schedule vibration analysis and bearing alignment."
        else:
            findings = "Slight thermal overload observed."
            actions = "Verify cooling water flow rate and clean radiator."
            
    inspection_reports.append([
        i, eq_id, insp_date_str, inspector, param_checked, status, findings, actions
    ])

with open("datasets/inspection_reports.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow([
        "report_id", "equipment_id", "inspection_date", "inspector", "parameters_checked", 
        "status", "findings", "actions_required"
    ])
    writer.writerows(inspection_reports)

# Generate Incidents (100 rows)
incidents = []
for i in range(1, 101):
    eq_id = random.choice(equipment_ids)
    inc_date = datetime(2024, 1, 1) + timedelta(days=random.randint(0, 850))
    inc_date_str = inc_date.strftime("%Y-%m-%d")
    
    inc_type = random.choice(incident_types)
    severity = random.choices(["Low", "Medium", "High", "Critical"], weights=[50, 35, 12, 3])[0]
    
    desc_template = random.choice(incident_descriptions)
    desc = f"{desc_template[0]} on {eq_id}"
    root_cause = desc_template[1]
    action_taken = desc_template[2]
    
    reporter = random.choice(operators)
    
    # Notify regulatory only if severity is High/Critical
    reg_notify = "True" if severity in ["High", "Critical"] else "False"
    
    incidents.append([
        i, inc_date_str, eq_id, inc_type, severity, desc, root_cause, action_taken, reporter, reg_notify
    ])

with open("datasets/incidents.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow([
        "incident_id", "incident_date", "equipment_id", "incident_type", "severity", 
        "description", "root_cause", "action_taken", "reported_by", "regulatory_notified"
    ])
    writer.writerows(incidents)

print("Generated 4 dataset files in 'datasets/' directory.")
