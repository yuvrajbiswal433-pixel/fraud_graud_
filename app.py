
import json
import joblib
import pandas as pd

from pathlib import Path
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict
import __main__
import os
from preprocessing import (
    NumericImputer,
    CategoricalImputer,
    TopCategoryTransformer,
    NumericNormalizer,
    CategoricalEncoder
)


# ==========================================
# 1. LOAD MODEL AND CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

try:
    model = joblib.load(BASE_DIR / "fraud_pipeline.pkl")

    with open(BASE_DIR / "features.json", "r") as file:
        FEATURES = json.load(file)

    with open(BASE_DIR / "config.json", "r") as file:
        config = json.load(file)

    THRESHOLD = config["threshold"]

except Exception as e:
    raise RuntimeError(f"Error loading model artifacts: {e}")


# ==========================================
# 2. INITIALIZE FASTAPI
# ==========================================

app = FastAPI(
    title="FraudGuard API",
    description="Credit Card Transaction Fraud Detection API",
    version="1.0.0"
)


# ==========================================
# 3. REQUEST SCHEMA
# ==========================================

class TransactionInput(BaseModel):

    model_config = ConfigDict(extra="forbid")

    features: dict[str, float | str | None]


# ==========================================
# 4. HOME ENDPOINT
# ==========================================

@app.get("/")
def home():

    return {
        "message": "Welcome to FraudGuard API",
        "project": "Credit Card Fraud Detection",
        "status": "Running"
    }


# ==========================================
# 5. HEALTH CHECK ENDPOINT
# ==========================================

@app.get("/health")
def health():

    return {
        "status": "Healthy",
        "model_loaded": model is not None,
        "total_features": len(FEATURES),
        "threshold": THRESHOLD
    }


# ==========================================
# 6. FRAUD PREDICTION ENDPOINT
# ==========================================

@app.post("/predict")
def predict(data: TransactionInput):

    try:

        input_features = data.features

        # Check missing features
        missing_features = [
            col for col in FEATURES
            if col not in input_features
        ]

        # Check extra features
        extra_features = [
            col for col in input_features
            if col not in FEATURES
        ]

        if missing_features or extra_features:

            raise HTTPException(
                status_code=422,
                detail={
                    "message": "Invalid feature input",
                    "missing_features": missing_features,
                    "extra_features": extra_features
                }
            )

        # Arrange features in exact training order
        input_df = pd.DataFrame(
            [[input_features[col] for col in FEATURES]],
            columns=FEATURES
        )

        # Predict fraud probability
        fraud_probability = float(
            model.predict_proba(input_df)[0][1]
        )

        # Apply custom threshold
        prediction = int(fraud_probability >= THRESHOLD)

        # Return prediction
        return {
            "prediction": prediction,
            "status": "Fraud" if prediction == 1 else "Legitimate",
            "fraud_probability": round(fraud_probability, 4),
            "threshold": THRESHOLD
        }

    except HTTPException:
        raise

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Prediction failed: {str(e)}"
        )
