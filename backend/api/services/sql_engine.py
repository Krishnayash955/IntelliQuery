# api/services/sql_engine.py
"""
Advanced LangChain-powered SQL engine for natural language to SQL conversion,
query execution, optimization, and comprehensive database interactions.

Features:
- Natural language -> SQL generation with context-aware prompts
- Direct SQL execution with real results
- Query explanation and optimization suggestions
- Database schema exploration
- Support for various query patterns (aggregations, joins, subqueries, etc.)
- Intelligent query intent classification
- Error recovery and query refinement
"""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine
from langchain_core.prompts import ChatPromptTemplate, FewShotChatMessagePromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_community.utilities import SQLDatabase

from .config import get_llm

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# LLM INSTANCES
# ---------------------------------------------------------------------------

_llm = get_llm(temperature=0.0)  # Deterministic for SQL generation
_llm_creative = get_llm(temperature=0.3)  # Slightly creative for explanations

# ---------------------------------------------------------------------------
# QUERY CLASSIFICATION
# ---------------------------------------------------------------------------

SQL_START_KEYWORDS = (
    "select", "update", "delete", "insert", "with", "create", "alter", 
    "drop", "show", "describe", "explain", "truncate", "grant", "revoke"
)

# Intent classification keywords
INTENT_PATTERNS = {
    "advice": [
        "recommend", "optimize", "optimization", "suggest", "suggestions",
        "improve", "improvement", "advice", "best practice", "best practices",
        "tips", "help me improve", "how can i improve", "what should i",
        "analyze my", "review my", "audit", "health check", "performance tips"
    ],
    "schema_exploration": [
        "what tables", "list tables", "show tables", "describe table",
        "what columns", "show columns", "table structure", "schema",
        "what fields", "list columns", "table info", "database structure",
        "show me the tables", "what's in the database", "explore database"
    ],
    "aggregation": [
        "count", "sum", "average", "avg", "total", "maximum", "minimum",
        "max", "min", "how many", "how much", "aggregate", "group by",
        "grouped", "per", "each", "statistics", "stats"
    ],
    "comparison": [
        "compare", "difference", "versus", "vs", "between", "more than",
        "less than", "greater", "smaller", "highest", "lowest", "top",
        "bottom", "rank", "ranking"
    ],
    "time_based": [
        "today", "yesterday", "last week", "last month", "this year",
        "between dates", "date range", "before", "after", "recent",
        "latest", "oldest", "when", "timeline", "history", "trend"
    ],
    "search": [
        "find", "search", "look for", "where", "filter", "containing",
        "matching", "like", "similar", "starts with", "ends with"
    ],
    "relationship": [
        "related", "associated", "linked", "connected", "belongs to",
        "has", "with", "join", "relationship", "foreign key"
    ],
    "modification": [
        "insert", "add", "create new", "update", "change", "modify",
        "delete", "remove", "drop"
    ]
}

# Few-shot examples for better SQL generation
SQL_EXAMPLES = [
    {
        "input": "Show me all employees",
        "output": "SELECT * FROM employees"
    },
    {
        "input": "How many customers do we have?",
        "output": "SELECT COUNT(*) as customer_count FROM customers"
    },
    {
        "input": "List the top 5 products by sales",
        "output": "SELECT product_name, SUM(quantity) as total_sales FROM order_items oi JOIN products p ON oi.product_id = p.id GROUP BY product_name ORDER BY total_sales DESC LIMIT 5"
    },
    {
        "input": "Find employees in the Sales department",
        "output": "SELECT e.* FROM employees e JOIN departments d ON e.department_id = d.id WHERE d.name = 'Sales'"
    },
    {
        "input": "What is the average salary by department?",
        "output": "SELECT d.name as department, AVG(e.salary) as avg_salary FROM employees e JOIN departments d ON e.department_id = d.id GROUP BY d.name ORDER BY avg_salary DESC"
    },
    {
        "input": "Show orders from last month",
        "output": "SELECT * FROM orders WHERE order_date >= DATE_TRUNC('month', CURRENT_DATE - INTERVAL '1 month') AND order_date < DATE_TRUNC('month', CURRENT_DATE)"
    },
    {
        "input": "Find customers who haven't placed any orders",
        "output": "SELECT c.* FROM customers c LEFT JOIN orders o ON c.id = o.customer_id WHERE o.id IS NULL"
    },
    {
        "input": "What tables are in the database?",
        "output": "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' ORDER BY table_name"
    },
    {
        "input": "Show columns in the users table",
        "output": "SELECT column_name, data_type, is_nullable FROM information_schema.columns WHERE table_name = 'users' ORDER BY ordinal_position"
    },
    {
        "input": "Count records in each table",
        "output": "SELECT schemaname, relname as table_name, n_live_tup as row_count FROM pg_stat_user_tables ORDER BY n_live_tup DESC"
    }
]


