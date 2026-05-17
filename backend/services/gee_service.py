import ee
from google.oauth2 import service_account
from config import settings
import sys
import datetime
import os

# --- AUTHENTICATION SETUP ---
try:
    # 1. Load the Service Account Credentials from the JSON file path defined in config
    scopes = ['https://www.googleapis.com/auth/earthengine']
    
    # Default to local file if env var is missing (Docker fallback)
    key_path = settings.GEE_KEY_FILE or "gee_api.json"
    
    if key_path and os.path.exists(key_path):
        credentials = service_account.Credentials.from_service_account_file(
            key_path, 
            scopes=scopes
        )
        # 2. Initialize Earth Engine with these credentials
        ee.Initialize(credentials=credentials)
        print(f"✅ Earth Engine initialized successfully via {key_path}")
    else:
        print(f"⚠️ GEE Warning: Key file not found at {key_path}. GEE features will fail.")

except Exception as e:
    print(f"❌ GEE Authentication Error: {e}")
    # Do NOT exit. Allow app to start so Cloud Run doesn't loop crash.
    # sys.exit(1)

# --- SERVICE LOGIC ---
class GEEService:
    
    def get_geometry(self, coordinates: list):
        """
        Creates a GEE Polygon from a list of [lon, lat] points.
        """
        # Ensure the polygon is closed (last point = first point)
        if coordinates[0] != coordinates[-1]:
            coordinates.append(coordinates[0])
            
        return ee.Geometry.Polygon(coordinates)

    def analyze_salinity(self, coordinates: list):
        roi = self.get_geometry(coordinates)
        
        # Sentinel-2 (Harmonized)
        collection = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
                      .filterBounds(roi)
                      .filterDate(ee.Date.fromYMD(2023, 1, 1), ee.Date.fromYMD(2024, 1, 1))
                      .sort('CLOUDY_PIXEL_PERCENTAGE')
                      .first())
        
        # NDSI (Salinity)
        ndsi = collection.normalizedDifference(['B11', 'B8']).rename('NDSI')
        
        stats = ndsi.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=roi,
            scale=10,
            maxPixels=1e9
        ).getInfo()
        
        return {"salinity_index": stats.get('NDSI'), "source": "Sentinel-2"}
    
    def get_time_series_data(self, coordinates: list, days_back=90):
        """
        Fetches Mean NDVI and Salinity (NDSI) for the last X days.
        """
        roi = self.get_geometry(coordinates)
        end_date = datetime.datetime.now()
        start_date = end_date - datetime.timedelta(days=days_back)
        
        # 1. Prepare Collection
        # Mapping over the collection to get a value per image
        def process_image(img):
            # Cloud mask (simple)
            cloud_prob = img.select('MSK_CLDPRB')
            is_clear = cloud_prob.lt(5)
            
            # Calculate Indices
            ndvi = img.normalizedDifference(['B8', 'B4']).rename('ndvi')
            ndsi = img.normalizedDifference(['B11', 'B8']).rename('salinity') # SWIR/NIR proxy
            
            # Reduce region (get mean of the farm)
            stats = ndvi.addBands(ndsi).updateMask(is_clear).reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=roi,
                scale=20, # 20m scale for speed/Sentinel-2
                maxPixels=1e9
            )
            
            # Return feature with date and stats
            return ee.Feature(None, {
                'date': img.date().format('YYYY-MM-dd'),
                'ndvi': stats.get('ndvi'),
                'salinity': stats.get('salinity'),
                'system:time_start': img.get('system:time_start')
            })

        collection = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
                      .filterBounds(roi)
                      .filterDate(start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d'))
                      .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20))) # Only good images
        
        # 2. Server-side map -> Client-side list
        # This executes on Google servers
        time_series = collection.map(process_image).getInfo()
        
        # 3. Clean Data (Remove nulls due to clouds)
        clean_data = []
        for feat in time_series['features']:
            props = feat['properties']
            if props['ndvi'] is not None and props['salinity'] is not None:
                clean_data.append({
                    'date': props['date'],
                    'ndvi': props['ndvi'],
                    'salinity': props['salinity']
                })
        
        # Sort by date
        return sorted(clean_data, key=lambda x: x['date'])

    def check_flood_risk(self, coordinates: list):
        roi = self.get_geometry(coordinates)
        
        # Sentinel-1 SAR GRD
        collection = (ee.ImageCollection('COPERNICUS/S1_GRD')
                      .filterBounds(roi)
                      .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV'))
                      .sort('system:time_start', False)
                      .first())
        
        vv = collection.select('VV')
        
        stats = vv.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=roi,
            scale=10,
            maxPixels=1e9
        ).getInfo()
        
        vv_val = stats.get('VV')
        is_flooded = vv_val < -15 if vv_val else False
        
        return {"flood_detected": is_flooded, "sar_vv_value": vv_val}

    def get_crop_health(self, coordinates: list):
        roi = self.get_geometry(coordinates)
        
        image = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
                 .filterBounds(roi)
                 .sort('CLOUDY_PIXEL_PERCENTAGE')
                 .first())
        
        # NDVI
        ndvi = image.normalizedDifference(['B8', 'B4']).rename('NDVI')
        
        stats = ndvi.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=roi,
            scale=10,
            maxPixels=1e9
        ).getInfo()
        
        return {"ndvi": stats.get('NDVI')}

gee_service = GEEService()