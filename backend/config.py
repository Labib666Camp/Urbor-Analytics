import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    # Google Earth Engine
    # Ensure you have your service-account.json file path or credentials set
    GEE_SERVICE_ACCOUNT = os.getenv("GEE_SERVICE_ACCOUNT_EMAIL")
    GEE_KEY_FILE = os.getenv("GEE_KEY_FILE_PATH") # Path to .json key
    
    # Google Gemini
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

    # Groq
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    
    # Supabase
    SUPABASE_URL = os.getenv("SUPABASE_URL")
    SUPABASE_KEY = os.getenv("SUPABASE_KEY")
    
    # Weather (Using OpenMeteo Free API, no key needed for MVP)
    WEATHER_API_URL = "https://api.open-meteo.com/v1/forecast"

settings = Settings()