# ---------------------------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------------------------

def looks_like_sql(text: str) -> bool:
    """Check if the input looks like a SQL query."""
    stripped = text.strip().lower()
    if not stripped:
        return False
    
    # Remove leading comments
    lines = stripped.split('\n')
    for line in lines:
        line = line.strip()
        if line and not line.startswith('--'):
            first_word = line.split()[0] if line.split() else ""
            return first_word in SQL_START_KEYWORDS
    
    return False


def classify_query_intent(text: str) -> List[str]:
    """Classify the intent of a natural language query."""
    text_lower = text.lower()
    intents = []
    
    for intent, keywords in INTENT_PATTERNS.items():
        if any(keyword in text_lower for keyword in keywords):
            intents.append(intent)
    
    return intents if intents else ["general"]


def is_advice_request(text: str) -> bool:
    """Check if the user is asking for advice/recommendations."""
    return "advice" in classify_query_intent(text)


def is_schema_exploration(text: str) -> bool:
    """Check if the user wants to explore the database schema."""
    return "schema_exploration" in classify_query_intent(text)


def validate_sql_response(response: str) -> Tuple[bool, str]:
    """
    Validate if the LLM response is actually a SQL query.
    Returns (is_valid, cleaned_sql or error_message)
    """
    if not response:
        return False, "Empty response"
    
    # Clean the response
    cleaned = response.strip()
    
    # Remove markdown code blocks
    if '```sql' in cleaned.lower():
        match = re.search(r'```sql\s*(.*?)\s*```', cleaned, re.DOTALL | re.IGNORECASE)
        if match:
            cleaned = match.group(1).strip()
    elif '```' in cleaned:
        match = re.search(r'```\s*(.*?)\s*```', cleaned, re.DOTALL)
        if match:
            cleaned = match.group(1).strip()
    
    # Remove SQLQuery: prefix
    if cleaned.lower().startswith('sqlquery:'):
        cleaned = cleaned[9:].strip()
    
    # Check if it starts with a SQL keyword
    first_line = cleaned.split('\n')[0].strip().lower()
    first_word = first_line.split()[0] if first_line.split() else ""
    
    if first_word not in SQL_START_KEYWORDS:
        # Check for obvious non-SQL patterns
        non_sql_indicators = [
            "let's", "let me", "here's", "here is", "i would", "i'll",
            "you should", "you can", "to answer", "the query", "this query",
            "certainly", "sure", "of course", "based on"
        ]
        
        if any(indicator in cleaned.lower()[:150] for indicator in non_sql_indicators):
            return False, cleaned  # Return the natural language as-is
        
        return False, f"Response doesn't start with SQL keyword: {first_word}"
    
    return True, cleaned


def extract_tables_from_sql(sql: str) -> List[str]:
    """Extract table names from a SQL query."""
    sql_lower = sql.lower()
    
    # Extract names after FROM / JOIN / INTO / UPDATE
    patterns = [
        r'\bfrom\s+([a-zA-Z_][a-zA-Z0-9_]*)',
        r'\bjoin\s+([a-zA-Z_][a-zA-Z0-9_]*)',
        r'\binto\s+([a-zA-Z_][a-zA-Z0-9_]*)',
        r'\bupdate\s+([a-zA-Z_][a-zA-Z0-9_]*)',
    ]
    
    found = set()
    for pattern in patterns:
        matches = re.findall(pattern, sql_lower)
        found.update(matches)
    
    # Remove common SQL keywords
    keywords = {
        'select', 'from', 'where', 'join', 'on', 'and', 'or', 'not', 
        'in', 'is', 'null', 'like', 'between', 'group', 'by', 'order',
        'having', 'limit', 'offset', 'union', 'intersect', 'except',
        'inner', 'outer', 'left', 'right', 'full', 'cross', 'natural'
    }
    
    return [t for t in found if t not in keywords]


