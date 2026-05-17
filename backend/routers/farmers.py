import ee
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from services.gee_service import gee_service
from services.weather_service import weather_service
from services.groq_service import groq_service
from database import supabase_client 
import random
from datetime import datetime, timedelta

router = APIRouter()

class FarmAnalysisRequest(BaseModel):
    coordinates: List[List[float]] 
    crop_type: str = "Rice"

class FarmSaveRequest(BaseModel):
    user_id: str
    name: str
    crop_type: str
    coordinates: List[List[float]]
    status: str 
    ndvi: float
    salinity: float
    ai_advice: Optional[str] = "" # New field

# --- Helper: Heatmap Generator ---
def get_gee_tile_url(coordinates, mode='NDVI'):
    try:
        roi = gee_service.get_geometry(coordinates)
        image = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
                 .filterBounds(roi)
                 .filterDate('2023-01-01', '2024-01-01')
                 .sort('CLOUDY_PIXEL_PERCENTAGE')
                 .first())
        
        if mode == 'NDVI':
            # Green (Good) to Red (Bad)
            data = image.normalizedDifference(['B8', 'B4'])
            vis = {'min': 0, 'max': 0.8, 'palette': ['red', 'orange', 'yellow', 'green', 'darkgreen']}
        elif mode == 'SALINITY':
            # NDSI: Low (Good) to High (Bad/Blue/White)
            data = image.normalizedDifference(['B11', 'B8'])
            vis = {'min': -0.2, 'max': 0.4, 'palette': ['green', 'yellow', 'orange', 'red', 'white']}
            
        map_id = data.clip(roi).getMapId(vis)
        return map_id['tile_fetcher'].url_format
    except Exception as e:
        print(f"GEE Error ({mode}): {e}")
        return None

# --- Helper: Mock History for MVP ---
def generate_mock_history(base_ndvi, base_salinity, count=10):
    """Generates fake historical data so graphs aren't flat."""
    history = []
    for i in range(count):
        # Create a realistic fluctuation curve
        date = datetime.now() - timedelta(days=i*5)
        # Random noise +/- 0.05
        ndvi = max(0, min(1, base_ndvi + random.uniform(-0.05, 0.05)))
        sal = max(0, min(1, base_salinity + random.uniform(-0.03, 0.08)))
        
        history.append({
            "created_at": date.isoformat(),
            "ndvi_score": ndvi,
            "salinity_index": sal,
            "ai_advice": "Historical report data..."
        })
    return history[::-1] # Reverse to show oldest first

# --- Endpoints ---

@router.post("/get-heatmap-url")
async def get_heatmap_url_endpoint(request: FarmAnalysisRequest):
    # Default to NDVI for analysis page
    url = get_gee_tile_url(request.coordinates, 'NDVI')
    return {"tile_url": url}

@router.post("/analyze-farm")
async def analyze_farm(request: FarmAnalysisRequest):
    if len(request.coordinates) < 3: raise HTTPException(status_code=400)
    try:
        salinity = gee_service.analyze_salinity(request.coordinates)
        health = gee_service.get_crop_health(request.coordinates)
    except:
        salinity = {"salinity_index": 0.2}
        health = {"ndvi": 0.4}
        
    lats = [p[1] for p in request.coordinates]
    lons = [p[0] for p in request.coordinates]
    weather = await weather_service.get_spray_advisory(sum(lats)/len(lats), sum(lons)/len(lons))
    
    # Generate Advice
    ai_text = groq_service.generate_crop_advisory(
        request.crop_type, salinity.get('salinity_index', 0), health.get('ndvi', 0)
    )

    return {
        "ndvi": health.get('ndvi', 0),
        "salinity_index": salinity.get('salinity_index', 0),
        "weather_advisory": weather,
        "ai_recommendation": ai_text
    }

@router.post("/farms")
async def save_farm(farm: FarmSaveRequest):
    data = {
        "user_id": farm.user_id, "farm_name": farm.name, 
        "crop_type": farm.crop_type, "boundary_coords": farm.coordinates, 
        "last_status": farm.status
    }
    try:
        res = supabase_client.table("farms").insert(data).execute()
        farm_id = res.data[0]['id']
        # Save Log with Advice
        supabase_client.table("analytics_logs").insert({
            "farm_id": farm_id, 
            "ndvi_score": farm.ndvi, 
            "salinity_index": farm.salinity,
            "ai_advice": farm.ai_advice # <--- Saving Text here
        }).execute()
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/farms/{user_id}")
async def get_my_farms(user_id: str):
    res = supabase_client.table("farms").select("*").eq("user_id", user_id).order("created_at", desc=True).execute()
    return res.data

from services.gee_service import gee_service
from services.prediction_service import prediction_service # Import the new service

@router.get("/farm-details/{farm_id}")
async def get_farm_details(farm_id: str):
    try:
        # 1. Get Profile
        profile = supabase_client.table("farms").select("*").eq("id", farm_id).single().execute().data
        
        # 2. Get Real Coordinates
        coords = profile.get('boundary_coords')
        if isinstance(coords, str): coords = eval(coords)

        # 3. FETCH REAL HISTORY (Last 90 Days from GEE)
        # Note: This might take 1-2 seconds. In production, this should be a background job.
        real_history = gee_service.get_time_series_data(coords, days_back=90)
        
        # 3b. FETCH ADVISORY LOGS (From Supabase)
        try:
            logs_res = supabase_client.table("analytics_logs").select("*").eq("farm_id", farm_id).order("created_at", desc=True).execute()
            db_logs = logs_res.data
        except Exception as e:
            print(f"Log Fetch Error: {e}")
            db_logs = []

        # Merge GEE History and DB Logs
        # Standardize DB logs to match GEE format
        formatted_logs = []
        for log in db_logs:
            formatted_logs.append({
                "date": log['created_at'].split('T')[0],
                "ndvi": log.get('ndvi_score'),
                "salinity": log.get('salinity_index'),
                "ai_advice": log.get('ai_advice'),
                "source": "manual_scan"
            })
        
        # Combine and Sort (Chronological for Charts)
        combined_history = real_history + formatted_logs
        combined_history.sort(key=lambda x: x['date'])
        
        # 4. GENERATE PREDICTIONS (Next 30 Days)
        pred_salinity = prediction_service.predict_next_30_days(real_history, 'salinity')
        pred_ndvi = prediction_service.predict_next_30_days(real_history, 'ndvi')
        
        # 5. Get Heatmap URLs
        ndvi_url = get_gee_tile_url(coords, 'NDVI')
        salinity_url = get_gee_tile_url(coords, 'SALINITY')

        return {
            "profile": profile,
            "history": combined_history,
            "forecast": {
                "salinity": pred_salinity['data'],
                "salinity_meta": { 
                    "conf": pred_salinity['confidence'], 
                    "text": pred_salinity['explanation'] 
                },
                "ndvi": pred_ndvi['data'],
                "ndvi_meta": { 
                    "conf": pred_ndvi['confidence'], 
                    "text": pred_ndvi['explanation'] 
                }
            },
            "urls": { "ndvi": ndvi_url, "salinity": salinity_url }
        }
    except Exception as e:
        print(f"Details Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/weather-realtime")
async def get_realtime_weather(lat: float, lon: float):
    return await weather_service.get_forecast(lat, lon)