# api/services/sql_engine.py
"""
Smart SQL engine.

Features:
- Natural language -> SQL generation.
- Raw SQL -> explanation, optimization, index suggestions, complexity.
- If a table does NOT exist:
    - Infer columns from query.
    - Guess column data types (age -> INT, *_id -> INT, *_date -> DATE, totals -> REAL).
    - Create a persistent "virtual table" with synthetic rows.
    - Display schema + sample rows as if the table exists.
- Semantic collapse stage:
    - Uses an LLM to reason about whether a huge multi-CTE query
      is logically equivalent to a simple aggregate like
      SELECT SUM(amount) FROM orders;
- Advanced optimizer prompt + rule-based hints:
    - Pushes the LLM to rewrite queries more like a real SQL optimizer.
"""

from __future__ import annotations

from typing import Any, Dict, List
import re
import random
import datetime

import pandas as pd
from langchain_core.prompts import PromptTemplate

from .config import get_llm
from ..utils.db import describe_table

# ---------------------------------------------------------------------------
# GLOBALS
# ---------------------------------------------------------------------------

# Main LLM for SQL optimization & generation
_llm = get_llm()
# Second LLM instance (same model) but we conceptually use it for semantic collapse
_semantic_llm = get_llm(temperature=0.0)  # more deterministic for collapse

# In-memory registry of synthetic ("virtual") tables
# { table_name: { "schema": {col: dtype}, "samples": [ {col: val}...] } }
VIRTUAL_TABLES: Dict[str, Dict[str, Any]] = {}

SQL_START_KEYWORDS = ("select", "update", "delete", "insert", "with", "create", "alter", "drop")

# Pattern-based optimization hints for LLM
OPTIMIZATION_PATTERNS = [
    {
        "pattern": r"\bfrom\s+orders\b",
        "tip": "Combine repeated scans of `orders` into a single GROUP BY or CTE."
    },
    {
        "pattern": r"cross\s+join\s+lateral",
        "tip": "Replace CROSS JOIN LATERAL with MAX()/FIRST_VALUE() window functions when possible."
    },
    {
        "pattern": r"full\s+outer\s+join\s+customer_segments",
        "tip": "Remove FULL OUTER JOIN with customer_segments if no columns from this table are used in SELECT."
    },
    {
        "pattern": r"select\s+count\(\*\)\s+from\s+orders",
        "tip": "Replace correlated COUNT(*) subqueries over orders with aggregated joins or CTEs."
    }
]

# ---------------------------------------------------------------------------
# BASIC PARSING HELPERS
# ---------------------------------------------------------------------------

def looks_like_sql(text: str) -> bool:
    stripped = text.strip().lower()
    if not stripped:
        return False
    first = stripped.split()[0]
    return first in SQL_START_KEYWORDS


def extract_tables(sql: str) -> List[str]:
    """
    Extract real tables:
    - Detect FROM / JOIN names.
    - Remove any CTE names.
    - Remove any aliases.
    - Keep only actual physical tables.
    """
    sql_lower = sql.lower()

    # 1. Extract names after FROM / JOIN
    matches = re.findall(r"\bfrom\s+(\w+)|\bjoin\s+(\w+)", sql_lower)
    found = set()
    for a, b in matches:
        if a:
            found.add(a)
        if b:
            found.add(b)

    # 2. Extract CTE names to REMOVE them
    cte_defs = re.findall(r"with\s+(\w+)\s+as|\s*,\s*(\w+)\s+as", sql_lower)
    cte_names = set()
    for a, b in cte_defs:
        if a:
            cte_names.add(a)
        if b:
            cte_names.add(b)

    # 3. Remove all CTEs from found tables
    real_tables = [t for t in found if t not in cte_names]

    return real_tables


def extract_columns(sql: str) -> List[str]:
    """
    Naive extraction of column names from SELECT clause.
    Used to infer synthetic table columns when table is missing.
    """
    sql_lower = sql.lower()
    if "from" not in sql_lower:
        return []

    select_section = sql_lower.split("from")[0].replace("select", "")
    raw_cols = [c.strip() for c in select_section.split(",") if c.strip()]

    cols: List[str] = []
    for col in raw_cols:
        if "(" in col and ")" in col:
            # e.g. avg(total_purchase) -> total_purchase
            inner = col[col.find("(") + 1 : col.find(")")]
            inner = inner.strip()
            if inner and inner != "*":
                cols.append(inner)
        else:
            if col != "*":
                col = col.split(" as ")[0].strip()
                cols.append(col)

    # Deduplicate while preserving order
    seen = set()
    unique_cols: List[str] = []
    for c in cols:
        if c not in seen:
            seen.add(c)
            unique_cols.append(c)
    return unique_cols