def get_database_schema(engine: Engine, max_tables: int = 50) -> str:
    """Get the database schema as a formatted string."""
    try:
        inspector = inspect(engine)
        tables = inspector.get_table_names()[:max_tables]
        
        schema_parts = []
        for table in tables:
            try:
                columns = inspector.get_columns(table)
                pk_cols = inspector.get_pk_constraint(table).get('constrained_columns', []) or []
                fk_info = inspector.get_foreign_keys(table)
                
                col_descriptions = []
                for col in columns:
                    col_str = f"{col['name']} ({col['type']})"
                    if col['name'] in pk_cols:
                        col_str += " PK"
                    if col.get('nullable') == False:
                        col_str += " NOT NULL"
                    col_descriptions.append(col_str)
                
                fk_descriptions = []
                for fk in fk_info:
                    ref_table = fk.get('referred_table')
                    local_cols = fk.get('constrained_columns', [])
                    ref_cols = fk.get('referred_columns', [])
                    if ref_table and local_cols:
                        fk_descriptions.append(f"{','.join(local_cols)} -> {ref_table}({','.join(ref_cols)})")
                
                table_desc = f"Table: {table}\n  Columns: {', '.join(col_descriptions)}"
                if fk_descriptions:
                    table_desc += f"\n  Foreign Keys: {', '.join(fk_descriptions)}"
                
                schema_parts.append(table_desc)
            except Exception as e:
                schema_parts.append(f"Table: {table} (error: {e})")
        
        return "\n\n".join(schema_parts)
    except Exception as e:
        logger.error(f"Error getting schema: {e}")
        return f"[Error getting schema: {e}]"


def get_table_sample_data(engine: Engine, table: str, limit: int = 3) -> List[Dict]:
    """Get sample data from a table."""
    try:
        with engine.connect() as conn:
            result = conn.execute(text(f'SELECT * FROM "{table}" LIMIT {limit}'))
            columns = list(result.keys())
            rows = result.fetchall()
            return [dict(zip(columns, row)) for row in rows]
    except Exception as e:
        logger.error(f"Error getting sample data for {table}: {e}")
        return []


def get_database_stats(engine: Engine) -> Dict[str, Any]:
    """Get database statistics."""
    try:
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        stats = {
            "table_count": len(tables),
            "tables": []
        }
        
        with engine.connect() as conn:
            for table in tables[:20]:  # Limit to 20 tables
                try:
                    result = conn.execute(text(f'SELECT COUNT(*) FROM "{table}"'))
                    count = result.scalar()
                    stats["tables"].append({"name": table, "row_count": count})
                except:
                    stats["tables"].append({"name": table, "row_count": "unknown"})
        
        return stats
    except Exception as e:
        return {"error": str(e)}


# ---------------------------------------------------------------------------
# SQL EXECUTION
# ---------------------------------------------------------------------------

def convert_to_serializable(value: Any) -> Any:
    """Convert database values to JSON-serializable types."""
    from decimal import Decimal
    from datetime import date, datetime, time, timedelta
    from uuid import UUID
    
    if value is None:
        return None
    elif isinstance(value, Decimal):
        # Convert Decimal to float
        return float(value)
    elif isinstance(value, (datetime, date)):
        return value.isoformat()
    elif isinstance(value, time):
        return value.isoformat()
    elif isinstance(value, timedelta):
        return str(value)
    elif isinstance(value, UUID):
        return str(value)
    elif isinstance(value, bytes):
        return value.decode('utf-8', errors='replace')
    elif isinstance(value, (list, tuple)):
        return [convert_to_serializable(item) for item in value]
    elif isinstance(value, dict):
        return {k: convert_to_serializable(v) for k, v in value.items()}
    else:
        return value


