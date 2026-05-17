from services.groq_service import groq_service
import os

def test_crop_advisory():
    print("\n--- Testing Crop Advisory ---")
    try:
        advisory = groq_service.generate_crop_advisory("Rice", 0.3, 0.6)
        print("Advisory Response:")
        print(advisory)
        if "AI সেবা বর্তমানে অনুপলব্ধ" in advisory:
             print("❌ FAILED: Service unavailable fallback triggered.")
        else:
             print("✅ SUCCESS: Received advisory.")
    except Exception as e:
        print(f"❌ ERROR: {e}")

def test_image_analysis():
    print("\n--- Testing Image Analysis ---")
    image_path = "static_ui/logo.png"
    
    if not os.path.exists(image_path):
        print(f"❌ Test skipped: {image_path} not found.")
        return

    import base64
    
    try:
        with open(image_path, "rb") as img_file:
            img_bytes = img_file.read()

        print(f"Sending {image_path} ({len(img_bytes)} bytes)...")
        analysis = groq_service.analyze_pest_image(img_bytes)
        print("Analysis Response:")
        print(analysis)
        if "Vision Analysis Failed" in analysis:
            print(f"❌ POTENTIAL ISSUE: {analysis}")
        else:
            print("✅ SUCCESS: Received analysis.")

    except Exception as e:
         print(f"❌ ERROR: {e}")

if __name__ == "__main__":
    test_crop_advisory()
    test_image_analysis()
