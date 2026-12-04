import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.chat import router as chat_router

load_dotenv()

app = FastAPI(
    title="Sentinel",
    description="AI with confidence transparency and learning signals",
    version="0.1.0"
)

raw_origins = os.getenv("ALLOWED_ORIGINS", "").strip()
if raw_origins and raw_origins != "*":
    allowed_origins = [origin.strip().rstrip("/") for origin in raw_origins.split(",") if origin.strip()]
    allow_credentials = True
else:
    allowed_origins = ["*"]
    allow_credentials = False

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat_router)

# Health check endpoint
@app.get("/health")
def health():
    return {"status": "ok"}
