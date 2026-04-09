"""
Diamond calculator REST endpoint.
Used by the web dashboard (admin panel) in addition to the WhatsApp bot.
"""
from fastapi import APIRouter
from pydantic import BaseModel, Field
from app.services.diamond_calculator import DiamondCalculator

router = APIRouter(prefix="/api")


class DiamondRequest(BaseModel):
    carat: float = Field(..., gt=0, le=20, example=1.5)
    cut: str = Field(..., example="Excellent")
    color: str = Field(..., example="G")
    clarity: str = Field(..., example="VS1")


class DiamondResponse(BaseModel):
    formatted: str
    carat: float
    cut: str
    color: str
    clarity: str


@router.post("/diamond/estimate", response_model=DiamondResponse)
async def diamond_estimate(req: DiamondRequest):
    calc = DiamondCalculator()
    formatted = calc.estimate(
        carat=req.carat,
        cut=req.cut,
        color=req.color,
        clarity=req.clarity,
    )
    return DiamondResponse(
        formatted=formatted,
        carat=req.carat,
        cut=req.cut.title(),
        color=req.color.upper(),
        clarity=req.clarity.upper(),
    )
