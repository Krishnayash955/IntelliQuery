# api/services/config.py
"""
Global configuration for LLM access (llm7.io via OpenAI-compatible API).
"""

import os
from django.conf import settings
from langchain_openai import ChatOpenAI

# Set environment variables from Django settings
os.environ["OPENAI_API_KEY"] = settings.LLM_API_KEY
os.environ["OPENAI_API_BASE"] = settings.LLM_API_BASE


def get_llm(model: str = "deepseek-chat", temperature: float = 0.1) -> ChatOpenAI:
    """
    Factory that returns a ChatOpenAI instance configured for llm7.
    """
    return ChatOpenAI(model=model, temperature=temperature)
