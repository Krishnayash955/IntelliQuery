# main.py
"""
Glue: Router + SQL engine + CSV agent.

Exports:
    process(user_msg: str, df: Optional[DataFrame]) -> (result, meta)
"""

from __future__ import annotations

from typing import Any, Tuple

from router import Router
from utils.db import init_demo_schema
from agents.sql_engine import handle_sql
from agents.csv_agent import analyze_csv

# Ensure demo DB exists (you can remove this if using your own DB schema)
init_demo_schema()

router = Router()


def process(user_msg: str, df=None) -> Tuple[Any, Any]:
    """
    Called by the Streamlit UI.

    Returns:
        result: can be dict (SQL info, CSV result) or simple string
        meta:   SQL string or generated Python code (for display)
    """
    mode = router.classify(user_msg)

    # CSV MODE
    if mode == "CSV":
        if df is None:
            return {"error": "No CSV uploaded but CSV-related request was made."}, "No CSV provided."
        result_dict, code = analyze_csv(df, user_msg)
        return result_dict, code

    # SQL SIDE (generation + analysis combined)
    sql_info = handle_sql(user_msg)
    meta_sql = sql_info.get("generated_sql") or sql_info.get("original_input") or ""
    return sql_info, meta_sql