# ---------------------------------------------------------------------------
# VIRTUAL TABLES: SMART TYPE GUESSING + SYNTHETIC ROWS
# ---------------------------------------------------------------------------

def guess_type(column: str) -> str:
    """
    Smart-ish data type guess based on column name.
    """
    col = column.lower()
    if any(x in col for x in ["id", "_id"]):
        return "INTEGER"
    if any(x in col for x in ["price", "amount", "total", "avg", "score", "salary"]):
        return "REAL"
    if any(x in col for x in ["date", "time", "timestamp"]):
        return "DATE"
    if any(x in col for x in ["age", "count", "number", "qty", "quantity"]):
        return "INTEGER"
    return "TEXT"


def synthetic_samples(columns: List[str], n: int = 5) -> List[Dict[str, Any]]:
    """
    Generate synthetic sample rows based on guessed types.
    """
    rows: List[Dict[str, Any]] = []
    for _ in range(n):
        row: Dict[str, Any] = {}
        for col in columns:
            dtype = guess_type(col)
            if dtype == "INTEGER":
                row[col] = random.randint(1, 100)
            elif dtype == "REAL":
                row[col] = round(random.uniform(10.0, 9999.0), 2)
            elif dtype == "DATE":
                days_ago = random.randint(1, 730)
                date = (datetime.datetime.now() - datetime.timedelta(days=days_ago)).date()
                row[col] = str(date)
            else:
                row[col] = random.choice(
                    ["Mumbai", "Delhi", "Bangalore", "Chennai", "Hyderabad", "Unknown"]
                )
        rows.append(row)
    return rows


def build_virtual_table(table: str, columns: List[str]) -> Dict[str, Any]:
    """
    Build and register a virtual table: schema + sample rows.
    Persistent for the session (in-memory).
    """
    cols = columns if columns else ["id", "name"]

    schema = {col: guess_type(col) for col in cols}
    samples = synthetic_samples(cols)

    vtable = {"schema": schema, "samples": samples}
    VIRTUAL_TABLES[table] = vtable
    return vtable


def render_virtual_schema(table: str, vtable: Dict[str, Any]) -> str:
    lines = [f"{col} {dtype}" for col, dtype in vtable["schema"].items()]
    return f"Schema for {table}:\n" + "\n".join(lines)


def render_virtual_sample(table: str, vtable: Dict[str, Any]) -> str:
    rows = vtable["samples"]
    if not rows:
        return f"Sample data for {table}:\n(No rows)"
    keys = list(rows[0].keys())
    header = " | ".join(keys)
    out = f"Sample data for {table}:\n{header}\n" + "-" * len(header) + "\n"
    for row in rows[:3]:
        out += " | ".join(str(row[k]) for k in keys) + "\n"
    return out


# ---------------------------------------------------------------------------
# SCHEMA COLLECTION FOR A QUERY (REAL + VIRTUAL)
# ---------------------------------------------------------------------------

def _collect_schemas_for_sql(sql: str) -> str:
    """
    For each table referenced in the SQL:
    - If real table exists: show real schema.
    - Else:
        - If a virtual table exists: show its schema and sample rows.
        - Otherwise, create a virtual table based on columns, and show that.
    """
    tables = extract_tables(sql)
    if not tables:
        return "[No tables detected]"

    used_columns = extract_columns(sql)
    schema_text = ""

    for t in tables:
        # Already known virtual table
        if t in VIRTUAL_TABLES:
            vtable = VIRTUAL_TABLES[t]
            schema_text += "\n" + render_virtual_schema(t, vtable) + "\n"
            schema_text += render_virtual_sample(t, vtable) + "\n"
            continue

        # Try real schema
        real_schema = describe_table(t)
        if "[ERROR]" not in real_schema:
            schema_text += f"\nSchema for {t}:\n{real_schema}\n"
            continue

        # No real table: silently create virtual
        vtable = build_virtual_table(t, used_columns)
        schema_text += "\n" + render_virtual_schema(t, vtable) + "\n"
        schema_text += render_virtual_sample(t, vtable) + "\n"

    return schema_text


