# IntelliQuery - Quick Reference Guide

## 🚀 Quick Start

### Start Backend
```bash
cd backend
source ../venv/bin/activate
python manage.py runserver
```

### Start Frontend (Development)
```bash
cd frontend-react
npm run dev
```

### Build Frontend (Production)
```bash
cd frontend-react
npm run build
```

---

## 🔗 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/query/sql/` | POST | Execute SQL query or natural language |
| `/api/query/mongo/` | POST | Execute MongoDB query or natural language |
| `/api/connections/` | GET/POST | List/Create database connections |
| `/api/connections/<id>/` | GET/PUT/DELETE | Manage specific connection |
| `/api/connections/<id>/test/` | POST | Test connection |
| `/api/chat/sessions/` | GET/POST | List/Create chat sessions |
| `/api/chat/sessions/<id>/` | GET/DELETE | Get/Delete session |
| `/api/chat/sessions/<id>/messages/` | GET | Get session messages |

---

## 🔑 LangChain Key Concepts

### 1. Chain Pattern
```python
chain = prompt | llm | output_parser
result = chain.invoke({"input": "user query"})
```

### 2. Prompt Templates
```python
from langchain_core.prompts import ChatPromptTemplate

prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a SQL expert..."),
    ("human", "{question}")
])
```

### 3. SQLDatabase Utility
```python
from langchain_community.utilities import SQLDatabase

db = SQLDatabase(engine)
schema = db.get_table_info()  # Get formatted schema
```

---

## 📝 Query Types Supported

### Natural Language → SQL
- "Show all employees"
- "How many customers do we have?"
- "List top 5 products by sales"
- "Find orders from last month"
- "What is the average salary per department?"

### Schema Exploration
- "What tables are in the database?"
- "Show columns in the users table"
- "Describe the orders table"

### Optimization Requests
- "Recommend optimizations for this database"
- "How can I improve query performance?"
- "Suggest indexes for my tables"

### Direct SQL Execution
- Any valid SQL starting with SELECT, INSERT, UPDATE, DELETE, etc.

---

## 🏗️ Architecture Overview

```
Frontend (React + TypeScript)
         │
         ▼
Django REST API (Views)
         │
         ▼
LangChain Services
├── sql_engine.py    → SQL Generation & Execution
├── mongo_agent.py   → MongoDB Query Generation
└── config.py        → LLM Configuration
         │
         ▼
LLM Provider (OpenAI/Custom)
         │
         ▼
Database (PostgreSQL/MySQL/MongoDB)
```

---

## 🔧 Key Files

| File | Purpose |
|------|---------|
| `backend/api/services/config.py` | LLM configuration (get_llm) |
| `backend/api/services/sql_engine.py` | SQL query processing |
| `backend/api/services/mongo_agent.py` | MongoDB query processing |
| `backend/api/views/query_views.py` | API endpoints for queries |
| `frontend-react/src/pages/SQLQueryPage.tsx` | SQL query interface |
| `frontend-react/src/pages/MongoQueryPage.tsx` | MongoDB query interface |
| `frontend-react/src/components/ResultDisplay.tsx` | Query result rendering |

---

## 🎯 Intent Classification

| User Says | Detected Intent | Handler |
|-----------|-----------------|---------|
| "recommend", "optimize", "suggest" | `advice` | `generate_database_advice()` |
| "what tables", "show columns" | `schema_exploration` | `generate_sql_with_langchain()` |
| "count", "total", "how many" | `aggregation` | `generate_sql_with_langchain()` |
| "find", "search", "where" | `search` | `generate_sql_with_langchain()` |
| "insert", "update", "delete" | `modification` | `generate_sql_with_langchain()` |

---

## 🛠️ Troubleshooting

### Error: "Decimal is not JSON serializable"
**Solution:** Already handled by `convert_to_serializable()` in sql_engine.py

### Error: LLM returns text instead of SQL
**Solution:** Intent classification detects this and returns as "advice" mode

### Error: 404 on chat sessions
**Solution:** Ensure URLs use `<uuid:pk>` pattern, views use `lookup_field = 'pk'`

### Error: Rate limiting (429)
**Solution:** Retry logic with exponential backoff is implemented

---

## 📊 Response Format

### SQL Query Response
```json
{
  "type": "sql",
  "mode": "generation",
  "generated_sql": "SELECT * FROM users",
  "execution_result": [{"id": 1, "name": "John"}],
  "columns": ["id", "name"],
  "row_count": 1,
  "execution_time_ms": 45
}
```

### Advice Response
```json
{
  "type": "sql",
  "mode": "advice",
  "advice": "## Recommendations\n...",
  "tables": ["users", "orders"],
  "success": true
}
```

---

## 🔐 Environment Variables

```bash
# Required
OPENAI_API_KEY=your-api-key
DATABASE_URL=postgresql://user:pass@localhost/db

# Optional
OPENAI_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4
```

---

## 📚 Further Reading

- [LangChain Documentation](https://python.langchain.com/docs/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [Django REST Framework](https://www.django-rest-framework.org/)
- [React Documentation](https://react.dev/)
