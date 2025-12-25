# DataChat with Vanna AI

Natural Language to SQL Query Application using Vanna AI with Ollama.

🎥 Demo Video

👉 Watch the full demo here:
YouTube: https://youtu.be/_LWvF2l5FGI?si=GuvZ69yCV8ruDQrd



## How It Works

### Example Query Flow

**User asks:** "Show all agents using Gujarati"

```
┌─────────────────────┐
│  User: "Show all    │
│  agents using       │
│  Gujarati"          │
└──────────┬──────────┘
           ↓
┌─────────────────────┐
│  app.py             │  ← Streamlit UI receives input
└──────────┬──────────┘
           ↓
┌─────────────────────┐
│  vanna_handler.py   │  ← Vanna AI + Ollama LLM
│  generate_sql()     │     converts NL → SQL
└──────────┬──────────┘
           ↓
   SQL: SELECT * FROM agents WHERE language = 'gu'
           ↓
┌─────────────────────┐
│  database.py        │  ← Executes SQL on Supabase
│  execute_query()    │
└──────────┬──────────┘
           ↓
┌─────────────────────┐
│  Results displayed  │  ← DataFrame shown in UI
└─────────────────────┘
```

### Key Steps

1. **User Input** - Question entered in Streamlit UI
2. **SQL Generation** - Vanna AI sends question to Ollama (sqlcoder:7b)
3. **Training Match** - Model uses training data to map "Gujarati" → `language = 'gu'`
4. **SQL Execution** - Query runs on Supabase PostgreSQL
5. **Results Display** - Data shown as interactive table



## Features

- 🤖 Convert natural language questions to SQL queries
- 📊 Execute queries against Supabase PostgreSQL database
- 🔍 View results in a beautiful Streamlit interface
- 📚 Trained on your database schema for accurate SQL generation

## Setup

### 1. Install Dependencies

```bash
python -m venv venv
.\venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

### 2. Install Ollama & Model

```bash
# Install Ollama from https://ollama.ai
ollama pull sqlcoder:7b
```

### 3. Configure Environment

Create a `.env` file:

```env
SUPABASE_DB_URL=postgresql://user:password@host:port/database
OLLAMA_MODEL=sqlcoder:7b
OLLAMA_HOST=http://localhost:11434
```

### 4. Run the App

```bash
streamlit run app.py
```

## Project Structure

```
├── app.py              # Streamlit web interface
├── vanna_handler.py    # Vanna AI integration
├── database.py         # Supabase connection
├── requirements.txt    # Python dependencies
└── .env               # Configuration (not in repo)
```

## Technologies

- **Vanna AI** - NL to SQL conversion
- **Ollama** - Local LLM (sqlcoder:7b)
- **Streamlit** - Web interface
- **Supabase** - PostgreSQL database
- **ChromaDB** - Vector store for training

## License

MIT