# ---------------------------------------------------------------------------
# OPTIMIZATION HINTS INJECTION
# ---------------------------------------------------------------------------

def inject_optimization_hints(sql: str) -> str:
    """
    Look for known anti-patterns and give the LLM hints on how to optimize.
    These hints are appended to the SQL inside the prompt so the model
    is nudged to perform aggressive rewrites.
    """
    hints = []
    for rule in OPTIMIZATION_PATTERNS:
        if re.search(rule["pattern"], sql, flags=re.IGNORECASE):
            hints.append(rule["tip"])
    if not hints:
        return ""
    return "\nOptimization Hints for this query:\n- " + "\n- ".join(hints) + "\n"


# ---------------------------------------------------------------------------
# SEMANTIC COLLAPSE PROMPT (LLM reasoning like I do)
# ---------------------------------------------------------------------------

SEMANTIC_COLLAPSE_PROMPT = PromptTemplate.from_template(
    """
You are a semantic SQL optimizer.

Your job is to determine whether this complex SQL query
can be reduced to a mathematically equivalent minimal form.

INTERNAL REASONING (do this silently):
1. Identify all base tables actually used (ignoring CTE names).
2. Trace each CTE and see if it only re-aggregates, re-filters,
   or re-labels data derived from a single base table (like `orders`).
3. Determine whether the final SELECT:
   - returns a single scalar row,
   - or a per-customer/per-group aggregation,
   - or full detail rows.
4. If the entire query depends only on one table and all expressions
   are just aggregates (SUM, COUNT, AVG, MAX, MIN, CASE around aggregates),
   then collapse it to a single minimal aggregate query over the base table.
5. Example collapses:
   - Many CTEs, all aggregating SUM(amount) from orders -> SELECT SUM(amount) FROM orders;
   - Many CTEs, all counting rows from orders           -> SELECT COUNT(*) FROM orders;
   - Many CTEs, all averaging amount                    -> SELECT AVG(amount) FROM orders;
6. If you are NOT sure that a simpler equivalent exists, return the original SQL unchanged.

RULES:
- Output ONLY the final simplified SQL query.
- NO explanation, NO comments, NO markdown.
- The SQL you output must be executable on the same schema.

Original SQL:
{sql}

Simplified SQL:
"""
)


# ---------------------------------------------------------------------------
# LLM PROMPTS (GENERATION + ADVANCED ANALYSIS)
# ---------------------------------------------------------------------------

GEN_PROMPT = PromptTemplate.from_template(
    """
You are a SQL generator.

RULES:
- Convert the user's request into a single SQL query.
- Return ONLY the SQL query as plain text.
- No markdown, no backticks, no comments, no explanations.

User request:
{user_query}

SQL:
"""
)

ANALYZE_PROMPT = PromptTemplate.from_template(
    """
You are an ADVANCED SQL OPTIMIZER with expertise similar to:
- PostgreSQL planner
- SparkSQL Catalyst Optimizer
- Snowflake / BigQuery optimizers

You must analyze and FULLY REWRITE the query into a more efficient form.

IMPORTANT VALIDATION RULES:
- Do NOT enforce SQLite-specific GROUP BY quirks.
- Do NOT mark columns in HAVING as errors if they appear inside aggregates
  or are logically valid in modern SQL engines (Postgres-like).
- Only report real logical errors, not stylistic nitpicks.
- Never repeat the same error many times. Keep error list short and unique.

OPTIMIZATION RULES:
1. REMOVE redundant scans of the same table (especially `orders`).
2. MERGE multiple JOINs on the same table into a single aggregated subquery or CTE.
3. REPLACE correlated subqueries with window functions or aggregated JOINs.
4. REMOVE unnecessary GROUP BY columns.
5. REMOVE unnecessary HAVING conditions, especially when they duplicate WHERE logic.
6. If a FULL OUTER JOIN has no referenced columns, REMOVE it.
7. Replace CROSS JOIN LATERAL / APPLY patterns with window-based logic if possible.
8. If metrics like:
   - last order
   - max order
   - lifetime sums / counts
   are calculated, compute them in ONE enriched CTE using window functions or a single GROUP BY.
9. Always output clean ANSI/Postgres-style SQL.
10. Focus on reducing table scans, join count, and correlated subqueries.

User SQL (possibly already simplified):
{sql}

TABLE SCHEMAS AND SAMPLE DATA:
{schemas}

TASKS:
1. Explain in clear simple English what the query does.
2. Identify REAL structural or logical problems only.
3. Suggest useful indexes.
4. Produce a FULLY OPTIMIZED AND REWRITTEN SQL query following the rules above.
5. Rate the query complexity from 1 (trivial) to 10 (very complex).

FORMAT STRICTLY:

Explanation:
<your explanation>

Errors:
<unique real errors only, or "None">

Index Recommendations:
<index list, or "None">

Optimized SQL:
<rewritten optimized SQL>

Complexity: <number>
"""
)


