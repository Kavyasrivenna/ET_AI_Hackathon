import os
import json
import logging
import csv

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("maintenance_agent")

# Try to import joblib/pandas/numpy
try:
    import joblib
    import pandas as pd
    import numpy as np
    ML_AVAILABLE = True
except ImportError:
    ML_AVAILABLE = False

MODELS_DIR = os.path.join(os.path.dirname(__file__), "../models/saved_models")
CLASSIFIER_PATH = os.path.join(MODELS_DIR, "classifier.joblib")
REGRESSOR_PATH = os.path.join(MODELS_DIR, "regressor.joblib")
FALLBACK_PATH = os.path.join(MODELS_DIR, "model_weights.json")

class MaintenanceIntelligenceAgent:
    def __init__(self):
        self.clf = None
        self.reg = None
        self.use_fallback = True

        if ML_AVAILABLE and os.path.exists(CLASSIFIER_PATH) and os.path.exists(REGRESSOR_PATH):
            try:
                self.clf = joblib.load(CLASSIFIER_PATH)
                self.reg = joblib.load(REGRESSOR_PATH)
                self.use_fallback = False
                logger.info("Loaded scikit-learn models for inference.")
            except Exception as e:
                logger.error(f"Error loading joblib models: {str(e)}. Using fallback weights.")
                self.use_fallback = True
        else:
            self.use_fallback = True

        if self.use_fallback:
            self._load_fallback_weights()

    def _load_fallback_weights(self):
        """Loads fallback weights from JSON."""
        if os.path.exists(FALLBACK_PATH):
            with open(FALLBACK_PATH, "r") as f:
                self.weights = json.load(f)
            logger.info("Fallback weights loaded.")
        else:
            # Default weights
            self.weights = {
                "classifier": {"temp_weight": 0.1, "vibe_weight": 5.0, "threshold_low_med": 15, "threshold_med_high": 35},
                "regressor": {"base_rul": 365, "temp_factor": -0.5, "vibe_factor": -25.0}
            }
            logger.warning("No fallback model file found. Loaded internal hardcoded coefficients.")

    def predict_equipment_health(self, eq_id: str, temperature: float = 75.0, pressure: float = 8.0, vibration: float = 2.5, historical_incidents: int = 0) -> dict:
        """
        Runs inference to predict:
        - Failure Risk Level (Low, Medium, High)
        - Failure Probability (0.0 to 1.0)
        - Remaining Useful Life (RUL) in days
        - Maintenance Recommendations
        """
        # Feature vector matching: 
        # ["max_temperature_c", "operating_pressure_bar", "maint_count", "total_downtime", "avg_cost", "incident_count", "temperature", "pressure", "vibration"]
        # We fill defaults for features we don't have on the fly
        if not self.use_fallback and ML_AVAILABLE:
            try:
                # Load baseline features from equipment master if needed
                eq_type = self._get_equipment_type(eq_id)
                # Mock average feature vector
                features = [
                    150.0, # max_temp
                    20.0,  # max_press
                    2.0,   # maint_count
                    6.0,   # total_downtime
                    500.0, # avg_cost
                    historical_incidents,
                    temperature,
                    pressure,
                    vibration
                ]
                X = pd.DataFrame([features], columns=[
                    "max_temperature_c", "operating_pressure_bar", "maint_count", "total_downtime", 
                    "avg_cost", "incident_count", "temperature", "pressure", "vibration"
                ])
                
                # Predict
                risk_class = int(self.clf.predict(X)[0])
                probs = self.clf.predict_proba(X)[0]
                fail_probability = float(probs[1] * 0.5 + probs[2]) if len(probs) > 2 else float(probs[-1])
                rul_days = int(self.reg.predict(X)[0])
                
                risk_label = ["Low", "Medium", "High"][risk_class]
            except Exception as e:
                logger.error(f"Inference error: {str(e)}. Redirecting to fallback coefficients.")
                self.use_fallback = True
                self._load_fallback_weights()

        if self.use_fallback:
            # Fallback coefficient-based model
            c = self.weights["classifier"]
            r = self.weights["regressor"]
            
            # Risk score calculation
            score = (temperature * c.get("temp_weight", 0.1)) + (vibration * c.get("vibe_weight", 5.0)) + (historical_incidents * c.get("incidents_weight", 8.0))
            
            if score < c.get("threshold_low_med", 15.0):
                risk_label = "Low"
                fail_probability = round(score / 30.0, 3) # map to small probability
            elif score < c.get("threshold_med_high", 35.0):
                risk_label = "Medium"
                fail_probability = round(0.3 + (score - 15.0) / 50.0, 3)
            else:
                risk_label = "High"
                fail_probability = round(0.7 + (score - 35.0) / 100.0, 3)
                
            fail_probability = min(max(fail_probability, 0.01), 0.99)
            
            # RUL calculation
            rul_days = r.get("base_rul", 365) + (temperature * r.get("temp_factor", -0.5)) + (vibration * r.get("vibe_factor", -25.0)) + (historical_incidents * r.get("incidents_factor", -30.0))
            rul_days = int(max(min(rul_days, 365), 5))

        # Recommendations based on risk and parameters
        recommendations = []
        eq_type = self._get_equipment_type(eq_id)
        
        if vibration > 5.0:
            recommendations.append("Vibration exceeds safety limit of 5.5 mm/s. Perform dynamic balancing and inspect couplings.")
        if temperature > 85.0:
            recommendations.append("Thermal threshold crossed. Clean cooling passages and inspect cooling pump.")
        
        if risk_label == "High":
            recommendations.append(f"CRITICAL: Schedule inspection within 48 hours. Limit {eq_type} operating load if possible.")
        elif risk_label == "Medium":
            recommendations.append(f"PREVENTIVE: Schedule oil/filter replacement and alignment checks within next 14 days.")
        else:
            recommendations.append(f"ROUTINE: Perform general check and lubrication at next scheduled outage.")

        return {
            "equipment_id": eq_id,
            "equipment_type": eq_type,
            "failure_risk_level": risk_label,
            "failure_probability": fail_probability,
            "remaining_useful_life_days": rul_days,
            "recommendations": recommendations,
            "status": "success"
        }

    def _get_equipment_type(self, eq_id: str) -> str:
        """Determines prefix mapping for equipment labels."""
        if not eq_id:
            return "Asset"
        pref = eq_id[0].upper()
        mapping = {"P": "Pump", "M": "Motor", "B": "Boiler", "V": "Valve", "C": "Compressor", "T": "Turbine", "E": "Heat Exchanger"}
        return mapping.get(pref, "Asset")

if __name__ == "__main__":
    agent = MaintenanceIntelligenceAgent()
    res = agent.predict_equipment_health("P-101", temperature=92.5, pressure=10.0, vibration=5.8, historical_incidents=2)
    print(json.dumps(res, indent=4))
