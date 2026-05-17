from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from services.tidal_service import tidal_service
import traceback

router = APIRouter()

class TidalAnalysisRequest(BaseModel):
    coordinates: List[List[float]] # GeoJSON Polygon coordinates ring
    analysis_type: str = "ALL" # ALL, WATER, EMBANKMENT

@router.post("/analyze")
async def analyze_tidal_intrusion(request: TidalAnalysisRequest):
    """
    Analyzes a given Region of Interest (ROI) for tidal water intrusion and embankment stability.
    """
    if len(request.coordinates) < 3:
        raise HTTPException(status_code=400, detail="Invalid Polygon coordinates.")

    try:
        results = {}
        
        # 1. Water Detection (Sentinel-1)
        if request.analysis_type in ["ALL", "WATER"]:
            water_data = tidal_service.detect_water_extent(request.coordinates)
            results["water_extent"] = water_data

        # 2. Embankment Monitoring (Sentinel-2 + 1)
        if request.analysis_type in ["ALL", "EMBANKMENT"]:
            integrity_data = tidal_service.monitor_embankment(request.coordinates)
            results["embankment_status"] = integrity_data
            
        # 3. Predictive Alerts (New)
        if request.analysis_type in ["ALL"]:
            alerts = tidal_service.generate_intrusion_alerts(request.coordinates)
            results["alerts"] = alerts
            
        # 4. Flood Modeling (New)
        # Only if risk is high > 50, or just return it for toggle
        if request.analysis_type in ["ALL"]:
            flood_data = tidal_service.model_flood_extent(request.coordinates)
            results["flood_model"] = flood_data

        return {"status": "success", "data": results}

    except Exception as e:
        print(f"Tidal Analysis Error: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
