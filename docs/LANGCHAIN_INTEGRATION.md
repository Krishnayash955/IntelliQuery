# LangChain Integration Documentation - IntelliQuery

## Table of Contents
1. [Overview](#overview)
2. [Architecture](#architecture)
3. [LangChain Components Used](#langchain-components-used)
4. [SQL Query Engine](#sql-query-engine)
5. [MongoDB Query Engine](#mongodb-query-engine)
6. [Prompt Engineering](#prompt-engineering)
7. [Query Classification & Intent Detection](#query-classification--intent-detection)
8. [Few-Shot Learning](#few-shot-learning)
9. [Error Handling & Recovery](#error-handling--recovery)
10. [API Flow](#api-flow)
11. [Configuration](#configuration)
12. [Examples](#examples)

---

## Overview

IntelliQuery uses **LangChain** to provide intelligent natural language to database query conversion. The system supports:

- **Natural Language → SQL** conversion for PostgreSQL/MySQL databases
- **Natural Language → MongoDB** aggregation pipeline generation
- **Query Optimization** recommendations using LLM analysis
- **Database Schema Exploration** via natural language
- **Intent Classification** to route queries appropriately

### Key Features
- Context-aware query generation using actual database schema
- Few-shot learning with curated examples for better accuracy
- Automatic query validation and error recovery
- Support for complex queries (JOINs, aggregations, subqueries)

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (React)                          │
│  SQLQueryPage.tsx / MongoQueryPage.tsx                          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Django REST API                               │
│  views/query_views.py (SQLQueryView, MongoQueryView)            │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                   LangChain Services Layer                       │
│  ┌──────────────────────┐    ┌──────────────────────┐          │
│  │   sql_engine.py      │    │   mongo_agent.py     │          │
│  │                      │    │                      │          │
│  │ • Query Classification│    │ • Collection Analysis│          │
│  │ • SQL Generation     │    │ • Pipeline Generation│          │
│  │ • Query Execution    │    │ • Query Execution    │          │
│  │ • Optimization       │    │ • Optimization       │          │
│  └──────────────────────┘    └──────────────────────┘          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    LLM Provider (OpenAI/LLM7)                    │
│  config.py → get_llm() → ChatOpenAI                             │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Database Layer                                │
│  PostgreSQL / MySQL / MongoDB                                    │
└─────────────────────────────────────────────────────────────────┘
```

---

## LangChain Components Used

### 1. **ChatOpenAI** (LLM Interface)
```python
from langchain_openai import ChatOpenAI

# Located in: backend/api/services/config.py
def get_llm(temperature: float = 0.0) -> ChatOpenAI:
    return ChatOpenAI(
        model=settings.LLM_MODEL,           # e.g., "gpt-4" or "gpt-3.5-turbo"
        temperature=temperature,             # 0.0 for deterministic SQL generation
        api_key=settings.OPENAI_API_KEY,
        base_url=settings.OPENAI_BASE_URL,  # Custom endpoint support
    )
```

**Why temperature=0.0?**
- SQL generation requires deterministic, consistent outputs
- Higher temperatures could produce syntactically incorrect SQL
- For creative tasks (explanations), we use temperature=0.3

### 2. **ChatPromptTemplate** (Prompt Engineering)
```python
from langchain_core.prompts import ChatPromptTemplate

prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a SQL expert..."),
    ("human", "{question}")
])
```

### 3. **FewShotChatMessagePromptTemplate** (Few-Shot Learning)
```python
from langchain_core.prompts import FewShotChatMessagePromptTemplate

# Provides examples to guide the LLM
few_shot_prompt = FewShotChatMessagePromptTemplate(
    example_prompt=example_prompt,
    examples=SQL_EXAMPLES,
)
```

### 4. **SQLDatabase** (Schema Extraction)
```python
from langchain_community.utilities import SQLDatabase

# Wraps SQLAlchemy engine to extract schema information
db = SQLDatabase(engine)
table_info = db.get_table_info()  # Returns formatted schema
```

### 5. **StrOutputParser** (Response Parsing)
```python
from langchain_core.output_parsers import StrOutputParser

# Creates a chain: prompt → LLM → string output
chain = prompt | _llm | StrOutputParser()
result = chain.invoke({"question": user_query})
```

---

## SQL Query Engine

### File: `backend/api/services/sql_engine.py`

### Key Functions

#### 1. `handle_sql(user_text, engine)` - Main Entry Point
```python
def handle_sql(user_text: str, engine: Optional[Engine] = None) -> Dict[str, Any]:
    """
    Main entry point for SQL processing.
    
    Routes to appropriate handler based on:
    1. Is it direct SQL? → Execute directly
    2. Is it an advice request? → Generate recommendations
    3. Is it natural language? → Generate SQL → Execute
    """
    if not engine:
        return handle_sql_without_engine(user_text)
    
    if looks_like_sql(user_text):
        return handle_direct_sql(user_text, engine, analyze=True)
    else:
        return handle_natural_language_query(user_text, engine)
```

#### 2. `classify_query_intent(text)` - Intent Detection
```python
INTENT_PATTERNS = {
    "advice": ["recommend", "optimize", "suggest", "improve"...],
    "schema_exploration": ["what tables", "list tables", "show columns"...],
    "aggregation": ["count", "sum", "average", "total", "how many"...],
    "comparison": ["compare", "difference", "top", "highest"...],
    "time_based": ["today", "last week", "between dates"...],
    "search": ["find", "search", "where", "filter"...],
    "relationship": ["related", "join", "belongs to"...],
    "modification": ["insert", "update", "delete"...]
}

def classify_query_intent(text: str) -> List[str]:
    """Classify user intent to optimize prompt selection."""
    text_lower = text.lower()
    intents = []
    for intent, keywords in INTENT_PATTERNS.items():
        if any(keyword in text_lower for keyword in keywords):
            intents.append(intent)
    return intents if intents else ["general"]
```

#### 3. `generate_sql_with_langchain(user_query, engine)` - Core Generation
```python
def generate_sql_with_langchain(user_query: str, engine: Engine) -> str:
    """
    Use LangChain SQLDatabase to generate SQL from natural language.
    """
    # Step 1: Get schema context from database
    db = SQLDatabase(engine)
    table_info = db.get_table_info()
    
    # Step 2: Create prompt with schema context
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a SQL expert. Given the database schema, 
        generate a valid SQL query.
        
        DATABASE SCHEMA:
        {table_info}
        
        RULES:
        1. Return ONLY the SQL query
        2. Use exact table/column names from schema
        3. Use PostgreSQL syntax
        """),
        ("human", "{question}")
    ])
    
    # Step 3: Create and invoke chain
    chain = prompt | _llm | StrOutputParser()
    sql = chain.invoke({"table_info": table_info, "question": user_query})
    
    # Step 4: Clean and return
    return sql.replace('```sql', '').replace('```', '').strip()
```

#### 4. `execute_sql(engine, sql)` - Safe Execution
```python
def execute_sql(engine: Engine, sql: str) -> Dict[str, Any]:
    """Execute SQL and return JSON-serializable results."""
    try:
        with engine.connect() as conn:
            result = conn.execute(text(sql))
            
            if first_word in ('select', 'show', 'with'):
                rows = result.fetchall()
                columns = list(result.keys())
                
                # Convert to serializable format (handles Decimal, datetime, etc.)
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
                    "row_count": len(data)
                }
    except Exception as e:
        return {"success": False, "error": str(e)}
```

#### 5. `optimize_query(sql, engine)` - Query Optimization
```python
def optimize_query(sql: str, engine: Optional[Engine] = None) -> Dict[str, str]:
    """
    Analyze SQL and suggest optimizations using LLM.
    """
    prompt = ChatPromptTemplate.from_messages([
        ("system", """Analyze the query and provide:
        1. EXPLANATION: What the query does
        2. ISSUES: Performance issues found
        3. OPTIMIZED_SQL: Improved version
        4. INDEX_SUGGESTIONS: Recommended indexes
        """),
        ("human", "{sql}")
    ])
    
    chain = prompt | _llm | StrOutputParser()
    response = chain.invoke({"sql": sql})
    
    # Parse structured response
    return {
        "explanation": extract_section(response, "EXPLANATION"),
        "issues": extract_section(response, "ISSUES"),
        "optimized_sql": extract_section(response, "OPTIMIZED_SQL"),
        "index_suggestions": extract_section(response, "INDEX_SUGGESTIONS")
    }
```

---

## MongoDB Query Engine

### File: `backend/api/services/mongo_agent.py`

### Key Functions

#### 1. `handle_mongo(user_query, mongo_client, db_name)` - Main Entry Point
```python
def handle_mongo(user_query: str, mongo_client, db_name: str) -> Dict[str, Any]:
    """
    Process MongoDB natural language queries.
    """
    # Get collection info for context
    db = mongo_client[db_name]
    collections = db.list_collection_names()
    
    # Sample documents for schema inference
    collection_schemas = {}
    for coll in collections[:10]:
        sample = db[coll].find_one()
        if sample:
            collection_schemas[coll] = list(sample.keys())
    
    # Generate MongoDB query
    generated_query = generate_mongo_query(user_query, collection_schemas)
    
    # Execute and return results
    return execute_mongo_query(db, generated_query)
```

#### 2. `generate_mongo_query(user_query, schemas)` - Query Generation
```python
def generate_mongo_query(user_query: str, schemas: Dict) -> str:
    """Generate MongoDB aggregation pipeline from natural language."""
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a MongoDB expert. Generate aggregation pipelines.
        
        COLLECTIONS AND FIELDS:
        {schemas}
        
        RULES:
        1. Return valid MongoDB aggregation pipeline JSON
        2. Use $match early to filter data
        3. Use proper field references with $
        """),
        ("human", "{question}")
    ])
    
    chain = prompt | _llm | StrOutputParser()
    return chain.invoke({"schemas": schemas, "question": user_query})
```

---

## Prompt Engineering

### System Prompt Structure

Our prompts follow a specific structure for optimal results:

```python
prompt = ChatPromptTemplate.from_messages([
    ("system", """
    ROLE: Define the AI's expertise
    
    CONTEXT: Provide database schema/collection info
    
    RULES: Strict guidelines for output format
    
    EXAMPLES: (via few-shot) Show input→output pairs
    """),
    ("human", "{user_question}")
])
```

### SQL Generation Prompt (Complete)
```python
SYSTEM_PROMPT = """You are an expert SQL query generator for PostgreSQL databases.

DATABASE SCHEMA:
{table_info}

CRITICAL RULES:
1. Return ONLY the SQL query - no explanations, no markdown, no code blocks.
2. Use exact table and column names from the schema.
3. Use PostgreSQL syntax (LIMIT not TOP, || for concatenation).
4. For date operations, use PostgreSQL functions (DATE_TRUNC, INTERVAL, CURRENT_DATE).
5. Always use proper JOINs when relating tables - check foreign keys.
6. Use table aliases for readability in complex queries.
7. Include ORDER BY for meaningful result ordering.
8. Use appropriate aggregate functions (COUNT, SUM, AVG, MIN, MAX).
9. For "how many" questions, always use COUNT(*).
10. For "list all" or "show all", use SELECT with appropriate columns.

COMMON PATTERNS:
- "all tables" → SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'
- "columns in X" → SELECT column_name, data_type FROM information_schema.columns WHERE table_name = 'X'
- "top N by Y" → SELECT ... ORDER BY Y DESC LIMIT N
"""
```

---

## Query Classification & Intent Detection

### How It Works

```
User Input: "recommend optimizations for this database"
                    │
                    ▼
           ┌───────────────────┐
           │ classify_query_   │
           │ intent()          │
           └───────────────────┘
                    │
                    ▼
         Detected: ["advice"]
                    │
                    ▼
    ┌─────────────────────────────┐
    │ is_advice_request() = True  │
    └─────────────────────────────┘
                    │
                    ▼
    ┌─────────────────────────────┐
    │ generate_database_advice()  │
    │ (Returns recommendations,   │
    │  not SQL to execute)        │
    └─────────────────────────────┘
```

### Intent → Handler Mapping

| Intent | Handler Function | Output Type |
|--------|-----------------|-------------|
| `advice` | `generate_database_advice()` | Markdown recommendations |
| `schema_exploration` | `generate_sql_with_langchain()` | SQL for information_schema |
| `aggregation` | `generate_sql_with_langchain()` | SQL with GROUP BY |
| `search` | `generate_sql_with_langchain()` | SQL with WHERE |
| `modification` | `generate_sql_with_langchain()` | INSERT/UPDATE/DELETE |

---

## Few-Shot Learning

### Purpose
Few-shot learning provides the LLM with examples of correct input→output pairs, significantly improving accuracy.

### Implementation
```python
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
        "output": """SELECT product_name, SUM(quantity) as total_sales 
                     FROM order_items oi 
                     JOIN products p ON oi.product_id = p.id 
                     GROUP BY product_name 
                     ORDER BY total_sales DESC LIMIT 5"""
    },
    {
        "input": "Find employees in the Sales department",
        "output": """SELECT e.* FROM employees e 
                     JOIN departments d ON e.department_id = d.id 
                     WHERE d.name = 'Sales'"""
    },
    {
        "input": "What is the average salary by department?",
        "output": """SELECT d.name as department, AVG(e.salary) as avg_salary 
                     FROM employees e 
                     JOIN departments d ON e.department_id = d.id 
                     GROUP BY d.name 
                     ORDER BY avg_salary DESC"""
    },
    {
        "input": "What tables are in the database?",
        "output": """SELECT table_name FROM information_schema.tables 
                     WHERE table_schema = 'public' ORDER BY table_name"""
    }
]
```

### How Few-Shot is Applied
```python
from langchain_core.prompts import FewShotChatMessagePromptTemplate

example_prompt = ChatPromptTemplate.from_messages([
    ("human", "{input}"),
    ("ai", "{output}")
])

few_shot_prompt = FewShotChatMessagePromptTemplate(
    example_prompt=example_prompt,
    examples=SQL_EXAMPLES,
)

final_prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    few_shot_prompt,  # Injects all examples here
    ("human", "{question}")
])
```

---

## Error Handling & Recovery

### SQL Validation
```python
def validate_sql_response(response: str) -> Tuple[bool, str]:
    """
    Validate if LLM response is actually SQL.
    Returns (is_valid, cleaned_sql_or_error)
    """
    # Remove markdown code blocks
    if '```sql' in response:
        match = re.search(r'```sql\s*(.*?)\s*```', response, re.DOTALL)
        if match:
            response = match.group(1).strip()
    
    # Check for SQL keywords
    first_word = response.split()[0].lower()
    if first_word not in SQL_START_KEYWORDS:
        return False, "Not a valid SQL query"
    
    return True, response
```

### Execution Error Recovery
```python
def handle_natural_language_query(user_query: str, engine: Engine) -> Dict:
    try:
        generated_sql = generate_sql_with_langchain(user_query, engine)
    except Exception as e:
        # Fallback to simpler generation method
        generated_sql = generate_sql_direct(user_query, engine)
    
    # Validate before execution
    is_valid, cleaned_sql = validate_sql_response(generated_sql)
    
    if not is_valid:
        # LLM returned natural language instead of SQL
        # Return as advice/analysis instead
        return {
            "type": "sql",
            "mode": "advice",
            "advice": cleaned_sql,
            "success": True
        }
    
    # Execute validated SQL
    return execute_sql(engine, cleaned_sql)
```

### Type Conversion for JSON Serialization
```python
def convert_to_serializable(value: Any) -> Any:
    """Convert database values to JSON-serializable types."""
    from decimal import Decimal
    from datetime import date, datetime
    
    if isinstance(value, Decimal):
        return float(value)
    elif isinstance(value, (datetime, date)):
        return value.isoformat()
    elif isinstance(value, bytes):
        return value.decode('utf-8', errors='replace')
    return value
```

---

## API Flow

### Complete Request Flow

```
1. User types: "Find total revenue per city"
   
2. Frontend (SQLQueryPage.tsx):
   POST /api/query/sql/
   {
     "query": "Find total revenue per city",
     "connection_id": "uuid-of-connection"
   }

3. Backend (query_views.py):
   - Authenticate user
   - Get database connection
   - Create SQLAlchemy engine
   - Call handle_sql(query, engine)

4. SQL Engine (sql_engine.py):
   a) classify_query_intent() → ["aggregation"]
   b) is_advice_request() → False
   c) looks_like_sql() → False
   d) generate_sql_with_langchain():
      - Get schema via SQLDatabase
      - Create prompt with schema context
      - Invoke LLM chain
      - Clean response
      → "SELECT city, SUM(amount) as revenue FROM orders GROUP BY city"
   e) validate_sql_response() → True
   f) execute_sql():
      - Execute query
      - Convert results to JSON
      - Return data

