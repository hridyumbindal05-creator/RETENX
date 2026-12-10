"""Machine Learning Model Comparison, Prediction, and SHAP Explainability Endpoints."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException

from backend.app.core.config import get_settings
from backend.app.core.security import get_current_user
from backend.app.models.tables import User
from backend.app.schemas.schemas import BatchPredictRequest, ChurnPredictRequest
from machine_learning.predictor import ChurnPredictorService

router = APIRouter(prefix="/api/ml", tags=["Machine Learning & XAI"])
_predictor = ChurnPredictorService()


@router.get("/models")
def get_model_comparison(current_user: User = Depends(get_current_user)):
    comp_path = Path(get_settings().MODEL_DIR) / "model_comparison.json"
    if not comp_path.exists():
        raise HTTPException(status_code=404, detail="Model comparison artifact not found")
    with open(comp_path, "r", encoding="utf-8") as f:
        return json.load(f)


@router.post("/predict")
def predict_single_customer(
    req: ChurnPredictRequest,
    current_user: User = Depends(get_current_user),
):
    return _predictor.predict_single(req.model_dump())


@router.post("/predict-batch")
def predict_batch_customers(
    req: BatchPredictRequest,
    current_user: User = Depends(get_current_user),
):
    if len(req.customers) > 500:
        raise HTTPException(status_code=400, detail="Maximum 500 customers per batch request")
    results = [_predictor.predict_single(c.model_dump()) for c in req.customers]
    return {"count": len(results), "predictions": results}
