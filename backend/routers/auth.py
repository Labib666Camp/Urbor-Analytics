from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, constr
from typing import List, Optional
from database import supabase_client
import uuid

router = APIRouter()

# --- Models ---
class LoginRequest(BaseModel):
    phone: str # Simplified for MVP (Just phone)

class RegisterRequest(BaseModel):
    full_name: str
    phone: str
    district: str
    crops: List[str]
    lat: Optional[float] = 0.0
    lon: Optional[float] = 0.0

# --- Endpoints ---

@router.post("/login")
async def login(req: LoginRequest):
    """
    Simple Phone Login. Checks if number exists.
    In production, you would send an SMS OTP here.
    """
    # 1. Clean Phone (Remove spaces/dashes)
    clean_phone = "".join(filter(str.isdigit, req.phone))
    
    if len(clean_phone) != 11:
        raise HTTPException(status_code=400, detail="Phone number must be exactly 11 digits.")

    # 2. Check DB
    try:
        res = supabase_client.table("profiles").select("*").eq("phone_number", clean_phone).execute()
        
        if len(res.data) == 0:
            raise HTTPException(status_code=404, detail="User not found. Please register.")
            
        return {"status": "success", "user": res.data[0]}
        
    except Exception as e:
        # If it's the 404 we raised above, re-raise it
        if "User not found" in str(e): raise e
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/register")
async def register(req: RegisterRequest):
    """
    Creates a new user profile.
    """
    clean_phone = "".join(filter(str.isdigit, req.phone))
    
    if len(clean_phone) != 11:
        raise HTTPException(status_code=400, detail="Phone number must be 11 digits.")

    # Generate a random ID since we aren't using Supabase Auth (Email/Pass)
    user_id = str(uuid.uuid4())

    data = {
        "id": user_id,
        "full_name": req.full_name,
        "phone_number": clean_phone,
        "district": req.district,
        "crops": req.crops, # Supabase handles List -> Array
        "lat": req.lat,
        "lon": req.lon
    }

    try:
        res = supabase_client.table("profiles").insert(data).execute()
        return {"status": "success", "user": res.data[0]}
    except Exception as e:
        if "unique_phone" in str(e):
            raise HTTPException(status_code=400, detail="Phone number already registered.")
        raise HTTPException(status_code=500, detail=str(e))