# IntelliQuery

A powerful SQL + MongoDB + CSV analysis assistant powered by **LangChain** and LLM with user authentication and multi-database support.

## 📚 Documentation

- **[LangChain Integration Guide](docs/LANGCHAIN_INTEGRATION.md)** - Detailed documentation on LangChain usage
- **[Quick Reference](docs/QUICK_REFERENCE.md)** - Quick reference for common tasks

## Architecture

This project uses:
- **Backend**: Django REST Framework API with JWT Authentication
- **Frontend**: React with TypeScript + Vite + Material-UI
- **Database**: PostgreSQL (main app database)
- **User Databases**: PostgreSQL, MySQL, MongoDB (user-connected)
- **LLM Integration**: LangChain with OpenAI/Custom LLM providers

## Features

✨ **Multi-Mode Processing**
- **SQL Mode**: Generate, analyze, and optimize SQL queries
- **MongoDB Mode**: Generate and analyze MongoDB queries  
- **CSV Mode**: Analyze uploaded CSV files with pandas and generate visualizations

🔐 **User Authentication**
- JWT-based authentication
- User registration and login
- Login history tracking
- Password change functionality

🗄️ **Database Connection Management**
- Connect to PostgreSQL, MySQL, or MongoDB databases
- Test connections before saving
- Multiple connections per user
- Schema discovery and exploration

💬 **Chat History**
- Persistent chat sessions
- Message history per session
- Session management (create, rename, delete)

📊 **Smart Analysis**
- Execute Python code for data analysis and visualization
- Support for multiple plots
- Virtual tables/collections for non-existent schemas

🤖 **LangChain-Powered Intelligence**
- Natural language to SQL/MongoDB query conversion
- Schema-aware query generation using SQLDatabase utility
- Few-shot learning with curated examples
- Query intent classification (advice, aggregation, search, etc.)
- Automatic query optimization recommendations

📝 **Robust Logging**
- Separate log files for different concerns (app, error, queries, auth, database, llm)
- Query tracking and performance monitoring

🎨 **Modern User Interface**
- React + Material-UI frontend
- Separate pages for SQL and MongoDB queries
- Chat history sidebar
- File upload for CSV processing
- Syntax-highlighted code display

## Project Structure

```
IntelliQuery/
├── backend/                    # Django Backend
│   ├── manage.py
│   ├── requirements.txt
│   ├── logs/                   # Log files directory
│   ├── intelliquery/           # Django project settings
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── wsgi.py
│   └── api/                    # REST API app
│       ├── models.py           # Database models
│       ├── serializers.py      # DRF serializers
│       ├── urls.py             # API routes
│       ├── logging_config.py   # Logging setup
│       ├── views/              # API views
│       │   ├── auth_views.py   # Authentication
│       │   ├── db_views.py     # Database connections
│       │   ├── chat_views.py   # Chat sessions
│       │   └── query_views.py  # Query processing
│       ├── services/           # Business logic
│       │   ├── router.py       # Query routing
│       │   ├── sql_engine.py   # SQL processing
│       │   ├── mongo_agent.py  # MongoDB processing
│       │   ├── csv_agent.py    # CSV analysis
│       │   └── dynamic_db.py   # Dynamic DB connections
│       └── utils/
│           └── db.py           # Database utilities
│
├── frontend-react/             # React Frontend
│   ├── package.json
│   ├── vite.config.ts
│   ├── src/
│   │   ├── main.tsx
│   │   ├── App.tsx
│   │   ├── contexts/
│   │   │   └── AuthContext.tsx
│   │   ├── pages/
│   │   │   ├── Login.tsx
│   │   │   ├── Register.tsx
│   │   │   ├── SQLQueryPage.tsx
│   │   │   ├── MongoQueryPage.tsx
│   │   │   └── ConnectionsPage.tsx
│   │   ├── components/
│   │   │   ├── ChatSidebar.tsx
│   │   │   ├── FileUpload.tsx
│   │   │   └── ResultDisplay.tsx
│   │   └── services/
│   │       └── api.ts
│   └── index.html
│
├── frontend/                   # (Legacy) Streamlit frontend
├── agents/                     # (Legacy) Agent modules
└── utils/                      # (Legacy) Utilities
```

## Installation

