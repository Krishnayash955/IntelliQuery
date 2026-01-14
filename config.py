# config.py
"""
Global configuration for LLM access (llm7.io via OpenAI-compatible API).
"""

import os
from langchain_openai import ChatOpenAI

# --- API configuration ---
# You can also set these in your system environment instead of editing here.
os.environ["OPENAI_API_KEY"] = "your_api_key"
os.environ["OPENAI_API_BASE"] = "https://api.llm7.io/v1"


def get_llm(model: str = "deepseek-chat", temperature: float = 0.1) -> ChatOpenAI:
    """
    Factory that returns a ChatOpenAI instance configured for llm7.
    """
    return ChatOpenAI(model=model, temperature=temperature)
