from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.database import engine, Base
from backend.api import router
from core.logging_config import configure_logging

configure_logging()  # Step 32: one place that sets up logging for the whole app

# Create DB tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Food Redistribution Platform API")

# Configure CORS for Vite frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

@app.get("/")
def root():
    return {"message": "Welcome to the Food Redistribution API"}
