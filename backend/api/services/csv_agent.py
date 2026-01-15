# api/services/csv_agent.py
"""
CSV analysis agent.

- Uses pandas + matplotlib
- Supports multiple plots: fig1, fig2, fig3, ...
- LLM must output ONLY Python code (no markdown, no text).
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from langchain_core.prompts import PromptTemplate

from .config import get_llm

_llm = get_llm()

CSV_PROMPT = PromptTemplate.from_template(
    """
You are a Python data analysis assistant.

You will REASON internally, but your final output must be ONLY Python code.

STRICT RULES:
- Output ONLY valid Python code.
- NO markdown, NO backticks, NO comments, NO explanations.
- Use the existing pandas DataFrame named df.
- Use ONLY matplotlib for plotting, NEVER seaborn.
- You MAY create multiple plots.
- Each plot MUST store its figure in variables: fig1, fig2, fig3, ...
- Any non-plot output MUST be stored in a variable named: result
- Do NOT print anything.

User request:
{query}

Now think about the best way to solve this, and then write ONLY the final Python code:
"""
)


def analyze_csv(df: pd.DataFrame, user_msg: str) -> tuple[Dict[str, Any], str]:
    """
    Generate and execute pandas/matplotlib code from LLM.

    Returns:
        (result_dict, raw_code)
        result_dict:
            {
              "figures": [matplotlib.fig.Figure, ...],
              "result": any
            }
        or
            { "error": "..." }
    """
    code = _llm.invoke(CSV_PROMPT.format(query=user_msg)).content.strip()

    local_vars: Dict[str, Any] = {"df": df, "plt": plt, "result": None}

    try:
        exec(code, {}, local_vars)

        figures = []
        for key, val in local_vars.items():
            if key.startswith("fig") and hasattr(val, "savefig"):
                figures.append(val)

        return {"figures": figures, "result": local_vars.get("result")}, code

    except Exception as e:
        return {"error": f"CODE ERROR: {e}"}, code
