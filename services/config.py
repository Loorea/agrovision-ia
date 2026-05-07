import os
from dotenv import load_dotenv

load_dotenv()

# Ollama
OLLAMA_URL: str = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434/api/chat")
OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3")
OLLAMA_TIMEOUT: int = int(os.getenv("OLLAMA_TIMEOUT", "120"))
OLLAMA_KEEP_ALIVE: str = os.getenv("OLLAMA_KEEP_ALIVE", "30m")
AGENT_EVENT_LIMIT: int = int(os.getenv("AGENT_EVENT_LIMIT", "12"))

# Camera
CAMERA_SOURCE: str = os.getenv(
    "CAMERA_SOURCE",
    "https://wzmedia.dot.ca.gov/D11/C214_SB_5_at_Via_De_San_Ysidro.stream/playlist.m3u8",
)
CAMERA_RECONNECT_SECONDS: int = int(os.getenv("CAMERA_RECONNECT_SECONDS", "5"))

# Detection
TARGET_CLASSES: list[str] = ["person", "car", "truck", "bus", "motorcycle"]
CONFIDENCE_THRESHOLD: float = 0.5
CAPTURE_COOLDOWN_SECONDS: float = 5.0

# Storage
DB_PATH: str = "detections.db"
CAPTURES_DIR: str = "static/captures"
