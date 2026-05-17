from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from services.recovery_service import recovery_service
import traceback

router = APIRouter()

class RecoveryRequest(BaseModel):
    coordinates: List[List[float]] # GeoJSON Polygon coordinates ring
    current_salinity: float = 12.0 # dS/m
    soil_type: Optional[str] = "Clay" # Optional override

@router.post("/predict")
async def predict_soil_recovery(request: RecoveryRequest):
    """
    Predicts soil salinity recovery timeline based on environmental factors.
    """
    try:
        # Validate coordinates
        if not request.coordinates or len(request.coordinates) < 3:
            raise HTTPException(status_code=400, detail="Invalid coordinates polygon")

        # Run Prediction
        prediction = recovery_service.simulate_recovery(
            request.coordinates, 
            request.current_salinity
        )
        
        return {
            "status": "success",
            "data": prediction
        }

    except Exception as e:
        print(f"Error in /recovery/predict: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
