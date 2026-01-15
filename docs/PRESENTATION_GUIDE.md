# IntelliQuery - Presentation Guide

## 🎯 Project Overview (30 seconds)

**IntelliQuery** is an intelligent database query assistant that converts **natural language** into executable database queries using **LangChain** and Large Language Models (LLMs).

### Key Value Proposition
> "Ask questions in plain English, get database results instantly"

---

## 🏗️ Technology Stack (1 minute)

### Backend
| Technology | Purpose |
|------------|---------|
| **Django REST Framework** | API backend |
| **LangChain** | LLM orchestration |
| **SQLAlchemy** | Database abstraction |
| **PostgreSQL** | Primary database |

### Frontend
| Technology | Purpose |
|------------|---------|
| **React 18** | UI framework |
| **TypeScript** | Type safety |
| **Material-UI** | Component library |
| **Vite** | Build tool |

### AI/ML
| Technology | Purpose |
|------------|---------|
| **LangChain** | LLM integration |
| **OpenAI GPT** | Query generation |
| **Few-Shot Learning** | Improved accuracy |

---

## 🔑 LangChain Integration Points (3 minutes)

### 1. Schema-Aware Query Generation
```python
from langchain_community.utilities import SQLDatabase

# LangChain's SQLDatabase extracts schema automatically
db = SQLDatabase(engine)
schema = db.get_table_info()
# Returns: "Table: users, Columns: id, name, email..."
```

### 2. Prompt Engineering with Templates
```python
from langchain_core.prompts import ChatPromptTemplate

prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a SQL expert. Schema: {schema}"),
    ("human", "{question}")
])
```

### 3. Chain Pattern (LCEL - LangChain Expression Language)
```python
# Simple, composable chain
chain = prompt | llm | output_parser
result = chain.invoke({"question": "Show all users"})
# Output: "SELECT * FROM users"
```

### 4. Few-Shot Learning
```python
examples = [
    {"input": "How many users?", "output": "SELECT COUNT(*) FROM users"},
    {"input": "Top 5 orders", "output": "SELECT * FROM orders ORDER BY total DESC LIMIT 5"}
]
# Provides examples to guide the LLM
```

---

## 🔄 Request Flow Demo (2 minutes)

```
User: "Find total revenue per city"
         │
         ▼
┌─────────────────────────────────┐
│ 1. Intent Classification        │
│    → "aggregation" detected     │
└─────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│ 2. Schema Extraction            │
│    → SQLDatabase.get_table_info │
│    → Tables: orders, cities...  │
└─────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│ 3. Prompt Construction          │
│    → System: "SQL expert..."    │
│    → Schema: "Table orders..."  │
│    → Question: "Find total..."  │
└─────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│ 4. LLM Generation               │
│    → OpenAI API call            │
│    → Returns SQL query          │
└─────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│ 5. SQL Execution                │
│    → SQLAlchemy execute         │
│    → Return JSON results        │
└─────────────────────────────────┘
         │
         ▼
User sees: Table with city, revenue columns
```

---

## 💡 Key Features to Demonstrate (5 minutes)

### Demo 1: Natural Language to SQL
**Input:** "Show all employees in the Sales department"
**Output:** 
```sql
SELECT e.* FROM employees e
JOIN departments d ON e.department_id = d.id
WHERE d.name = 'Sales'
```

### Demo 2: Schema Exploration
**Input:** "What tables are in this database?"
**Output:** List of all tables with their columns

### Demo 3: Complex Aggregations
**Input:** "Find average salary per department, only show departments with more than 5 employees"
**Output:**
```sql
SELECT d.name, AVG(e.salary) as avg_salary, COUNT(*) as emp_count
FROM employees e
JOIN departments d ON e.department_id = d.id
GROUP BY d.name
HAVING COUNT(*) > 5
```

### Demo 4: Database Optimization Advice
**Input:** "Recommend optimizations for this database"
**Output:** Markdown-formatted recommendations with index suggestions

