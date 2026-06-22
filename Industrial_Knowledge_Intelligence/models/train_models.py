import os
import csv
import json
import random
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("train_models")

# Try to import ML libraries
try:
    import numpy as np
    import pandas as pd
    from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
    from sklearn.model_selection import train_test_split
    import joblib
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    logger.warning("scikit-learn/pandas/joblib is not installed. Will save rule-based model coefficients to JSON instead.")

MODELS_DIR = os.path.join(os.path.dirname(__file__), "../models/saved_models")
os.makedirs(MODELS_DIR, exist_ok=True)

def train_and_save_models():
    # File paths
    eq_file = "datasets/equipment_master.csv"
    maint_file = "datasets/maintenance_logs.csv"
    insp_file = "datasets/inspection_reports.csv"
    inc_file = "datasets/incidents.csv"

    # Verify files exist
    for f in [eq_file, maint_file, insp_file, inc_file]:
        if not os.path.exists(f):
            logger.error(f"Required file {f} does not exist. Cannot train.")
            return

    if SKLEARN_AVAILABLE:
        try:
            logger.info("Starting model training using scikit-learn...")
            # Load datasets
            eq_df = pd.read_csv(eq_file)
            maint_df = pd.read_csv(maint_file)
            insp_df = pd.read_csv(insp_file)
            inc_df = pd.read_csv(inc_file)

            # Summarize logs
            maint_summary = maint_df.groupby("equipment_id").agg(
                maint_count=("log_id", "count"),
                total_downtime=("downtime_hours", "sum"),
                avg_cost=("cost", "mean")
            ).reset_index()

            # Summarize incidents
            inc_summary = inc_df.groupby("equipment_id").size().reset_index(name="incident_count")

            # Parse inspections to get average parameters
            insp_list = []
            for _, row in insp_df.iterrows():
                try:
                    params = json.loads(row["parameters_checked"])
                    params["equipment_id"] = row["equipment_id"]
                    insp_list.append(params)
                except Exception:
                    pass
            
            if insp_list:
                insp_parsed_df = pd.DataFrame(insp_list)
                insp_summary = insp_parsed_df.groupby("equipment_id").mean().reset_index()
            else:
                insp_summary = pd.DataFrame(columns=["equipment_id", "temperature", "pressure", "vibration"])

            # Merge everything with Equipment Master
            df = eq_df.merge(maint_summary, on="equipment_id", how="left")
            df = df.merge(inc_summary, on="equipment_id", how="left")
            df = df.merge(insp_summary, on="equipment_id", how="left")

            # Fill NaNs
            df["maint_count"] = df["maint_count"].fillna(0)
            df["total_downtime"] = df["total_downtime"].fillna(0)
            df["avg_cost"] = df["avg_cost"].fillna(0)
            df["incident_count"] = df["incident_count"].fillna(0)
            df["temperature"] = df["temperature"].fillna(70.0)
            df["pressure"] = df["pressure"].fillna(8.0)
            df["vibration"] = df["vibration"].fillna(2.5)

            # Generate target variables
            # 1. Failure risk (High, Medium, Low) - Based on criticality, incidents, temp, vibration
            np.random.seed(42)
            noise = np.random.normal(0, 5, len(df))
            risk_score = (
                (df["incident_count"] * 15) + 
                (df["vibration"] * 12) + 
                ((df["temperature"] - 60) * 0.2) + 
                (df["criticality"].map({"Low": 5, "Medium": 10, "High": 20, "Critical": 30})) + 
                noise
            )
            
            # Map score to labels (0: Low, 1: Medium, 2: High)
            df["failure_risk_score"] = risk_score
            df["failure_label"] = pd.qcut(risk_score, 3, labels=[0, 1, 2]).astype(int)

            # 2. Remaining Useful Life (RUL in days)
            # High vibration, higher temperature, and high incident count reduce RUL
            base_rul = 365.0
            rul = base_rul - (df["vibration"] * 25) - ((df["temperature"] - 60) * 0.5) - (df["incident_count"] * 30) - (df["total_downtime"] * 2)
            df["RUL_days"] = np.clip(rul, 10, 365)

            # Features
            features = ["max_temperature_c", "operating_pressure_bar", "maint_count", "total_downtime", "avg_cost", "incident_count", "temperature", "pressure", "vibration"]
            X = df[features]
            
            # Train Classifier
            y_cls = df["failure_label"]
            clf = RandomForestClassifier(n_estimators=50, random_state=42)
            clf.fit(X, y_cls)
            joblib.dump(clf, os.path.join(MODELS_DIR, "classifier.joblib"))

            # Train Regressor
            y_reg = df["RUL_days"]
            reg = RandomForestRegressor(n_estimators=50, random_state=42)
            reg.fit(X, y_reg)
            joblib.dump(reg, os.path.join(MODELS_DIR, "regressor.joblib"))

            # Save dataset summary for quick fallback
            model_summary = {
                "features": features,
                "feature_importances_classifier": clf.feature_importances_.tolist(),
                "feature_importances_regressor": reg.feature_importances_.tolist(),
                "average_rul": float(df["RUL_days"].mean()),
                "status": "success"
            }
            with open(os.path.join(MODELS_DIR, "model_summary.json"), "w") as f:
                json.dump(model_summary, f, indent=4)

            logger.info("Successfully trained and saved Classifier and Regressor models.")
            return
        except Exception as e:
            logger.error(f"Error during model training: {str(e)}")

    # Fallback weights generation
    logger.info("Generating fallback coefficients JSON model...")
    # Generate weights for a linear score model
    # score = temp * 0.1 + press * 0.2 + vibe * 5.0 + incidents * 8.0
    fallback_weights = {
        "classifier": {
            "temp_weight": 0.1,
            "press_weight": 0.2,
            "vibe_weight": 5.0,
            "incidents_weight": 8.0,
            "threshold_low_med": 15.0,
            "threshold_med_high": 35.0
        },
        "regressor": {
            "base_rul": 365,
            "temp_factor": -0.5,
            "press_factor": -0.8,
            "vibe_factor": -25.0,
            "incidents_factor": -30.0
        }
    }
    with open(os.path.join(MODELS_DIR, "model_weights.json"), "w") as f:
        json.dump(fallback_weights, f, indent=4)
    logger.info("Saved fallback weights to model_weights.json")

if __name__ == "__main__":
    train_and_save_models()