def execute_sql(engine: Engine, sql: str) -> Dict[str, Any]:
    """
    Execute a SQL query and return results.
    
    Returns:
        Dict with keys: success, data, columns, row_count, error, affected_rows
    """
    try:
        with engine.connect() as conn:
            result = conn.execute(text(sql))
            
            # Determine query type
            sql_stripped = sql.strip().lower()
            first_word = sql_stripped.split()[0] if sql_stripped.split() else ""
            
            if first_word in ('select', 'show', 'describe', 'explain', 'with'):
                rows = result.fetchall()
                columns = list(result.keys()) if rows or result.returns_rows else []
                
                # Handle empty result set
                if not rows and result.returns_rows:
                    columns = list(result.keys())
                
                # Convert each row to serializable format
                data = []
                for row in rows:
                    row_dict = {}
                    for col, val in zip(columns, row):
                        row_dict[col] = convert_to_serializable(val)
                    data.append(row_dict)
                
                return {
                    "success": True,
                    "data": data,
                    "columns": columns,
                    "row_count": len(data),
                    "sql_type": "query"
                }
            else:
                # For INSERT, UPDATE, DELETE, CREATE, etc.
                conn.commit()
                return {
                    "success": True,
                    "affected_rows": result.rowcount,
                    "message": f"Query executed successfully. {result.rowcount} rows affected.",
                    "sql_type": "modification"
                }
                
    except Exception as e:
        error_msg = str(e)
        logger.error(f"SQL execution error: {error_msg}")
        return {
            "success": False,
            "error": error_msg
        }


# ---------------------------------------------------------------------------
# LANGCHAIN SQL GENERATION - ENHANCED
# ---------------------------------------------------------------------------

def create_few_shot_prompt(table_info: str) -> ChatPromptTemplate:
    """Create a few-shot prompt template for SQL generation."""
    
    example_prompt = ChatPromptTemplate.from_messages([
        ("human", "{input}"),
        ("ai", "{output}")
    ])
    
    few_shot_prompt = FewShotChatMessagePromptTemplate(
        example_prompt=example_prompt,
        examples=SQL_EXAMPLES,
    )
    
    final_prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an expert SQL query generator for PostgreSQL databases. Your task is to convert natural language questions into precise, executable SQL queries.

DATABASE SCHEMA:
{table_info}

CRITICAL RULES:
1. Return ONLY the SQL query - no explanations, no markdown, no code blocks.
2. Use exact table and column names from the schema.
3. Use PostgreSQL syntax (e.g., LIMIT not TOP, || for string concatenation).
4. For date operations, use PostgreSQL functions (DATE_TRUNC, INTERVAL, CURRENT_DATE).
5. Always use proper JOINs when relating tables - check foreign keys.
6. Use table aliases for readability in complex queries.
7. Include ORDER BY for meaningful result ordering.
8. Use appropriate aggregate functions (COUNT, SUM, AVG, MIN, MAX) when summarizing.
9. For "top N" queries, use ORDER BY with LIMIT.
10. Handle NULL values appropriately with COALESCE or IS NULL checks.

SCHEMA QUERIES:
- For listing tables: SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'
- For table columns: SELECT column_name, data_type FROM information_schema.columns WHERE table_name = 'tablename'
- For table row counts: SELECT schemaname, relname, n_live_tup FROM pg_stat_user_tables

Here are some examples of good SQL generation:"""),
        few_shot_prompt,
        ("human", "{question}")
    ])
    
    return final_prompt


def generate_sql_with_langchain(user_query: str, engine: Engine, retry_count: int = 0) -> str:
    """
    Use LangChain to generate SQL from natural language with enhanced prompting.
    """
    try:
        # Create SQLDatabase wrapper
        db = SQLDatabase(engine)
        table_info = db.get_table_info()
        
        # Detect query intent for better prompting
        intents = classify_query_intent(user_query)
        
        # Build context-aware prompt
        prompt = create_few_shot_prompt(table_info)
        
        chain = prompt | _llm | StrOutputParser()
        
        sql = chain.invoke({
            "table_info": table_info,
            "question": user_query
        })
        
        # Validate and clean the response
        is_valid, result = validate_sql_response(sql)
        
        if is_valid:
            return result
        elif retry_count < 2:
            # Retry with a more explicit prompt
            logger.warning(f"Invalid SQL response, retrying... Attempt {retry_count + 1}")
            return generate_sql_direct(user_query, engine, explicit=True)
        else:
            # Return the cleaned result even if not valid SQL
            return result
        
    except Exception as e:
        logger.error(f"LangChain SQL generation error: {e}")
        return generate_sql_direct(user_query, engine)


def generate_sql_direct(user_query: str, engine: Engine, explicit: bool = False) -> str:
    """
    Fallback: Generate SQL using direct LLM call with explicit instructions.
    """
    schema = get_database_schema(engine)
    
    system_prompt = """You are a SQL query generator. Generate ONLY the SQL query, nothing else.

