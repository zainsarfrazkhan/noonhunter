"""Tests for AI modules."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from src.ai.chat_assistant import ChatAssistant
from src.ai.smart_search import SmartSearch


class TestChatAssistant:
    def test_fallback_deal_response(self):
        chat = ChatAssistant()
        # Force no OpenAI client
        chat._client = None
        result = chat.chat("What are the best deals today?")
        assert "deal" in result["reply"].lower() or "noon" in result["reply"].lower()
        assert result["ai_powered"] is False

    def test_fallback_price_response(self):
        chat = ChatAssistant()
        chat._client = None
        result = chat.chat("How much does an iPhone cost in AED?")
        assert result["reply"]
        assert result["history_length"] == 2

    def test_reset_history(self):
        chat = ChatAssistant()
        chat._client = None
        chat.chat("first message")
        chat.chat("second message")
        result = chat.chat("reset now", reset_history=True)
        assert result["history_length"] == 2  # only this message + reply

    def test_reset_method(self):
        chat = ChatAssistant()
        chat._client = None
        chat.chat("hello")
        chat.reset()
        assert chat._conversation_history == []


class TestSmartSearch:
    @patch("src.ai.smart_search.SearchEngine.search")
    def test_search_without_openai(self, mock_search):
        mock_search.return_value = []
        searcher = SmartSearch()
        searcher._client = None
        result = searcher.search("budget phone under 500 AED")
        assert result["query"] == "budget phone under 500 AED"
        assert "results" in result
        mock_search.assert_called_once()

    @patch("src.ai.smart_search.SearchEngine.search")
    def test_search_returns_dict(self, mock_search):
        mock_search.return_value = []
        searcher = SmartSearch()
        searcher._client = None
        result = searcher.search("laptop")
        assert isinstance(result, dict)
        assert "count" in result
        assert "parsed_params" in result
