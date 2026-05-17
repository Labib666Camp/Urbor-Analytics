import ee
from datetime import datetime, timedelta
from services.gee_service import gee_service

class TidalService:
    def get_geometry(self, coordinates):
        return gee_service.get_geometry(coordinates)

    def detect_water_extent(self, coordinates):
        """
        Detects tidal water using Sentinel-1 SAR (VH Polarization).
        Subtracts permanent water bodies using JRC Global Surface Water.
        Returns a tile URL for the tidal flood mask.
        """
        roi = self.get_geometry(coordinates)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30) 

        # 1. Sentinel-1 Analysis (Current Water)
        collection = (ee.ImageCollection('COPERNICUS/S1_GRD')
                      .filterBounds(roi)
                      .filterDate(start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d'))
                      .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VH'))
                      .filter(ee.Filter.eq('instrumentMode', 'IW'))
                      .sort('system:time_start', False))
        
        if collection.size().getInfo() == 0:
            return {"error": "No Sentinel-1 data found for this region/time."}

        image = collection.first()
        vh = image.select('VH').focal_mean(radius=50, units='meters')
        
        # Water Threshold < -18 dB
        current_water_mask = vh.lt(-18).selfMask()
        
        # 2. Permanent Water Mask (JRC)
        # occurrence > 80% considers as permanent water
        jrc = ee.Image("JRC/GSW1_4/GlobalSurfaceWater")
        occurrence = jrc.select("occurrence")
        permanent_water = occurrence.gt(80).selfMask()
        
        # 3. Tidal/Flood Water = Current - Permanent
        # We unmask permanent water (0) to subtract it safely (if needed)
        # Or simpler: Mask pixels where (Current=1 AND Permanent!=1)
        tidal_water = current_water_mask.updateMask(permanent_water.unmask().Not())

        # Visualization: Cyan for tidal intrusion
        vis_params = {'min': 0, 'max': 1, 'palette': ['00FFFF']}
        
        map_id = tidal_water.getMapId(vis_params)
        
        return {
            "tile_url": map_id['tile_fetcher'].url_format,
            "metadata": {
                "date": image.date().format('YYYY-MM-dd').getInfo(),
                "satellite": "Sentinel-1 (SAR)",
                "details": "Excludes permanent water bodies (JRC)"
            }
        }

    def monitor_embankment(self, coordinates):
        """
        Monitors embankment integrity using Sentinel-2 (NDVI).
        """
        roi = self.get_geometry(coordinates)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        s2 = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
              .filterBounds(roi)
              .filterDate(start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d'))
              .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20))
              .sort('system:time_start', False)
              .first())
        
        alert_status = "STABLE"
        details = "Vegetation coverage is adequate."
        avg_ndvi = 0.0
        
        if s2:
            ndvi = s2.normalizedDifference(['B8', 'B4']).rename('NDVI')
            stats = ndvi.reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=roi,
                scale=10,
                maxPixels=1e9
            ).getInfo()
            
            val = stats.get('NDVI')
            if val is not None:
                avg_ndvi = val
                if avg_ndvi < 0.3:
                    alert_status = "WARNING"
                    details = f"Low vegetation (NDVI: {avg_ndvi:.2f}). Possible erosion or bare soil."
        else:
            details = "No clear optical image available."

        return {
            "status": alert_status,
            "details": details,
            "ndvi": avg_ndvi
        }
    
    def generate_intrusion_alerts(self, coordinates):
        """
        Generates predictive alerts based on pseudo-Tide Schedule and Risk Scoring.
        Score (0-100) based on Tide Height, Embankment Health, and Moon Phase.
        """
        # 1. Get Embankment status
        embankment = self.monitor_embankment(coordinates)
        is_weak = embankment['status'] == 'WARNING'
        
        # 2. Mock Tide Prediction (Next 24h)
        # Using simple cyclic logic based on hour to simulate tide
        now = datetime.now()
        next_high_tide_hour = (now.hour + 6) % 24
        next_high_tide_time = now.replace(hour=next_high_tide_hour, minute=0).strftime('%Y-%m-%d %H:%M')
        
        # Mock Max Tide Height (meters)
        tide_height = 3.5 
        max_tide_height = 5.0
        
        # 3. Calculate Risk Score
        risk_score = 0
        
        # Factor A: Tide Height (Max 40 pts)
        risk_score += (tide_height / max_tide_height) * 40
        
        # Factor B: Embankment Condition (Max 30 pts)
        if is_weak:
            risk_score += 30
        
        # Factor C: Moon Phase (Mock) (Max 15 pts)
        # Randomly assuming near Full Moon for demo high risk
        moon_phase_risk = 10 
        risk_score += moon_phase_risk
        
        # Factor D: Storm Surge (Mock) (Max 15 pts)
        surge_risk = 0 
        risk_score += surge_risk
        
        return {
            "risk_score": min(round(risk_score), 100),
            "next_high_tide": next_high_tide_time,
            "details": {
                "tide_height": f"{tide_height}m",
                "embankment": "WEAK" if is_weak else "STABLE",
                "moon_phase": "Waxing Gibbous"
            }
        }

    def model_flood_extent(self, coordinates):
        """
        Simulates flood extent using SRTM DEM.
        Simulates a surge of +2 meters above mean elevation of the ROI.
        """
        roi = self.get_geometry(coordinates)
        
        # 1. Load DEM (USGS SRTM 30m)
        dem = ee.Image("USGS/SRTMGL1_003")
        elevation = dem.clip(roi)
        
        # 2. Calculate Mean Elevation of ROI to set baseline
        stats = elevation.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=roi,
            scale=30,
            maxPixels=1e9
        ).getInfo()
        
        mean_elev = stats.get('elevation', 5.0) # Default to 5m if missing
        
        # 3. Simulate Flood Level (Mean + 2m Surge)
        flood_level = mean_elev + 2.0
        
        # 4. Mask pixels below flood level
        flooded_area = elevation.lt(flood_level).selfMask()
        
        # Visualization: Red for potential flood risk
        vis_params = {'min': 0, 'max': 1, 'palette': ['FF0000']}
        map_id = flooded_area.getMapId(vis_params)
        
        return {
            "tile_url": map_id['tile_fetcher'].url_format,
            "simulation_params": {
                "base_elevation": f"{mean_elev:.1f}m",
                "surge_added": "+2.0m"
            }
        }

tidal_service = TidalService()