DATABASE SCHEMA:
{schema}

STRICT RULES:
1. Output ONLY the SQL query - absolutely no explanations or text.
2. No markdown formatting or code blocks.
3. Use PostgreSQL syntax.
4. Use exact table and column names from the schema."""
    
    if explicit:
        system_prompt += """

IMPORTANT: Your previous response was not a valid SQL query. 
This time, output ONLY the SQL statement starting with SELECT, INSERT, UPDATE, DELETE, or WITH.
Do not include any other text, explanations, or formatting."""
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("human", "{question}")
    ])
    
    chain = prompt | _llm | StrOutputParser()
    
    sql = chain.invoke({"schema": schema, "question": user_query})
    
    # Clean up
    is_valid, cleaned = validate_sql_response(sql)
    return cleaned


def generate_schema_exploration_query(user_query: str, engine: Engine) -> Dict[str, Any]:
    """
    Handle schema exploration queries directly without LLM for common patterns.
    """
    query_lower = user_query.lower()
    
    # Direct pattern matching for common schema queries
    if any(p in query_lower for p in ["list tables", "show tables", "what tables", "all tables"]):
        sql = "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' ORDER BY table_name"
        return {"sql": sql, "direct": True}
    
    if "columns" in query_lower or "fields" in query_lower:
        # Try to extract table name
        tables = extract_table_name_from_query(query_lower, engine)
        if tables:
            table = tables[0]
            sql = f"SELECT column_name, data_type, is_nullable, column_default FROM information_schema.columns WHERE table_name = '{table}' ORDER BY ordinal_position"
            return {"sql": sql, "direct": True}
    
    if any(p in query_lower for p in ["row count", "how many rows", "record count", "table sizes"]):
        sql = "SELECT schemaname, relname as table_name, n_live_tup as row_count FROM pg_stat_user_tables ORDER BY n_live_tup DESC"
        return {"sql": sql, "direct": True}
    
    if "indexes" in query_lower or "indices" in query_lower:
        sql = """
        SELECT tablename, indexname, indexdef 
        FROM pg_indexes 
        WHERE schemaname = 'public' 
        ORDER BY tablename, indexname
        """
        return {"sql": sql, "direct": True}
    
    if "foreign key" in query_lower or "relationships" in query_lower:
        sql = """
        SELECT
            tc.table_name, 
            kcu.column_name,
            ccu.table_name AS foreign_table_name,
            ccu.column_name AS foreign_column_name
        FROM information_schema.table_constraints AS tc
        JOIN information_schema.key_column_usage AS kcu
            ON tc.constraint_name = kcu.constraint_name
        JOIN information_schema.constraint_column_usage AS ccu
            ON ccu.constraint_name = tc.constraint_name
        WHERE tc.constraint_type = 'FOREIGN KEY'
        ORDER BY tc.table_name
        """
        return {"sql": sql, "direct": True}
    
    return {"sql": None, "direct": False}


def extract_table_name_from_query(query: str, engine: Engine) -> List[str]:
    """Extract table names mentioned in a natural language query."""
    inspector = inspect(engine)
    db_tables = set(inspector.get_table_names())
    
    # Find any table names in the query
    words = re.findall(r'\b\w+\b', query.lower())
    found_tables = [w for w in words if w in db_tables]
    
    return found_tables


# ---------------------------------------------------------------------------
# QUERY ANALYSIS AND OPTIMIZATION
# ---------------------------------------------------------------------------

def analyze_and_explain_query(sql: str, engine: Optional[Engine] = None) -> str:
    """Provide an explanation of what a SQL query does."""
    schema_context = ""
    if engine:
        schema_context = f"\n\nDATABASE SCHEMA:\n{get_database_schema(engine)}"
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a SQL expert. Analyze the given SQL query and provide:
1. A clear, concise explanation of what the query does
2. The tables and columns involved
3. Any potential issues or inefficiencies
4. Suggestions for improvement if applicable
{schema_context}

Be practical and concise."""),
        ("human", "Explain this SQL query:\n{sql}")
    ])
    
    chain = prompt | _llm_creative | StrOutputParser()
    
    return chain.invoke({"sql": sql, "schema_context": schema_context})


