from services.tidal_service import tidal_service
import json

def test_tidal():
    # Example Coastal ROI (Polygon in Bangladesh)
    # Approx coords near Satkhira/Khulna
    coordinates = [
        [89.1, 22.3], [89.15, 22.3], [89.15, 22.25], [89.1, 22.25], [89.1, 22.3]
    ]

    print("\n--- Testing Water Extent Detection (Sentinel-1) ---")
    try:
        res = tidal_service.detect_water_extent(coordinates)
        print(json.dumps(res, indent=2))
        if "tile_url" in res:
            print("✅ Water Detection Success")
        else:
            print("❌ Water Detection Issue")
    except Exception as e:
        print(f"❌ Error: {e}")

    print("\n--- Testing Embankment Monitoring (Sentinel-2) ---")
    try:
        res = tidal_service.monitor_embankment(coordinates)
        print(json.dumps(res, indent=2))
        if "ndvi" in res:
             print("✅ Embankment Monitoring Success")
        else:
             print("❌ Embankment Monitoring Issue")
    except Exception as e:
         print(f"❌ Error: {e}")

    print("\n--- Testing Predictive Alerts (Phase 4) ---")
    try:
        res = tidal_service.generate_intrusion_alerts(coordinates)
        print(json.dumps(res, indent=2))
        if "risk_score" in res:
            print("✅ Alert Generation Success")
        else:
            print("❌ Alert Generation Issue")
    except Exception as e:
        print(f"❌ Error: {e}")

    print("\n--- Testing Flood Modeling (Phase 5) ---")
    try:
        res = tidal_service.model_flood_extent(coordinates)
        print(json.dumps(res, indent=2))
        if "simulation_params" in res:
            print("✅ Flood Modeling Success")
        else:
            print("❌ Flood Modeling Issue")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_tidal()
