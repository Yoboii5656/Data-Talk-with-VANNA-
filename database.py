"""
Database connection module for Supabase PostgreSQL.
Handles connection management, query execution, and result formatting.
"""

import os
import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor
import pandas as pd
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class SupabaseDatabase:
    """Manages PostgreSQL database connections and query execution."""
    
    def __init__(self):
        """Initialize database connection pool with fallback options."""
        self.connection_pool = None
        self.db_url = os.getenv('SUPABASE_DB_URL')
        self.pooler_url = None  # Connection pooler fallback
        
        # If no full URL, construct from individual parameters
        if not self.db_url:
            host = os.getenv('SUPABASE_HOST')
            database = os.getenv('SUPABASE_DB', 'postgres')
            user = os.getenv('SUPABASE_USER', 'postgres')
            password = os.getenv('SUPABASE_PASSWORD')
            port = os.getenv('SUPABASE_PORT', '5432')
            
            if all([host, password]):
                self.db_url = f"postgresql://{user}:{password}@{host}:{port}/{database}"
                # Also prepare connection pooler URL (port 6543)
                self.pooler_url = f"postgresql://{user}:{password}@{host}:6543/{database}"
        else:
            # Create pooler URL from main URL by changing port to 6543
            import re
            self.pooler_url = re.sub(r':(\d+)/', ':6543/', self.db_url)
        
        if not self.db_url:
            raise ValueError(
                "Database connection not configured. Please set SUPABASE_DB_URL "
                "or individual connection parameters in .env file"
            )
    
    def create_connection_pool(self, min_conn=1, max_conn=10):
        """Create a connection pool with automatic fallback to connection pooler."""
        # Try direct connection first
        try:
            print("🔌 Attempting direct connection (port 5432)...")
            self.connection_pool = pool.SimpleConnectionPool(
                min_conn,
                max_conn,
                self.db_url,
                connect_timeout=10  # 10 second timeout
            )
            print("✅ Database connection pool created successfully (direct)")
            return
        except Exception as e:
            print(f"⚠️  Direct connection failed: {str(e)[:100]}")
        
        # Fallback to connection pooler (port 6543)
        if self.pooler_url:
            try:
                print("🔌 Trying connection pooler (port 6543)...")
                self.connection_pool = pool.SimpleConnectionPool(
                    min_conn,
                    max_conn,
                    self.pooler_url,
                    connect_timeout=10
                )
                # Update primary URL to pooler for future connections
                self.db_url = self.pooler_url
                print("✅ Database connection pool created successfully (pooler)")
                return
            except Exception as pooler_error:
                print(f"❌ Connection pooler also failed: {str(pooler_error)[:100]}")
                raise Exception(
                    "Failed to connect to Supabase database. Please check:\n"
                    "1. Is your Supabase project paused? Visit https://supabase.com/dashboard\n"
                    "2. Are your credentials correct in the .env file?\n"
                    "3. Is your internet/firewall blocking the connection?"
                )
        else:
            raise Exception("Both direct connection and pooler connection failed")
    
    def get_connection(self):
        """Get a connection from the pool."""
        if not self.connection_pool:
            self.create_connection_pool()
        return self.connection_pool.getconn()
    
    def return_connection(self, conn):
        """Return a connection to the pool."""
        if self.connection_pool:
            self.connection_pool.putconn(conn)
    
    def execute_query(self, query: str, params: Optional[tuple] = None) -> pd.DataFrame:
        """
        Execute a SQL query and return results as a pandas DataFrame.
        
        Args:
            query: SQL query to execute
            params: Optional query parameters for parameterized queries
            
        Returns:
            pandas DataFrame with query results
        """
        conn = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute(query, params)
            
            # Check if query returns results
            if cursor.description:
                columns = [desc[0] for desc in cursor.description]
                results = cursor.fetchall()
                df = pd.DataFrame(results, columns=columns)
            else:
                # For INSERT, UPDATE, DELETE queries
                conn.commit()
                df = pd.DataFrame({'affected_rows': [cursor.rowcount]})
            
            cursor.close()
            return df
            
        except Exception as e:
            if conn:
                conn.rollback()
            raise Exception(f"Query execution error: {str(e)}")
        finally:
            if conn:
                self.return_connection(conn)
    
    def test_connection(self) -> bool:
        """Test database connection."""
        try:
            df = self.execute_query("SELECT version();")
            print("✅ Database connection successful!")
            print(f"PostgreSQL version: {df.iloc[0, 0]}")
            return True
        except Exception as e:
            print(f"❌ Database connection failed: {str(e)}")
            return False
    
    def get_schema_info(self) -> Dict[str, Any]:
        """
        Get comprehensive schema information for all tables.
        
        Returns:
            Dictionary containing table names, columns, and data types
        """
        schema_query = """
        SELECT 
            table_schema,
            table_name,
            column_name,
            data_type,
            is_nullable,
            column_default
        FROM information_schema.columns
        WHERE table_schema = 'public'
        ORDER BY table_name, ordinal_position;
        """
        
        try:
            df = self.execute_query(schema_query)
            
            # Organize schema by table
            schema_info = {}
            for _, row in df.iterrows():
                table_key = f"{row['table_schema']}.{row['table_name']}"
                if table_key not in schema_info:
                    schema_info[table_key] = {
                        'schema': row['table_schema'],
                        'table': row['table_name'],
                        'columns': []
                    }
                schema_info[table_key]['columns'].append({
                    'name': row['column_name'],
                    'type': row['data_type'],
                    'nullable': row['is_nullable'] == 'YES',
                    'default': row['column_default']
                })
            
            return schema_info
        except Exception as e:
            print(f"Error getting schema info: {str(e)}")
            return {}
    
    def get_table_names(self) -> List[str]:
        """Get list of all user tables (public schema only)."""
        query = """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public'
        ORDER BY table_name;
        """
        try:
            df = self.execute_query(query)
            return df['table_name'].tolist()
        except Exception as e:
            print(f"Error getting table names: {str(e)}")
            return []
    
    def close_all_connections(self):
        """Close all connections in the pool."""
        if self.connection_pool:
            self.connection_pool.closeall()
            print("✅ All database connections closed")


# Test connection function for standalone testing
def test_connection():
    """Test database connection."""
    try:
        db = SupabaseDatabase()
        db.test_connection()
        
        # Get schema info
        print("\n📋 Database Tables:")
        tables = db.get_table_names()
        for table in tables:
            print(f"  - {table}")
        
        db.close_all_connections()
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")


if __name__ == "__main__":
    test_connection()
