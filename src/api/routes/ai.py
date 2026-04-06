"""AI feature endpoints."""
from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter

from src.ai.chat_assistant import ChatAssistant
from src.ai.price_predictor import PricePredictor
from src.ai.recommendation_engine import RecommendationEngine
from src.ai.smart_search import SmartSearch
from src.api.schemas import (
    AISearchRequest,
    AISearchResponse,
    ChatRequest,
    ChatResponse,
    PredictResponse,
    RecommendRequest,
)

router = APIRouter(prefix="/ai", tags=["AI"])

_smart_search = SmartSearch()
_recommender = RecommendationEngine()
_predictor = PricePredictor()
_chat = ChatAssistant()


@router.post("/search", response_model=AISearchResponse)
def ai_search(req: AISearchRequest) -> AISearchResponse:
    """Natural language product search powered by AI."""
    result = _smart_search.search(req.query, limit=req.limit)
    return AISearchResponse(**result)


@router.post("/recommend")
def recommend(req: RecommendRequest) -> Dict[str, Any]:
    """Get AI-powered product recommendations."""
    if req.product_id:
        results = _recommender.recommend(req.product_id, top_n=req.top_n)
    else:
        results = _recommender.recommend_by_preferences(
            max_price=req.max_price,
            category=req.category,
            min_rating=req.min_rating,
            top_n=req.top_n,
        )
    return {"recommendations": results, "count": len(results)}


@router.post("/predict/{product_id}", response_model=PredictResponse)
def predict_price(product_id: str, days_ahead: int = 30) -> PredictResponse:
    """Predict future price trend for a tracked product."""
    result = _predictor.predict(product_id, days_ahead=days_ahead)
    return PredictResponse(
        product_id=result.get("product_id", product_id),
        method=result.get("method", "unknown"),
        current_price=result.get("current_price"),
        trend=result.get("trend"),
        forecast=result.get("forecast", []),
        error=result.get("error"),
    )


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    """Chat with the NoonBot AI assistant."""
    result = _chat.chat(req.message, reset_history=req.reset_history)
    return ChatResponse(**result)
