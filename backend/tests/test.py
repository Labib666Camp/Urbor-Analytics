import requests
import json

# Define the API Endpoint
API_URL = "http://127.0.0.1:8000/api/v1/analyze-farm"

# Test Data: A real farm area in Satkhira, Bangladesh (Coastal Region)
# Coordinates are [Longitude, Latitude]
test_polygon = [
    [89.0965, 22.3305],
    [89.0985, 22.3305],
    [89.0985, 22.3285],
    [89.0965, 22.3285],
    [89.0965, 22.3305] # Closing the loop
]

payload = {
    "coordinates": test_polygon,
    "crop_type": "Rice (Aman)"
}

def run_test():
    print(f"--- Sending Request to {API_URL} ---")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    
    try:
        response = requests.post(API_URL, json=payload)
        
        if response.status_code == 200:
            data = response.json()
            print("\n✅ SUCCESS! Analysis Received:\n")
            
            print(f"🌾 Crop Health (NDVI): {data.get('ndvi')}")
            print(f"🧂 Salinity Index:     {data.get('salinity_index')}")
            print(f"🌊 Flood Risk:         {data.get('flood_risk')}")
            
            print("\n🌦️ Weather Advisory:")
            print(json.dumps(data.get('weather_advisory'), indent=2))
            
            print("\n🤖 Gemini Advisor:")
            print(data.get('ai_recommendation'))
            
        else:
            print(f"\n❌ FAILED. Status Code: {response.status_code}")
            print(response.text)
            
    except requests.exceptions.ConnectionError:
        print("\n❌ FAILED. Could not connect to server.")
        print("Make sure the app is running: 'uvicorn main:app --reload'")

if __name__ == "__main__":
    run_test()