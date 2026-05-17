import ee
import datetime
from datetime import timedelta
from services.gee_service import gee_service

class RecoveryService:
    def get_geometry(self, coordinates):
        return gee_service.get_geometry(coordinates)

    def get_environmental_data(self, coordinates):
        """
        Fetches Rainfall (CHIRPS) and Evapotranspiration (MODIS) for the last 30 days.
        """
        roi = self.get_geometry(coordinates)
        end_date = datetime.datetime.now()
        start_date = end_date - timedelta(days=30)

        # 1. Rainfall (CHIRPS Daily)
        # Note: CHIRPS is fine for daily data
        try:
            rain_col = (ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY')
                        .filterBounds(roi)
                        .filterDate(start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d')))
            
            rain_sum_dict = rain_col.sum().reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=roi,
                scale=5000,
                maxPixels=1e9
            ).getInfo()
            
            rain_sum = rain_sum_dict.get('precipitation', 0) if rain_sum_dict else 0
        except Exception as e:
            print(f"Error getting rainfall: {e}")
            rain_sum = 0

        # 2. Evapotranspiration (MODIS 8-day)
        try:
            et_col = (ee.ImageCollection('MODIS/006/MOD16A2')
                      .filterBounds(roi)
                      .filterDate(start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d')))
            
            et_mean_dict = et_col.mean().select('ET').reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=roi,
                scale=500,
                maxPixels=1e9
            ).getInfo()
            
            et_mean = et_mean_dict.get('ET', 0) if et_mean_dict else 0
        except Exception as e:
            print(f"Error getting ET: {e}")
            et_mean = 0

        # 3. Soil Texture (OpenLandMap)
        # band 0: Clay content (0-100%) at 0cm depth
        try:
            soil_image = ee.Image("OpenLandMap/SOL/SOL_CLAY-WFRACTION_USDA-3A1A1A_M/v02").select('b0')
            soil_clay_dict = soil_image.reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=roi,
                scale=250,
                maxPixels=1e9
            ).getInfo()
            
            soil_clay = soil_clay_dict.get('b0', 30) if soil_clay_dict else 30
        except Exception as e:
            print(f"Error getting Soil: {e}")
            soil_clay = 30 # Default

        return {
            "rainfall_30d_mm": rain_sum,
            "et_30d_mm": et_mean * 0.1, # Scale factor for MODIS ET is 0.1
            "soil_clay_pct": soil_clay
        }

    def simulate_recovery(self, coordinates, current_salinity=12.0):
        """
        Simulates soil salinity recovery based on Leaching Fraction equation.
        Simple Physics Model: C_t = C_0 * exp(-k * Rain_eff)
        """
        # Fetch actual environmental data
        env_data = self.get_environmental_data(coordinates)
        
        # Physics Parameters
        clay_pct = env_data.get('soil_clay_pct', 30)
        
        # Leaching Efficiency (k): Sandy soils (low clay) leach faster
        # k ranges from 0.1 (Heavy Clay) to 0.5 (Sand)
        # Logic: 0% Clay -> k=0.5, 100% Clay -> k=0.1
        k = 0.5 - (clay_pct / 100.0 * 0.4)
        
        # Soil Type Classification
        soil_type = "Clay" if clay_pct > 40 else "Loam" if clay_pct > 20 else "Sandy"

        # Initialize Simulation Variables
        timeline = []
        simulated_salinity = float(current_salinity)
        days = 120
        
        # Simulation Loop (Daily Step)
        for day in range(days):
            # Mock Forecast: 
            # - Rainfall: ~5mm/day (Wet Season) or ~0mm/day (Dry Season)
            # - we can assume a mix for realism or use seasonal average
            is_rainy_season = (day % 365) < 120 # Assume 4 months of rain
            daily_rain = 8.0 if is_rainy_season else 0.5 
            daily_et = 4.0 # evaporation constant
            
            # Net Leaching Water = Rain - ET (Simplified)
            net_leaching = daily_rain - daily_et
            
            # Decay Formula: C_t = C_{t-1} * (1 - k * (Water / SoilDepth))
            # If Net Leaching > 0, salinity drops. If < 0, it rises (capillary rise).
            # Assume 100mm effective leaching depth per day contribution factor
            
            if net_leaching > 0:
                 decay = (k * net_leaching) / 100.0
                 simulated_salinity = simulated_salinity * (1.0 - decay)
            elif net_leaching < 0:
                 # Capillary rise brings salts up (slower than leaching)
                 rise = (abs(net_leaching) * 0.05) / 100.0
                 simulated_salinity = simulated_salinity * (1.0 + rise)

            timeline.append({
                "day": day + 1,
                "salinity": round(simulated_salinity, 2),
                "rainfall": daily_rain
            })

            # Stop if fully recovered (< 2 dS/m) or too long
            if simulated_salinity < 2.0:
                break
        
        days_to_recovery = len(timeline) if simulated_salinity < 2.0 else ">120"
        
        recommendations = self.generate_recommendations(days_to_recovery, soil_type)

        return {
            "current_salinity": current_salinity,
            "soil_type": soil_type,
            "clay_content": clay_pct,
            "days_to_recovery": days_to_recovery,
            "timeline": timeline, # Detailed daily data
            "recommendations": recommendations,
            "env_factors": env_data
        }

    def generate_recommendations(self, days_to_recovery, soil_type):
        recs = []
        
        # General Advice based on Time
        if days_to_recovery == ">120":
            recs.append({"title": "Long-term Fallow", "desc": "Recovery will take >4 months. Consider alternative income sources."})
            if soil_type == "Clay":
                recs.append({"title": "Apply Gypsum", "desc": "Heavy clay soil detected. Apply Gypsum (CaSO4) to displace Sodium."})
            recs.append({"title": "Deep Drainage", "desc": "Construct deep drains to lower the water table."})
            
        elif days_to_recovery > 60:
            recs.append({"title": "Wait for Monsoon", "desc": "Natural rainfall is key. Delay planting until heavy rains begin."})
            recs.append({"title": "Organic Compost", "desc": "Add organic matter to improve soil structure and leaching."})
            
        else:
            recs.append({"title": "Monitor EC", "desc": "Salinity is dropping fast. Check EC weekly."})
            recs.append({"title": "Prepare Seeds", "desc": "Start preparing salt-tolerant seeds for planting soon."})

        return recs

recovery_service = RecoveryService()