---

## 🎨 UI Features to Show

1. **Chat Interface** - Persistent conversation history
2. **SQL Syntax Highlighting** - Generated queries are highlighted
3. **Result Tables** - Query results displayed in clean tables
4. **Markdown Rendering** - Advice shown with proper formatting
5. **Multiple Connections** - Switch between databases
6. **Real-time Feedback** - Loading states and error handling

---

## 🔧 Technical Highlights

### Why LangChain?
1. **Abstraction** - Swap LLM providers easily
2. **Utilities** - SQLDatabase, document loaders, etc.
3. **Composability** - Chain components together
4. **Community** - Large ecosystem of tools

### Our Innovations
1. **Intent Classification** - Route queries appropriately
2. **Validation Layer** - Ensure LLM returns valid SQL
3. **Error Recovery** - Graceful fallbacks
4. **Type Conversion** - Handle Decimal, DateTime, etc.

---

## 📊 Architecture Diagram

```
┌──────────────────────────────────────────────────────────────┐
│                    PRESENTATION LAYER                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │ SQLQueryPage│  │MongoQueryPage│  │ ConnectionsPage     │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└──────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌──────────────────────────────────────────────────────────────┐
│                      API LAYER                                │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │ SQLQueryView│  │MongoQueryView│  │ ConnectionsView     │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└──────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌──────────────────────────────────────────────────────────────┐
│                   LANGCHAIN LAYER                             │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │ sql_engine.py                                            │ │
│  │ ├── classify_query_intent()  → Intent detection         │ │
│  │ ├── generate_sql_with_langchain() → SQL generation      │ │
│  │ ├── execute_sql()            → Query execution          │ │
│  │ └── optimize_query()         → Optimization advice      │ │
│  └─────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌──────────────────────────────────────────────────────────────┐
│                    LLM LAYER                                  │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │ ChatOpenAI (LangChain)                                   │ │
│  │ ├── temperature=0.0 for SQL (deterministic)             │ │
│  │ └── temperature=0.3 for advice (creative)               │ │
│  └─────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌──────────────────────────────────────────────────────────────┐
│                  DATABASE LAYER                               │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │ PostgreSQL  │  │   MySQL     │  │     MongoDB         │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└──────────────────────────────────────────────────────────────┘
```

---

## ❓ Potential Q&A

### Q: Why use LangChain instead of direct OpenAI API?
**A:** LangChain provides:
- Schema extraction utilities (SQLDatabase)
- Prompt templating
- Easy LLM provider switching
- Built-in retry logic and error handling

### Q: How do you handle SQL injection?
**A:** 
- Generated SQL is validated before execution
- Parameterized queries for user inputs
- Schema-based validation

### Q: What if the LLM generates invalid SQL?
**A:**
- Validation layer checks SQL syntax
- Falls back to simpler generation method
- Returns error message to user with suggestion

### Q: How do you ensure accuracy?
**A:**
- Few-shot learning with curated examples
- Schema context in every prompt
- Intent classification for appropriate handling

---

## 🎬 Demo Script (5 minutes)

1. **Login** (30s) - Show authentication
2. **Add Connection** (30s) - Connect to a database
3. **Simple Query** (1m) - "Show all tables"
4. **Complex Query** (1m) - "Find top 5 customers by revenue"
5. **Optimization** (1m) - "Recommend database optimizations"
6. **Show Results** (1m) - Highlight table display and SQL formatting

---

## 📝 Summary Slide

### IntelliQuery: Natural Language → Database Queries

✅ **LangChain-Powered** - Industry-standard LLM orchestration
✅ **Schema-Aware** - Extracts database structure automatically  
✅ **Multi-Database** - PostgreSQL, MySQL, MongoDB support
✅ **Smart Routing** - Intent classification for appropriate handling
✅ **Production-Ready** - Error handling, logging, authentication

**Technologies:** Django • React • LangChain • TypeScript • PostgreSQL

---

Good luck with your presentation! 🎉