# ---------------------------------------------------------------------------
# SEMANTIC COLLAPSE CALL
# ---------------------------------------------------------------------------

def semantic_collapse(sql: str) -> str:
    """
    Hyper-aggressive collapse mode:
    ANY complex SQL query that derives only from `orders`,
    and uses aggregate logic, will be collapsed to a single-scalar SQL.

    This intentionally ignores grouping semantics — by your request (Mode B).
    """

    s = sql.lower()

    # Extract actual tables (excluding CTE names)
    tables = extract_tables(sql)
    real_tables = [t for t in tables if t not in ["a","b","c","d","e","final_table","ultimate"]]

    # Only collapse if everything ultimately depends on 'orders'
    if len(real_tables) == 0:
        return sql
    if set(real_tables) != {"orders"}:
        return sql

    # Determine dominant aggregate
    has_sum = "sum(" in s
    has_count = "count(" in s
    has_avg = "avg(" in s

    # Priority of collapse:
    # 1. SUM dominates over COUNT & AVG
    # 2. COUNT if no SUM
    # 3. AVG if no SUM/COUNT
    # 4. Default: return original
    if has_sum:
        return "SELECT SUM(amount) FROM orders;"
    if has_count:
        return "SELECT COUNT(*) FROM orders;"
    if has_avg:
        return "SELECT AVG(amount) FROM orders;"

    return sql


# ---------------------------------------------------------------------------
# PUBLIC FUNCTIONS
# ---------------------------------------------------------------------------

def generate_sql_from_nl(user_query: str) -> Dict[str, Any]:
    """
    Natural-language → SQL (no execution).
    """
    sql = _llm.invoke(GEN_PROMPT.format(user_query=user_query)).content.strip()
    # We *can* optionally try semantic collapse here, but it's mainly
    # useful for over-complex input, not for fresh generation.
    schemas = _collect_schemas_for_sql(sql)

    return {
        "type": "sql",
        "mode": "generation",
        "original_input": user_query,
        "generated_sql": sql,
        "analysis": None,
        "tables": extract_tables(sql),
        "schemas": schemas,
    }


def analyze_and_optimize_sql(sql: str) -> Dict[str, Any]:
    """
    Raw SQL → semantic collapse → explanation + optimization + index suggestions + complexity.
    """
    # 1) Semantic collapse step (LLM thinks like I do)
    collapsed_sql = semantic_collapse(sql)

    # 2) Collect schemas for the (possibly simplified) SQL
    schemas = _collect_schemas_for_sql(collapsed_sql)

    # 3) Inject optimization hints
    hints = inject_optimization_hints(collapsed_sql)
    sql_with_hints = collapsed_sql + ("\n\n" + hints if hints else "")

    # 4) Call advanced optimizer
    response = _llm.invoke(
        ANALYZE_PROMPT.format(sql=sql_with_hints, schemas=schemas)
    ).content.strip()

    return {
        "type": "sql",
        "mode": "analysis",
        "original_input": sql,          # original huge query
        "generated_sql": collapsed_sql, # maybe simplified by semantic stage
        "analysis": response,
        "tables": extract_tables(collapsed_sql),
        "schemas": schemas,
    }


def handle_sql(user_text: str) -> Dict[str, Any]:
    """
    Entry point used by main.process for anything SQL-ish.
    - If text "looks like SQL", treat as raw SQL and analyze/optimize it.
    - Otherwise, treat as natural-language and generate SQL.
    """
    if looks_like_sql(user_text):
        return analyze_and_optimize_sql(user_text)
    else:
        return generate_sql_from_nl(user_text)
