from groq import Groq
import os
from config import settings

def list_models():
    try:
        client = Groq(api_key=settings.GROQ_API_KEY)
        models = client.models.list()
        print("Available Models:")
        for model in models.data:
            print(f"- {model.id}")
    except Exception as e:
        print(f"Error listing models: {e}")

if __name__ == "__main__":
    list_models()
