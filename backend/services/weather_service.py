import httpx
from config import settings

class WeatherService:
    async def get_forecast(self, lat: float, lon: float):
        # Fetching 7-day forecast for rain and wind
        params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": "rain,wind_speed_10m",
            "timezone": "Asia/Dhaka"
        }
        
        async with httpx.AsyncClient() as client:
            resp = await client.get(settings.WEATHER_API_URL, params=params)
            data = resp.json()
            
        return data

    async def get_spray_advisory(self, lat: float, lon: float):
        data = await self.get_forecast(lat, lon)
        
        # Simple logic: Check next 24 hours (first 24 indices)
        hourly_rain = data['hourly']['rain'][:24]
        hourly_wind = data['hourly']['wind_speed_10m'][:24]
        
        total_rain_24h = sum(hourly_rain)
        max_wind_24h = max(hourly_wind)
        
        status = "GREEN"
        reason = "Conditions are favorable for spraying."
        
        if total_rain_24h > 5.0:
            status = "RED"
            reason = f"Heavy rain expected ({total_rain_24h}mm). Pesticide will wash away."
        elif max_wind_24h > 15.0:
            status = "RED"
            reason = f"High winds detected ({max_wind_24h} km/h). Spray drift risk."
            
        return {
            "spray_status": status,
            "reason": reason,
            "rain_24h": total_rain_24h,
            "wind_max_24h": max_wind_24h
        }

weather_service = WeatherService()