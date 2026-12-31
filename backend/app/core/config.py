import os

from dotenv import load_dotenv

load_dotenv(".env")
SECRET = os.environ["JWT_SECRET"]
if len(SECRET) < 32:
    raise RuntimeError("JWT_SECRET must be at least 32 characters")
DB = os.getenv("DATABASE_URL", "sqlite:///guard.db")
DEMO = os.getenv("DEMO_MODE", "false").lower() == "true"
REDIS = os.getenv("REDIS_URL")
KAFKA = os.getenv("KAFKA_BOOTSTRAP")
ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
