from pydantic import BaseModel
from typing import List, Optional

class DelayPredictionInput(BaseModel):
    weather: str  # Sunny, Rainy, Stormy, Foggy
    distance: float  # Nautical miles
    cargo_type: str  # General, Hazardous, Reefer, Liquid
    port_congestion: str  # Low, Medium, High
    vessel_speed: float  # Knots
    historical_delay: float  # Hours

class DelayPredictionOutput(BaseModel):
    algorithm: str
    delay_probability: float  # 0.0 to 1.0
    risk_level: str  # Low, Medium, High
    suggested_action: str

class ModelCompareOutput(BaseModel):
    predictions: List[DelayPredictionOutput]
    best_algorithm: str

class ModelMetrics(BaseModel):
    algorithm: str
    accuracy: float
    precision: float
    recall: float

class ModelMetricsCompare(BaseModel):
    metrics: List[ModelMetrics]
