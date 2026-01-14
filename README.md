# Querypls LangChain – SQL + CSV Assistant

An intelligent query processing system powered by **LangChain** and **LLM7.io** that automatically routes user requests to either SQL generation/analysis or CSV data analysis. Backed by a modern web UI built with **Streamlit**.

## Features

✨ **Dual-Mode Processing**
- **SQL Mode**: Generate, execute, and analyze SQL queries on your database
- **CSV Mode**: Analyze uploaded CSV files with pandas and generate visualizations with matplotlib

🤖 **Intelligent Routing**
- Automatically classifies user requests as SQL or CSV based on keywords
- Seamless switching between modes

📊 **Smart CSV Analysis**
- Execute Python code for data analysis and visualization
- Support for multiple plots (fig1, fig2, fig3, etc.)
- Returns both analysis results and generated code

💬 **Natural Language Processing**
- Convert natural language queries to SQL
- Analyze database schemas automatically
- Display table information and samples

🎨 **User-Friendly Interface**
- Clean Streamlit web UI
- File upload for CSV processing
- Code display for transparency and debugging
- Real-time results and visualizations

## Project Structure

```
querypls-langchain/
├── main.py                 # Core processing logic (router + agents)
├── config.py              # LLM configuration and API setup
├── router.py              # Request routing logic
├── requirements.txt       # Project dependencies
├── agents/
│   ├── csv_agent.py      # CSV analysis with pandas/matplotlib
│   └── sql_engine.py     # SQL generation and database interaction
├── frontend/
│   └── app.py            # Streamlit web interface
└── utils/
    └── db.py             # Database initialization and utilities
```

## Installation

### Prerequisites
- Python 3.8 or higher
- API key from llm7.io (OpenAI-compatible)

### Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd querypls-langchain
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure API credentials**
   
   Set environment variables for your llm7.io API credentials:
   
   **On Windows (PowerShell):**
   ```powershell
   $env:OPENAI_API_KEY = "your-api-key-here"
   $env:OPENAI_API_BASE = "https://api.llm7.io/v1"
   ```
   
   **On macOS/Linux (Bash):**
   ```bash
   export OPENAI_API_KEY="your-api-key-here"
   export OPENAI_API_BASE="https://api.llm7.io/v1"
   ```
   
   Or add to your system's permanent environment variables.

## Usage

### Running the Application

Start the Streamlit web interface:
```bash
streamlit run frontend/app.py
```

The app will open at `http://localhost:8501`

### Using the Interface

1. **Upload CSV (Optional)**
   - Click "Upload a CSV file" to process CSV data
   - Preview the data in the expandable section

2. **Ask Your Question**
   - Enter a natural language query, SQL, or CSV analysis request
   - Examples:
     - SQL: "Write a SQL query that selects all customers who made a purchase in the last month"
     - CSV: "Create a scatter plot of price vs quantity"
     - CSV: "Show me the distribution of values"

3. **View Results**
   - SQL Mode: See detected tables, schemas, and generated SQL
   - CSV Mode: View analysis results and generated visualizations

## How It Works

### Request Routing

The `Router` classifies requests based on keywords:

**CSV Mode Keywords**: `csv`, `dataframe`, `plot`, `chart`, `graph`, `visualize`, `histogram`, `scatter`, etc.

**SQL Mode Keywords**: Everything else (SQL queries, analysis requests)

### SQL Processing

1. Detect tables mentioned in the query
2. Fetch relevant table schemas and samples
3. Use LLM to generate SQL based on the request
4. Return generated SQL and table information

### CSV Processing

1. Receive user request and pandas DataFrame
2. Use LLM to generate Python code for analysis
3. Execute the generated code with matplotlib for plots
4. Return analysis results and generated code

## Configuration

### Supported Models

Default: `deepseek-chat`

Modify in `config.py`:
```python
llm = get_llm(model="model-name", temperature=0.1)
```

### Temperature Setting

- `0.1` (default): More deterministic, consistent results
- `0.5`: Balanced creativity and consistency
- `1.0`: More creative and varied responses

## Dependencies

- **langchain** / **langchain-core** / **langchain-openai** - LLM orchestration
- **pandas** - Data manipulation and analysis
- **sqlalchemy** - Database interaction
- **streamlit** - Web UI framework
- **matplotlib** - Visualization
- **seaborn** - Statistical visualization
- **numpy** - Numerical computing

## Development

### Adding a New Agent

1. Create a new file in `agents/` directory
2. Implement your agent logic with LangChain components
3. Import and integrate in `main.py`'s `process()` function

### Customizing the Router

Modify `router.py` to add new keywords or classification logic:
```python
if any(keyword in msg for keyword in your_keywords):
    return "YOUR_MODE"
```

## Troubleshooting

### "API Key not found"
- Ensure `OPENAI_API_KEY` is set in `config.py` or environment variables
- Verify your llm7.io credentials are correct

### CSV upload fails
- Check that the CSV file is properly formatted
- Ensure pandas can read the file (UTF-8 encoding recommended)

### Generated SQL not executing
- Check database connection in `agents/sql_engine.py`
- Verify table names in your database schema

### Plots not displaying
- Ensure matplotlib is installed correctly
- Generated code must store plots in `fig1`, `fig2`, etc. variables

## Security Notes

⚠️ **WARNING**: API keys are visible in `config.py`. For production use:

1. Use environment variables instead
2. Never commit API keys to version control
3. Use `.gitignore` to exclude sensitive files
4. Consider using a secrets management tool

## Future Enhancements

- [ ] Multi-turn conversation history
- [ ] Support for more database types
- [ ] Advanced visualization options
- [ ] Query caching and optimization
- [ ] User authentication and session management
- [ ] Support for additional LLM providers

## License

Specify your license here (e.g., MIT, Apache 2.0, etc.)

## Contributors

- **Author**: Your Name / MSRIT 4th Year Project

## Support

For issues, questions, or suggestions, please open an issue or contact the project maintainers.

---

**Built with ❤️ using LangChain + Streamlit + LLM7.io**
