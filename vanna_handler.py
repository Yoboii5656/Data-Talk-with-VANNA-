"""
Vanna AI handler with Ollama backend.
Fully trained using:
- PostgreSQL schema
- Real database text export
- Sample NL → SQL examples
"""

import os
import re
from typing import Optional, Dict, Any
from dotenv import load_dotenv

from vanna.chromadb import ChromaDB_VectorStore
from vanna.ollama import Ollama

from database import SupabaseDatabase

# ----------------------------------------------------
# Load environment
# ----------------------------------------------------
load_dotenv()


# ----------------------------------------------------
# Custom Vanna class
# ----------------------------------------------------
class VannaOllama(ChromaDB_VectorStore, Ollama):
    def __init__(self, config=None):
        ChromaDB_VectorStore.__init__(self, config=config)
        Ollama.__init__(self, config=config)


# ----------------------------------------------------
# Main Handler
# ----------------------------------------------------
class VannaHandler:
    def __init__(self, model_name: Optional[str] = None):
        self.vanna_model = model_name or os.getenv("VANNA_MODEL", "local-nl-sql")
        self.ollama_model = os.getenv("OLLAMA_MODEL", "llama3.2")
        self.ollama_host = os.getenv("OLLAMA_HOST", "http://localhost:11434")

        print(f"🤖 Using Ollama model: {self.ollama_model}")

        self.vn = VannaOllama(
            config={
                "model": self.ollama_model,
                "ollama_host": self.ollama_host,
                "allow_llm_to_see_data": True,
            }
        )

        # DB
        self.db = SupabaseDatabase()

        # Connect DB
        self.vn.connect_to_postgres(
            host=self._get_db_param("host"),
            dbname=self._get_db_param("dbname"),
            user=self._get_db_param("user"),
            password=self._get_db_param("password"),
            port=self._get_db_param("port"),
        )

        # Enable SQL execution
        self.vn.run_sql_is_set = True
        self.vn.allow_llm_to_see_data = True
        self.vn.run_sql = lambda sql: self.db.execute_query(sql)

        print("✅ Vanna initialized")

    # ----------------------------------------------------
    # DB Utils
    # ----------------------------------------------------
    def _get_db_param(self, param: str):
        db_url = os.getenv("SUPABASE_DB_URL")

        if db_url:
            pattern = r"postgresql://([^:]+):([^@]+)@([^:]+):(\d+)/(.+)"
            match = re.match(pattern, db_url)
            if match:
                user, password, host, port, dbname = match.groups()
                values = {
                    "user": user,
                    "password": password,
                    "host": host,
                    "port": int(port),
                    "dbname": dbname,
                }
                return values.get(param)

        env_map = {
            "host": "SUPABASE_HOST",
            "dbname": "SUPABASE_DB",
            "user": "SUPABASE_USER",
            "password": "SUPABASE_PASSWORD",
            "port": "SUPABASE_PORT",
        }

        val = os.getenv(env_map.get(param, ""))
        return int(val) if param == "port" and val else val

    # ----------------------------------------------------
    # SCHEMA TRAINING
    # ----------------------------------------------------
    def train_on_schema(self):
        print("📘 Training on schema...")

        schema_doc = """
        Database for AI Agent Platform.

        Tables:
        - workspaces(id, name, plan, status)
        - users(id, email, role, workspace_id)
        - agents(id, name, language, status, workspace_id)
        - agent_runs(agent_id, status, started_at)
        - agent_tools(agent_id, tool_name)
        - integrations(workspace_id, type, status)
        - integration_sync_logs(integration_id, status)
        - errors(workspace_id, agent_id, message)
        - billing_usage(workspace_id, total_cost_usd)

        Relationships:
        users.workspace_id → workspaces.id
        agents.workspace_id → workspaces.id
        agent_runs.agent_id → agents.id
        integrations.workspace_id → workspaces.id
        """

        self.vn.train(documentation=schema_doc)

        ddl_sql = """
        SELECT 'CREATE TABLE ' || table_name || ' (' ||
        string_agg(column_name || ' ' || data_type, ', ') || ');' AS ddl
        FROM information_schema.columns
        WHERE table_schema = 'public'
        GROUP BY table_name;
        """

        df = self.db.execute_query(ddl_sql)

        for ddl in df["ddl"]:
            self.vn.train(ddl=ddl)

        print("✅ Schema trained")

    # ----------------------------------------------------
    # TEXT FILE TRAINING
    # ----------------------------------------------------
    def train_from_text_dump(self, file_path: str):
        print("📘 Training from database export...")

        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()

        chunks = text.split("================================================================================")

        for chunk in chunks:
            if len(chunk.strip()) > 200:
                self.vn.train(
                    documentation=f"""
                    Database reference information:
                    {chunk}
                    """
                )

        print("✅ Text dump training complete")

    # ----------------------------------------------------
    # SAMPLE TRAINING
    # ----------------------------------------------------
    def add_sample_training_data(self):
        samples = [
            ("Show all agents", "SELECT * FROM agents;"),
            ("List active agents", "SELECT * FROM agents WHERE status = 'active';"),
            ("Show Gujarati agents", "SELECT * FROM agents WHERE language = 'gu';"),
            ("Show all workspaces", "SELECT * FROM workspaces;"),
            ("Count users by role",
             "SELECT role, COUNT(*) FROM users GROUP BY role;"),
            ("Top 5 errors",
             "SELECT message, COUNT(*) FROM errors GROUP BY message ORDER BY COUNT(*) DESC LIMIT 5;"),
            ("Show hubspot integrations",
             "SELECT * FROM integrations WHERE type = 'hubspot';"),
        ]

        for q, s in samples:
            self.vn.train(question=q, sql=s)

        print("✅ Sample training added")

    # ----------------------------------------------------
    # QUERY
    # ----------------------------------------------------
    def generate_sql(self, question: str) -> Optional[str]:
        """Generate SQL from natural language question."""
        try:
            sql = self.vn.generate_sql(question, allow_llm_to_see_data=True)
            if sql and len(sql) >= 10:
                return sql
            return None
        except Exception as e:
            print(f"❌ SQL generation error: {e}")
            return None

    def ask(self, question: str) -> Dict[str, Any]:
        try:
            sql = self.vn.generate_sql(question)

            if not sql or len(sql) < 10:
                return {"sql": None, "df": None, "error": "Invalid SQL generated"}

            df = self.db.execute_query(sql)
            return {"sql": sql, "df": df, "error": None}

        except Exception as e:
            return {"sql": None, "df": None, "error": str(e)}


# ----------------------------------------------------
# INIT
# ----------------------------------------------------
def initialize_vanna():
    print("🚀 Initializing Vanna AI...")

    vanna = VannaHandler()
    vanna.train_on_schema()
    vanna.add_sample_training_data()

    print("✅ Vanna ready")
    return vanna


# ----------------------------------------------------
# TEST
# ----------------------------------------------------
if __name__ == "__main__":
    vanna = initialize_vanna()

    q = "Show all active Gujarati agents"
    result = vanna.ask(q)

    print("\n🧠 Question:", q)
    print("🧾 SQL:", result["sql"])
    print("📊 Result:", result["df"])