def optimize_query(sql: str, engine: Optional[Engine] = None) -> Dict[str, str]:
    """Analyze a SQL query and suggest optimizations."""
    schema_context = ""
    if engine:
        schema_context = f"\n\nDATABASE SCHEMA:\n{get_database_schema(engine)}"
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a SQL optimization expert. Analyze the query and provide:

1. EXPLANATION: What the query does (2-3 sentences)
2. ISSUES: Any performance issues or anti-patterns found
3. OPTIMIZED_SQL: A rewritten, optimized version (or "No optimization needed")
4. INDEX_SUGGESTIONS: Recommended indexes to improve performance

{schema_context}

Format your response exactly as:
EXPLANATION: <explanation>
ISSUES: <issues or "None">
OPTIMIZED_SQL: <optimized query or "No optimization needed">
INDEX_SUGGESTIONS: <suggestions or "None">"""),
        ("human", "{sql}")
    ])
    
    chain = prompt | _llm | StrOutputParser()
    
    response = chain.invoke({"sql": sql, "schema_context": schema_context})
    
    # Parse the response
    result = {
        "explanation": "",
        "issues": "",
        "optimized_sql": "",
        "index_suggestions": ""
    }
    
    current_section = None
    lines = response.split('\n')
    
    for line in lines:
        line = line.strip()
        if line.startswith('EXPLANATION:'):
            current_section = 'explanation'
            result['explanation'] = line[12:].strip()
        elif line.startswith('ISSUES:'):
            current_section = 'issues'
            result['issues'] = line[7:].strip()
        elif line.startswith('OPTIMIZED_SQL:'):
            current_section = 'optimized_sql'
            result['optimized_sql'] = line[14:].strip()
        elif line.startswith('INDEX_SUGGESTIONS:'):
            current_section = 'index_suggestions'
            result['index_suggestions'] = line[18:].strip()
        elif current_section and line:
            result[current_section] += '\n' + line
    
    return result


def generate_database_advice(user_query: str, engine: Engine) -> Dict[str, Any]:
    """Generate optimization advice for a database based on its schema."""
    try:
        db = SQLDatabase(engine)
        table_info = db.get_table_info()
        
        # Get index information
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        index_info = []
        for table in tables[:20]:
            try:
                indexes = inspector.get_indexes(table)
                if indexes:
                    index_info.append(f"Table {table}: {[idx['name'] for idx in indexes]}")
                else:
                    index_info.append(f"Table {table}: No indexes")
            except:
                pass
        
        index_summary = "\n".join(index_info) if index_info else "No index information available"
        
        # Get table statistics
        stats = get_database_stats(engine)
        stats_summary = "\n".join([f"{t['name']}: {t['row_count']} rows" for t in stats.get('tables', [])])
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a database optimization expert. Analyze the schema and provide specific, actionable recommendations.

DATABASE SCHEMA:
{table_info}

CURRENT INDEXES:
{index_summary}

TABLE STATISTICS:
{stats_summary}

Provide recommendations in these categories:
1. **Indexing**: Specific CREATE INDEX statements
2. **Schema Improvements**: Data type optimizations, constraints
3. **Query Performance**: Common query patterns to optimize
4. **Maintenance**: Regular maintenance tasks

Use markdown formatting with headers, bullet points, and SQL code blocks."""),
            ("human", "{question}")
        ])
        
        chain = prompt | _llm_creative | StrOutputParser()
        
        advice = chain.invoke({
            "table_info": table_info,
            "index_summary": index_summary,
            "stats_summary": stats_summary,
            "question": user_query
        })
        
        return {
            "type": "sql",
            "mode": "advice",
            "original_input": user_query,
            "tables": tables,
            "analysis": advice,
            "advice": advice,
            "success": True
        }
        
    except Exception as e:
        logger.error(f"Error generating database advice: {e}")
        return {
            "type": "sql",
            "mode": "advice",
            "original_input": user_query,
            "error": f"Could not generate advice: {str(e)}",
            "success": False
        }


# ---------------------------------------------------------------------------
# ERROR RECOVERY AND QUERY REFINEMENT
# ---------------------------------------------------------------------------

