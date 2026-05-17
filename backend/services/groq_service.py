import os
import base64
from groq import Groq
from config import settings

class GroqService:
    def __init__(self):
        self.client = Groq(api_key=settings.GROQ_API_KEY)
        # Use a high-quality text model for advisories
        self.text_model = "llama-3.3-70b-versatile"
        # Vision model disabled as per user request
        # self.vision_model = "meta-llama/llama-4-scout-17b-16e-instruct"

    def generate_crop_advisory(self, crop: str, salinity_level: float, ndvi: float):
        prompt = (
            f"Context: Coastal Bangladesh farm. Crop: {crop}. "
            f"Data: Salinity Index {salinity_level:.2f} (High > 0.4), NDVI {ndvi:.2f} (Good > 0.5). "
            "Task: Provide 3 extremely short, urgent advisory points in Bengali language only. "
            "Focus on: Fertilizer, Water Management, or Pest warning based on data. "
            "Do not use English. Do not write intro/outro."
        )

        try:
            chat_completion = self.client.chat.completions.create(
                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                model=self.text_model,
                temperature=0.5,
                max_tokens=250,
            )
            return chat_completion.choices[0].message.content
        except Exception as e:
            print(f"Groq API Error (Crop Advisory): {e}")
            return "AI সেবা বর্তমানে অনুপলব্ধ।" # Service unavailable in Bangla

    def analyze_pest_image(self, image_bytes: bytes):
        """
        Multimodal pest detection disabled.
        """
        return "⚠️ Vision Analysis Disabled."

groq_service = GroqService()
