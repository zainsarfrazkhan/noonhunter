"""Conversational AI assistant for noon.com product queries."""
from __future__ import annotations

from typing import Dict, List

from config.settings import settings
from src.utils.logger import get_logger

log = get_logger(__name__)

_SYSTEM_PROMPT = """You are NoonBot, an expert AI shopping assistant for noon.com UAE.
You help users find the best products, compare prices, evaluate deals, and make smart buying
decisions in the UAE market. All prices are in AED (UAE Dirham).

Guidelines:
- Always be helpful, concise, and specific to the UAE market.
- When recommending products, mention key specs, prices, and value for money.
- If you don't have specific product data, suggest how to find it on noon.com.
- Consider seasonal sales like Dubai Shopping Festival, Ramadan, and White Friday.
"""


class ChatAssistant:
    """Conversational product-hunting assistant powered by OpenAI.

    Gracefully degrades to a static response when OpenAI is not configured.
    """

    def __init__(self):
        self._client = None
        self._conversation_history: List[Dict[str, str]] = []

        if settings.openai_enabled:
            try:
                from openai import OpenAI  # type: ignore
                self._client = OpenAI(api_key=settings.openai_api_key)
                log.info("ChatAssistant: OpenAI client initialised.")
            except ImportError:
                log.warning("openai package not installed.")

    # ---------------------------------------------------------------- public
    def chat(self, user_message: str, reset_history: bool = False) -> Dict:
        """Send *user_message* and return the assistant's reply."""
        if reset_history:
            self._conversation_history = []

        self._conversation_history.append(
            {"role": "user", "content": user_message}
        )

        if not self._client:
            reply = self._fallback_response(user_message)
        else:
            reply = self._openai_chat()

        self._conversation_history.append(
            {"role": "assistant", "content": reply}
        )

        return {
            "reply": reply,
            "history_length": len(self._conversation_history),
            "ai_powered": self._client is not None,
        }

    def reset(self) -> None:
        """Clear conversation history."""
        self._conversation_history = []

    # ---------------------------------------------------------------- private
    def _openai_chat(self) -> str:
        messages = [{"role": "system", "content": _SYSTEM_PROMPT}] + self._conversation_history
        try:
            resp = self._client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=messages,
                temperature=0.7,
                max_tokens=512,
            )
            return resp.choices[0].message.content.strip()
        except Exception as exc:
            log.error(f"OpenAI chat error: {exc}")
            return (
                "I'm having trouble connecting to the AI service right now. "
                "Please try again in a moment."
            )

    @staticmethod
    def _fallback_response(message: str) -> str:
        """Basic rule-based fallback when OpenAI is unavailable."""
        msg_lower = message.lower()

        if any(w in msg_lower for w in ["deal", "discount", "offer", "sale"]):
            return (
                "🔥 To find the best deals on noon.com UAE, check the /api/deals endpoint "
                "or use the Deals section in the dashboard. Flash sales typically happen "
                "on Fridays and during major shopping events!"
            )
        if any(w in msg_lower for w in ["price", "cost", "aed", "cheap", "budget"]):
            return (
                "💰 I can track prices for any noon.com product! Use /api/track to add a "
                "product and I'll notify you when the price drops to your target."
            )
        if any(w in msg_lower for w in ["recommend", "suggest", "best", "good"]):
            return (
                "⭐ Use /api/ai/recommend for personalised product recommendations, or "
                "try /api/trends for what's trending on noon.com right now!"
            )
        return (
            "👋 I'm NoonBot! I can help you find deals, track prices, and discover great "
            "products on noon.com UAE. Enable OpenAI integration for full AI capabilities. "
            "Try asking about deals, price tracking, or product recommendations!"
        )
