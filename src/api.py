from contextlib import asynccontextmanager
import os
from typing import Annotated, Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .predict import analyze, load_bundle


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_bundle()
    yield


app = FastAPI(
    title="ScamShield API",
    description=(
        "India-focused SMS scam detection using machine learning, "
        "URL risk analysis, and Indian scam detection rules."
    ),
    version="1.2.0",
    lifespan=lifespan,
)

cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "SCAMSHIELD_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class Message(BaseModel):
    text: str = Field(
        min_length=1,
        max_length=1000,
        description="SMS or message text to analyze.",
        examples=["Your SBI KYC expired. Update now: http://example.xyz"],
    )


class Batch(BaseModel):
    messages: list[
        Annotated[str, Field(min_length=1, max_length=1000)]
    ] = Field(min_length=1, max_length=100)


class URLAnalysis(BaseModel):
    url: str
    host: str
    risk: int = Field(ge=0, le=100)
    brand: str | None
    reasons: list[str]


class PredictionResponse(BaseModel):
    label: Literal["SCAM", "SUSPICIOUS", "LEGIT"]
    risk_level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    ml_probability: float = Field(ge=0, le=1)
    ml_threshold: float = Field(ge=0, le=1)
    ml_flag: bool
    url_flag: bool
    url_risk: int = Field(ge=0, le=100)
    urls: list[URLAnalysis]
    red_flags: list[str]


class HealthResponse(BaseModel):
    status: Literal["ok"]
    model_loaded: bool


class BatchResponse(BaseModel):
    results: list[PredictionResponse]


@app.get(
    "/health",
    response_model=HealthResponse,
    summary="Check API health",
    description="Checks API availability and confirms the model can be loaded.",
    tags=["System"],
)
def health():
    load_bundle()
    return {"status": "ok", "model_loaded": True}


@app.post(
    "/predict",
    response_model=PredictionResponse,
    summary="Analyze one message",
    description="Returns a scam verdict, risk level, URL analysis, and red flags.",
    tags=["Detection"],
)
def predict_one(msg: Message):
    return analyze(msg.text)


@app.post(
    "/predict/batch",
    response_model=BatchResponse,
    summary="Analyze multiple messages",
    description="Analyzes between 1 and 100 messages in one request.",
    tags=["Detection"],
)
def predict_batch(batch: Batch):
    return {"results": [analyze(message) for message in batch.messages]}
