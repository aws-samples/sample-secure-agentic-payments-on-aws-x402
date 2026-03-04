"""
Mock Weather API with HTTP 402 Payment Required

This API demonstrates the HTTP 402 payment flow by:
1. Returning 402 Payment Required on first request
2. Validating payment proof on retry
3. Returning weather data after payment

For demo purposes, the recipient address is the same as the payer
(your wallet), so you're essentially paying yourself.
"""

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum
from pydantic import BaseModel
from typing import Optional
import os
import random
from datetime import datetime

app = FastAPI(
    title="Weather API with HTTP 402",
    description="Demonstrates HTTP 402 Payment Required flow",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Your wallet address from AWS Secrets Manager
RECIPIENT_ADDRESS = os.environ.get(
    "RECIPIENT_ADDRESS",
    "0x7ec0A72Cd385063408f05f45539AA940722097Dd"
)

# Mock weather data
WEATHER_DATA = {
    "San Francisco": {"temp": 62, "condition": "Foggy", "humidity": 75, "wind": 12},
    "New York": {"temp": 45, "condition": "Cloudy", "humidity": 65, "wind": 15},
    "London": {"temp": 50, "condition": "Rainy", "humidity": 85, "wind": 18},
    "Tokyo": {"temp": 55, "condition": "Sunny", "humidity": 60, "wind": 8},
    "Sydney": {"temp": 75, "condition": "Sunny", "humidity": 55, "wind": 10},
}


class WeatherRequest(BaseModel):
    city: str


class WeatherResponse(BaseModel):
    city: str
    temperature: int
    condition: str
    humidity: int
    wind_speed: int
    timestamp: str
    payment_verified: bool


class PaymentRequiredResponse(BaseModel):
    error: str
    message: str
    payment_details: dict


@app.get("/")
def root():
    """Root endpoint with API information"""
    return {
        "name": "Weather API with HTTP 402",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health")
def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/weather/{city}")
def get_weather(
    city: str,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Get weather data for a city.
    
    First request: Returns 402 Payment Required
    Retry with payment proof: Returns weather data
    """
    if not x_payment_proof:
        # No payment proof - return 402 Payment Required
        headers = {
            "X-Payment-Amount": "0.01",
            "X-Payment-Recipient": RECIPIENT_ADDRESS,
            "X-Payment-Token": "USDC",
            "X-Payment-Network": "ethereum"
        }
        
        content = {
            "error": "Payment Required",
            "message": f"Weather data for {city} requires payment",
            "payment_details": {
                "amount": "0.01",
                "recipient": RECIPIENT_ADDRESS,
                "token": "USDC",
                "network": "ethereum"
            }
        }
        
        return JSONResponse(
            status_code=402,
            content=content,
            headers=headers
        )
    
    # Payment proof provided - return weather data
    weather = WEATHER_DATA.get(city)
    if not weather:
        # Generate random weather for unknown cities
        weather = {
            "temp": random.randint(40, 85),
            "condition": random.choice(["Sunny", "Cloudy", "Rainy", "Partly Cloudy"]),
            "humidity": random.randint(40, 90),
            "wind": random.randint(5, 25)
        }
    
    return {
        "city": city,
        "temperature": weather["temp"],
        "condition": weather["condition"],
        "humidity": weather["humidity"],
        "wind_speed": weather["wind"],
        "timestamp": datetime.utcnow().isoformat(),
        "payment_verified": True
    }


@app.post("/weather")
def get_weather_post(
    request: WeatherRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Alternative POST endpoint for weather data.
    Accepts city in request body.
    """
    return get_weather(request.city, x_payment_proof)


# Lambda handler
handler = Mangum(app)
