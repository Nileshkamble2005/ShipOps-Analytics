from fastapi import APIRouter, Depends, HTTPException, status
from backend.app.schemas.ai import DelayPredictionInput, ModelCompareOutput, ModelMetrics
from backend.app.services.ml_service import ml_service
from backend.app.services.auth_service import get_current_user
from backend.app.models.user import User
from typing import List

router = APIRouter(prefix="/ai", tags=["AI Analytics Module"])

@router.post("/predict", response_model=ModelCompareOutput)
def predict_shipment_delay(
    payload: DelayPredictionInput,
    current_user: User = Depends(get_current_user)
):
    try:
        result = ml_service.predict_delay(
            weather=payload.weather,
            distance=payload.distance,
            cargo_type=payload.cargo_type,
            port_congestion=payload.port_congestion,
            vessel_speed=payload.vessel_speed,
            historical_delay=payload.historical_delay
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Machine learning prediction failed: {e}"
        )

@router.get("/metrics", response_model=List[ModelMetrics])
def get_model_metrics(
    current_user: User = Depends(get_current_user)
):
    try:
        return ml_service.get_metrics()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve model validation metrics: {e}"
        )