5. Response to Frontend:
   {
     "type": "sql",
     "mode": "generation",
     "generated_sql": "SELECT city, SUM(amount)...",
     "execution_result": [
       {"city": "New York", "revenue": 125000.50},
       {"city": "Los Angeles", "revenue": 98000.25}
     ],
     "columns": ["city", "revenue"],
     "row_count": 2,
     "execution_time_ms": 245
   }

6. Frontend renders:
   - Generated SQL with syntax highlighting
   - Results in a data table
   - Optimization suggestions (if available)
```

---

## Configuration

### Environment Variables
```bash
# .env file
OPENAI_API_KEY=your-api-key
OPENAI_BASE_URL=https://api.openai.com/v1  # Or custom endpoint
LLM_MODEL=gpt-4  # or gpt-3.5-turbo
```

### Django Settings
```python
# backend/intelliquery/settings.py
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
OPENAI_BASE_URL = os.getenv('OPENAI_BASE_URL', 'https://api.openai.com/v1')
LLM_MODEL = os.getenv('LLM_MODEL', 'gpt-3.5-turbo')
```

### LLM Configuration
```python
# backend/api/services/config.py
from langchain_openai import ChatOpenAI
from django.conf import settings

def get_llm(temperature: float = 0.0) -> ChatOpenAI:
    """
    Get configured LLM instance.
    
    Args:
        temperature: 0.0 for deterministic (SQL), 0.3 for creative (explanations)
    """
    return ChatOpenAI(
        model=settings.LLM_MODEL,
        temperature=temperature,
        api_key=settings.OPENAI_API_KEY,
        base_url=settings.OPENAI_BASE_URL,
    )