def refine_failed_query(original_query: str, error: str, engine: Engine) -> Optional[str]:
    """Attempt to fix a failed SQL query based on the error message."""
    schema = get_database_schema(engine)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a SQL debugging expert. The following query failed with an error.
Fix the query based on the error message and database schema.

DATABASE SCHEMA:
{schema}

RULES:
1. Return ONLY the fixed SQL query, nothing else.
2. No explanations, no markdown, no code blocks.
3. If you cannot fix it, return the original query."""),
        ("human", """Original query:
{query}

Error:
{error}

Fixed query:""")
    ])
    
    chain = prompt | _llm | StrOutputParser()
    
    try:
        fixed = chain.invoke({
            "schema": schema,
            "query": original_query,
            "error": error
        })
        
        is_valid, cleaned = validate_sql_response(fixed)
        if is_valid and cleaned.lower() != original_query.lower():
            return cleaned
    except Exception as e:
        logger.error(f"Query refinement failed: {e}")
    
    return None


# ---------------------------------------------------------------------------
# MAIN ENTRY POINTS
# ---------------------------------------------------------------------------

def handle_natural_language_query(user_query: str, engine: Engine) -> Dict[str, Any]:
    """
    Handle a natural language query with intelligent routing.
    """
    logger.info(f"Processing natural language query: {user_query[:100]}...")
    
    # Classify intent
    intents = classify_query_intent(user_query)
    logger.info(f"Detected intents: {intents}")
    
    # Check if user is asking for advice/recommendations
    if "advice" in intents:
        logger.info("Routing to advice handler...")
        return generate_database_advice(user_query, engine)
    
    # Check for schema exploration queries - handle directly
    if "schema_exploration" in intents:
        schema_result = generate_schema_exploration_query(user_query, engine)
        if schema_result["direct"] and schema_result["sql"]:
            logger.info("Using direct schema query...")
            return handle_direct_sql(schema_result["sql"], engine, analyze=False)
    
    # Generate SQL using LangChain
    try:
        generated_sql = generate_sql_with_langchain(user_query, engine)
    except Exception as e:
        logger.error(f"SQL generation failed: {e}")
        generated_sql = generate_sql_direct(user_query, engine)
    
    logger.info(f"Generated SQL: {generated_sql[:200]}...")
    
    # Validate the response is actually SQL
    is_valid, cleaned_sql = validate_sql_response(generated_sql)
    
    if not is_valid:
        logger.warning("LLM returned non-SQL response, treating as advice/analysis")
        return {
            "type": "sql",
            "mode": "advice",
            "original_input": user_query,
            "analysis": cleaned_sql,
            "advice": cleaned_sql,
            "tables": [],
            "success": True
        }
    
    # Execute the generated SQL
    exec_result = execute_sql(engine, cleaned_sql)
    
    result = {
        "type": "sql",
        "mode": "generation",
        "original_input": user_query,
        "generated_sql": cleaned_sql,
        "tables": extract_tables_from_sql(cleaned_sql),
        "intents": intents,
    }
    
    if exec_result["success"]:
        result["execution_result"] = exec_result.get("data")
        result["columns"] = exec_result.get("columns")
        result["row_count"] = exec_result.get("row_count", 0)
        result["analysis"] = f"Query executed successfully. Returned {exec_result.get('row_count', 0)} rows."
        
        if exec_result.get("sql_type") == "modification":
            result["analysis"] = exec_result.get("message", "Query executed successfully.")
            result["affected_rows"] = exec_result.get("affected_rows")
    else:
        # Try to refine the query
        error = exec_result.get("error", "Unknown error")
        refined = refine_failed_query(cleaned_sql, error, engine)
        
        if refined:
            logger.info(f"Retrying with refined query: {refined[:100]}...")
            retry_result = execute_sql(engine, refined)
            
            if retry_result["success"]:
                result["generated_sql"] = refined
                result["execution_result"] = retry_result.get("data")
                result["columns"] = retry_result.get("columns")
                result["row_count"] = retry_result.get("row_count", 0)
                result["analysis"] = f"Query refined and executed successfully. Returned {retry_result.get('row_count', 0)} rows."
                result["original_sql"] = cleaned_sql
                return result
        
        result["error"] = error
        result["analysis"] = f"Query execution failed: {error}"
    
    return result


def handle_direct_sql(sql: str, engine: Engine, analyze: bool = False) -> Dict[str, Any]:
    """Handle a direct SQL query with optional analysis."""
    logger.info(f"Executing direct SQL: {sql[:100]}...")
    
    exec_result = execute_sql(engine, sql)
    
    result = {
        "type": "sql",
        "mode": "execution",
        "original_input": sql,
        "generated_sql": sql,
        "tables": extract_tables_from_sql(sql),
    }
    
    if exec_result["success"]:
        result["execution_result"] = exec_result.get("data")
        result["columns"] = exec_result.get("columns")
        result["row_count"] = exec_result.get("row_count", 0)
        result["analysis"] = f"Query executed successfully. Returned {exec_result.get('row_count', 0)} rows."
        
        if exec_result.get("sql_type") == "modification":
            result["analysis"] = exec_result.get("message", "Query executed successfully.")
            result["affected_rows"] = exec_result.get("affected_rows")
        
        # Add optimization analysis for complex queries
        if analyze and len(sql) > 100:
            try:
                optimization = optimize_query(sql, engine)
                result["optimization"] = optimization
            except Exception as e:
                logger.warning(f"Could not generate optimization suggestions: {e}")
    else:
        result["error"] = exec_result.get("error")
        result["analysis"] = f"Query execution failed: {exec_result.get('error')}"
    
    return result


def handle_sql_without_engine(user_text: str) -> Dict[str, Any]:
    """Handle SQL when no database connection is provided."""
    if looks_like_sql(user_text):
        try:
            explanation = analyze_and_explain_query(user_text)
            optimization = optimize_query(user_text)
            
            return {
                "type": "sql",
                "mode": "analysis",
                "original_input": user_text,
                "generated_sql": user_text,
                "tables": extract_tables_from_sql(user_text),
                "analysis": explanation,
                "optimization": optimization,
                "error": "No database connection provided. Query was analyzed but not executed."
            }
        except Exception as e:
            return {
                "type": "sql",
                "mode": "analysis",
                "original_input": user_text,
                "generated_sql": user_text,
                "error": f"Could not analyze query: {str(e)}. Please connect to a database to execute queries."
            }
    else:
        return {
            "type": "sql",
            "mode": "generation",
            "original_input": user_text,
            "error": "Please connect to a database to generate and execute SQL queries from natural language."
        }


def handle_sql(user_text: str, engine: Optional[Engine] = None) -> Dict[str, Any]:
    """
    Main entry point for SQL processing.
    
    Handles:
    - Natural language questions -> SQL generation -> Execution
    - Direct SQL queries -> Execution with optional optimization
    - Schema exploration queries
    - Database optimization advice
    - Query analysis without execution (when no engine provided)
    """
    if not engine:
        return handle_sql_without_engine(user_text)
    
    if looks_like_sql(user_text):
        return handle_direct_sql(user_text, engine, analyze=True)
    else:
        return handle_natural_language_query(user_text, engine)


# ---------------------------------------------------------------------------
# UTILITY FUNCTIONS FOR VIEWS
# ---------------------------------------------------------------------------

def get_database_tables(engine: Engine) -> List[str]:
    """Get list of all tables in the database."""
    try:
        inspector = inspect(engine)
        return inspector.get_table_names()
    except Exception as e:
        logger.error(f"Error getting table list: {e}")
        return []


def get_table_info(engine: Engine, table_name: str) -> Dict[str, Any]:
    """Get detailed information about a specific table."""
    try:
        inspector = inspect(engine)
        columns = inspector.get_columns(table_name)
        pk = inspector.get_pk_constraint(table_name)
        fks = inspector.get_foreign_keys(table_name)
        indexes = inspector.get_indexes(table_name)
        
        samples = get_table_sample_data(engine, table_name, limit=5)
        
        with engine.connect() as conn:
            count_result = conn.execute(text(f'SELECT COUNT(*) FROM "{table_name}"'))
            row_count = count_result.scalar()
        
        return {
            "name": table_name,
            "columns": columns,
            "primary_key": pk,
            "foreign_keys": fks,
            "indexes": indexes,
            "sample_data": samples,
            "row_count": row_count
        }
    except Exception as e:
        logger.error(f"Error getting table info for {table_name}: {e}")
        return {"name": table_name, "error": str(e)}