### Prerequisites
- Python 3.10+
- Node.js 18+
- PostgreSQL 14+
- MongoDB (optional, for MongoDB features)

### Database Setup

1. Create PostgreSQL database:
```bash
sudo -u postgres psql
CREATE DATABASE intelliquery;
CREATE USER postgres WITH PASSWORD 'postgres';
GRANT ALL PRIVILEGES ON DATABASE intelliquery TO postgres;
\q
```

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Create superuser (optional)
python manage.py createsuperuser

# Start the development server
python manage.py runserver
```

The backend API will be available at `http://localhost:8000/api/`

### Frontend Setup

```bash
cd frontend-react

# Install dependencies
npm install

# Start the development server
npm run dev
```

The frontend will be available at `http://localhost:5173`

## API Endpoints

### Authentication
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/auth/register/` | POST | Register new user |
| `/api/auth/login/` | POST | Login and get JWT tokens |
| `/api/auth/logout/` | POST | Logout and blacklist token |
| `/api/auth/token/refresh/` | POST | Refresh access token |
| `/api/auth/profile/` | GET/PATCH | Get or update user profile |
| `/api/auth/change-password/` | POST | Change password |
| `/api/auth/login-history/` | GET | Get login history |

### Database Connections
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/connections/` | GET/POST | List or create connections |
| `/api/connections/<id>/` | GET/PATCH/DELETE | Manage specific connection |
| `/api/connections/test/` | POST | Test connection settings |

### Chat Sessions
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/chat/sessions/` | GET/POST | List or create chat sessions |
| `/api/chat/sessions/<id>/` | GET/PATCH/DELETE | Manage specific session |
| `/api/chat/sessions/<id>/messages/` | GET | Get session messages |
| `/api/chat/sessions/<id>/clear/` | DELETE | Clear session messages |

### Query Processing
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health/` | GET | Health check |
| `/api/query/sql/` | POST | Process SQL query |
| `/api/query/mongo/` | POST | Process MongoDB query |
| `/api/query/csv/upload/` | POST | Upload CSV file |
| `/api/query/csv/analyze/` | POST | Analyze CSV data |
| `/api/query/history/` | GET | Get query history |

### Example Query Request

```json
{
  "query": "Get all customers who made a purchase in the last month",
  "session_id": 1,
  "connection_id": 2
}
```

## Environment Variables

Create a `.env` file in the backend directory:

```env
DEBUG=True
DJANGO_SECRET_KEY=your-secret-key

# PostgreSQL (Main App Database)
DB_NAME=intelliquery
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5432

# MongoDB (Optional)
MONGO_URI=mongodb://localhost:27017/
MONGO_DB_NAME=intelliquery

# LLM API
OPENAI_API_KEY=your-api-key
OPENAI_API_BASE=https://api.llm7.io/v1
```

## How It Works

### Request Routing

The `Router` classifies requests based on keywords:

- **CSV Mode**: `csv`, `dataframe`, `plot`, `chart`, `graph`, `visualize`, `histogram`, `scatter`, etc.
- **MongoDB Mode**: `mongo`, `mongodb`, `document`, `collection`, `aggregate`, `$match`, `$group`, etc.
- **SQL Mode**: Everything else (SQL queries, analysis requests)

### SQL Processing

1. Detect tables mentioned in the query
2. Fetch relevant table schemas and samples
3. Use LLM to generate SQL based on the request
4. Return generated SQL and table information

### MongoDB Processing

1. Extract collection names from the query
2. Infer schema from existing collections or create virtual collections
3. Use LLM to generate or analyze MongoDB queries
4. Return generated query and analysis

### CSV Processing

1. Receive user request and pandas DataFrame
2. Use LLM to generate Python code for analysis
3. Execute the generated code with matplotlib for plots
4. Return analysis results and generated code

## Running with Docker (Optional)

### MongoDB

```bash
docker run -d -p 27017:27017 --name mongo mongo:latest
```

## Development

### Building for Production

**Backend:**
```bash
cd backend
python manage.py collectstatic
gunicorn intelliquery.wsgi:application
```

**Frontend:**
```bash
cd frontend-react
npm run build
```

## Legacy Streamlit Frontend

The original Streamlit frontend is still available in the `frontend/` directory:

```bash
streamlit run frontend/app.py
```

## License

MIT

---

**Built with ❤️ using Django + React + LangChain**
