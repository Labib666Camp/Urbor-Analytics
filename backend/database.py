from supabase import create_client, Client
from config import settings

def get_supabase() -> Client:
    url: str = settings.SUPABASE_URL
    key: str = settings.SUPABASE_KEY
    return create_client(url, key)

# Initialize mostly for dependency injection if needed
supabase_client = get_supabase()