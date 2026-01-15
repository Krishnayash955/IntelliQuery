# IntelliQuery

A powerful SQL + MongoDB + CSV analysis assistant powered by LangChain and LLM.

## Architecture

This project uses:
- **Backend**: Django REST Framework API
- **Frontend**: React with TypeScript + Vite + Material-UI

## Features

✨ **Multi-Mode Processing**
- **SQL Mode**: Generate, analyze, and optimize SQL queries
- **MongoDB Mode**: Generate and analyze MongoDB queries  
- **CSV Mode**: Analyze uploaded CSV files with pandas and generate visualizations

🤖 **Intelligent Routing**
- Automatically classifies user requests as SQL, MongoDB, or CSV based on keywords
- Seamless switching between modes

📊 **Smart Analysis**
- Execute Python code for data analysis and visualization
- Support for multiple plots
- Virtual tables/collections for non-existent schemas

💬 **Natural Language Processing**
- Convert natural language to SQL or MongoDB queries
- Analyze and optimize existing queries
- Display schema information and samples

🎨 **Modern User Interface**
- React + Material-UI frontend
- File upload for CSV processing
- Syntax-highlighted code display
- Real-time results and visualizations

## Project Structure

```
IntelliQuery/
├── backend/                    # Django Backend
│   ├── manage.py
│   ├── requirements.txt
│   ├── intelliquery/           # Django project settings
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── wsgi.py
│   └── api/                    # REST API app
│       ├── views.py            # API endpoints
│       ├── urls.py
│       ├── services/           # Business logic
│       │   ├── config.py       # LLM configuration
│       │   ├── router.py       # Query routing
│       │   ├── sql_engine.py   # SQL generation/analysis
│       │   ├── csv_agent.py    # CSV analysis
│       │   └── mongo_agent.py  # MongoDB queries
│       └── utils/
│           └── db.py           # Database utilities
│
├── frontend-react/             # React Frontend
│   ├── package.json
│   ├── vite.config.ts
│   ├── src/
│   │   ├── main.tsx
│   │   ├── App.tsx
│   │   ├── components/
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
- MongoDB (optional, for MongoDB features)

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

The frontend will be available at `http://localhost:3000`

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health/` | GET | Health check |
| `/api/upload-csv/` | POST | Upload a CSV file |
| `/api/query/` | POST | Process a query (SQL/MongoDB/CSV) |

### Query Request Body

```json
{
  "query": "Your natural language query or SQL/MongoDB statement",
  "csv_data": [{"col1": "val1", ...}]
}
```

## Environment Variables

Create a `.env` file in the backend directory:

```env
DEBUG=True
DJANGO_SECRET_KEY=your-secret-key
MONGO_URI=mongodb://localhost:27017/
MONGO_DB_NAME=intelliquery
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
