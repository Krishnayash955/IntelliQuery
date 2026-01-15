# config.py
"""
Global configuration for LLM access (llm7.io via OpenAI-compatible API).
"""

import os
from langchain_openai import ChatOpenAI

# --- API configuration ---
# You can also set these in your system environment instead of editing here.
os.environ["OPENAI_API_KEY"] = "jx6Bk8rZ4KhlSXE6/131aiKw7ZqCWPHH2wvpTnc4FWBJhQBXe4ExQ9Pw4ANHpXTwZQ+qfokO3naAsXdhjoniyG6eyo851GoIXNEFBWqKNxhLK6nfmwwOBGrGF6Bh5dpr6jgX"
os.environ["OPENAI_API_BASE"] = "https://api.llm7.io/v1"


def get_llm(model: str = "deepseek-chat", temperature: float = 0.1) -> ChatOpenAI:
    """
    Factory that returns a ChatOpenAI instance configured for llm7.
    """
    return ChatOpenAI(model=model, temperature=temperature)
