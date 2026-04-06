"""Pydantic request/response models for the API."""
from __future__ import annotations

import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, HttpUrl


# ─────────────────────────────── Products
class ProductBase(BaseModel):
    product_id: str
    name: str
    brand: Optional[str] = None
    category: Optional[str] = None
    seller: Optional[str] = None
    current_price: Optional[float] = None
    original_price: Optional[float] = None
    discount_pct: Optional[float] = None
    rating: Optional[float] = None
    review_count: Optional[int] = None
    image_url: Optional[str] = None
    product_url: Optional[str] = None
    is_available: bool = True
    delivery_info: Optional[str] = None


class ProductResponse(ProductBase):
    created_at: Optional[datetime.datetime] = None
    updated_at: Optional[datetime.datetime] = None

    model_config = {"from_attributes": True}


# ─────────────────────────────── Search
class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Search query")
    page: int = Field(default=1, ge=1)
    min_price: Optional[float] = Field(default=None, ge=0)
    max_price: Optional[float] = Field(default=None, ge=0)
    min_rating: Optional[float] = Field(default=None, ge=0, le=5)
    brand: Optional[str] = None
    sort_by: str = Field(default="popularity")


class SearchResponse(BaseModel):
    query: str
    page: int
    results: List[Dict[str, Any]]
    count: int


# ─────────────────────────────── Tracking
class TrackRequest(BaseModel):
    product_url: str = Field(..., description="Full noon.com product URL")


class TrackResponse(BaseModel):
    product_id: Optional[str]
    message: str
    success: bool


class PriceHistoryEntry(BaseModel):
    price: float
    original_price: Optional[float] = None
    discount_pct: Optional[float] = None
    is_available: bool
    recorded_at: datetime.datetime

    model_config = {"from_attributes": True}


class PriceHistoryResponse(BaseModel):
    product_id: str
    history: List[PriceHistoryEntry]
    stats: Dict[str, Any]


# ─────────────────────────────── Deals
class DealResponse(BaseModel):
    products: List[Dict[str, Any]]
    count: int


# ─────────────────────────────── Alerts
class AlertCreateRequest(BaseModel):
    product_id: str
    target_price: float = Field(..., gt=0)
    email: Optional[str] = None
    webhook_url: Optional[str] = None


class AlertResponse(BaseModel):
    alert_id: Optional[int] = None
    product_id: str
    target_price: float
    email: Optional[str] = None
    webhook_url: Optional[str] = None
    is_active: bool = True
    triggered_at: Optional[str] = None
    created_at: Optional[str] = None
    error: Optional[str] = None


class AlertListResponse(BaseModel):
    alerts: List[AlertResponse]
    count: int


# ─────────────────────────────── AI
class AISearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    limit: int = Field(default=20, ge=1, le=100)


class AISearchResponse(BaseModel):
    query: str
    parsed_params: Dict[str, Any]
    results: List[Dict[str, Any]]
    count: int


class RecommendRequest(BaseModel):
    product_id: Optional[str] = None
    max_price: float = Field(default=1000, ge=0)
    category: str = ""
    min_rating: float = Field(default=3.5, ge=0, le=5)
    top_n: int = Field(default=10, ge=1, le=50)


class PredictResponse(BaseModel):
    product_id: str
    method: str
    current_price: Optional[float]
    trend: Optional[str] = None
    forecast: List[Dict[str, Any]] = []
    error: Optional[str] = None


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    reset_history: bool = False


class ChatResponse(BaseModel):
    reply: str
    history_length: int
    ai_powered: bool


# ─────────────────────────────── Compare
class CompareRequest(BaseModel):
    query: str = Field(..., min_length=1)
    limit: int = Field(default=20, ge=1, le=100)


# ─────────────────────────────── Analytics
class CategoryAnalyticsResponse(BaseModel):
    category: str
    trending: List[Dict[str, Any]]
    deals: List[Dict[str, Any]]
    top_rated: List[Dict[str, Any]]