```

---

## Examples

### Example 1: Simple Query
**Input:** "Show all employees"

**LangChain Processing:**
```python
# Schema context provided to LLM:
"""
Table: employees
  Columns: id (INTEGER) PK, name (VARCHAR), department_id (INTEGER), salary (DECIMAL)
  Foreign Keys: department_id -> departments(id)
"""

# Generated SQL:
"SELECT * FROM employees"

# Execution Result:
[
  {"id": 1, "name": "John Doe", "department_id": 1, "salary": 75000.00},
  {"id": 2, "name": "Jane Smith", "department_id": 2, "salary": 82000.00}
]
```

### Example 2: Complex Aggregation
**Input:** "What is the average salary per department, show only departments with more than 5 employees"

**Generated SQL:**
```sql
SELECT 
    d.name as department,
    AVG(e.salary) as avg_salary,
    COUNT(e.id) as employee_count
FROM employees e
JOIN departments d ON e.department_id = d.id
GROUP BY d.name
HAVING COUNT(e.id) > 5
ORDER BY avg_salary DESC
```

### Example 3: Schema Exploration
**Input:** "What tables are in this database?"

**Generated SQL:**
```sql
SELECT table_name 
FROM information_schema.tables 
WHERE table_schema = 'public' 
ORDER BY table_name
```

### Example 4: Optimization Request
**Input:** "Recommend optimizations for this database"

**Response (Mode: advice):**
```markdown
## Database Optimization Recommendations

