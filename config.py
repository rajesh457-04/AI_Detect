import os
from dotenv import load_dotenv
load_dotenv()

MODEL_PATH      = os.getenv("MODEL_PATH", "models/best.pt")
CONF_THRESHOLD  = float(os.getenv("CONF_THRESHOLD", "0.60"))
FRAME_SKIP      = int(os.getenv("FRAME_SKIP", "5"))
DB_PATH         = os.getenv("DB_PATH", "agroshield.db")
GROQ_API_KEY    = os.getenv("GROQ_API_KEY", "")
GEMINI_API_KEY  = os.getenv("GEMINI_API_KEY", "")
