# DataChat with Vanna AI

Natural Language to SQL Query Application using Vanna AI with Ollama.

🎥 Demo Video

👉 Watch the full demo here:
YouTube: https://youtu.be/_LWvF2l5FGI?si=GuvZ69yCV8ruDQrd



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