### 1. Indexing Suggestions
Based on your schema analysis:

```sql
CREATE INDEX idx_orders_customer_id ON orders(customer_id);
CREATE INDEX idx_orders_created_at ON orders(created_at);
CREATE INDEX idx_products_category_id ON products(category_id);
```

### 2. Query Performance
- Consider adding composite indexes for frequently joined columns
- Use EXPLAIN ANALYZE to identify slow queries

### 3. Schema Improvements
- Add NOT NULL constraints where appropriate
- Consider partitioning large tables by date
```

### Example 5: MongoDB Query
**Input:** "Find all orders over $100 from last month"

**Generated Pipeline:**
```javascript
db.orders.aggregate([
  {
    $match: {
      amount: { $gt: 100 },
      createdAt: {
        $gte: new Date(new Date().setMonth(new Date().getMonth() - 1))
      }
    }
  },
  {
    $project: {
      orderId: 1,
      amount: 1,
      customer: 1,
      createdAt: 1
    }
  }
])
```

---

## Troubleshooting

### Common Issues

| Issue | Cause | Solution |
|-------|-------|----------|
| "Object of type Decimal is not JSON serializable" | PostgreSQL Decimal types | `convert_to_serializable()` function |
| LLM returns natural language instead of SQL | Ambiguous query | Intent classification routes to advice mode |
| Wrong table names in generated SQL | Schema not loaded | Verify `SQLDatabase.get_table_info()` returns correct schema |
| Slow query generation | Large schema | Limit tables with `max_tables` parameter |
| Rate limiting (429 errors) | Too many API calls | Implement retry logic with exponential backoff |

### Debug Logging
```python
import logging
logger = logging.getLogger(__name__)

# In sql_engine.py
logger.info(f"Generated SQL: {generated_sql}")
logger.info(f"Query intent: {classify_query_intent(user_query)}")
```

---

## Summary

IntelliQuery's LangChain integration provides:

1. **Intelligent Query Generation** - Natural language to SQL/MongoDB with schema awareness
2. **Intent Classification** - Routes queries to appropriate handlers
3. **Few-Shot Learning** - Improves accuracy with curated examples
4. **Error Recovery** - Graceful handling of edge cases
5. **Query Optimization** - LLM-powered performance recommendations

The architecture separates concerns cleanly:
- **config.py** - LLM configuration
- **sql_engine.py** - SQL query processing
- **mongo_agent.py** - MongoDB query processing
- **query_views.py** - API endpoints

This enables maintainable, extensible, and testable code for natural language database interactions.
