"""
Natural Language to SQL Query Application
Uses Vanna AI with Google Gemini to convert natural language queries to SQL
and execute them against a Supabase PostgreSQL database.
"""

import streamlit as st
import pandas as pd
from typing import Optional
import os
from datetime import datetime
from vanna_handler import initialize_vanna, VannaHandler
from database import SupabaseDatabase

# Page configuration
st.set_page_config(
    page_title="NL to SQL - Vanna AI",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1E88E5;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .sql-box {
        background-color: #f5f5f5;
        border-left: 4px solid #1E88E5;
        padding: 1rem;
        border-radius: 4px;
        margin: 1rem 0;
        font-family: 'Courier New', monospace;
    }
    .success-box {
        background-color: #e8f5e9;
        border-left: 4px solid #4caf50;
        padding: 1rem;
        border-radius: 4px;
        margin: 1rem 0;
    }
    .error-box {
        background-color: #ffebee;
        border-left: 4px solid #f44336;
        padding: 1rem;
        border-radius: 4px;
        margin: 1rem 0;
    }
    .info-box {
        background-color: #e3f2fd;
        border-left: 4px solid #2196f3;
        padding: 1rem;
        border-radius: 4px;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def get_vanna_instance() -> Optional[VannaHandler]:
    """Initialize Vanna (cached to avoid re-initialization)."""
    try:
        return initialize_vanna()
    except Exception as e:
        st.error(f"Failed to initialize Vanna: {str(e)}")
        return None


def display_header():
    """Display application header."""
    st.markdown('<div class="main-header">🤖 Natural Language to SQL</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-header">Ask questions in plain English, get SQL queries and results from your Supabase database</div>',
        unsafe_allow_html=True
    )


def display_sidebar(vanna: Optional[VannaHandler], db: Optional[SupabaseDatabase]):
    """Display sidebar with database info and query history."""
    with st.sidebar:
        st.header("📊 Database Info")
        
        if db:
            # Database connection status
            try:
                if db.test_connection():
                    st.success("✅ Connected to Supabase")
                    
                    # Show tables
                    with st.expander("📋 Available Tables", expanded=False):
                        tables = db.get_table_names()
                        if tables:
                            for table in tables:
                                st.write(f"• {table}")
                        else:
                            st.info("No user tables found")
                else:
                    st.error("❌ Database connection failed")
            except:
                st.error("❌ Unable to connect")
        else:
            st.warning("⚠️ Database not initialized")
        
        st.divider()
        
        # Query history
        st.header("📜 Query History")
        
        if 'query_history' in st.session_state and st.session_state.query_history:
            for i, item in enumerate(reversed(st.session_state.query_history[-10:])):
                with st.expander(f"Query {len(st.session_state.query_history) - i}", expanded=False):
                    st.write(f"**Question:** {item['question']}")
                    st.code(item['sql'], language='sql')
                    st.caption(f"🕐 {item['timestamp']}")
        else:
            st.info("No queries yet")
        
        # Clear history button
        if st.button("🗑️ Clear History", use_container_width=True):
            st.session_state.query_history = []
            st.rerun()

def add_to_history(question: str, sql: str):
    """Add query to history."""
    if 'query_history' not in st.session_state:
        st.session_state.query_history = []
    
    st.session_state.query_history.append({
        'question': question,
        'sql': sql,
        'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })


def main():
    """Main application."""
    # Initialize session state
    if 'query_history' not in st.session_state:
        st.session_state.query_history = []
    if 'current_question' not in st.session_state:
        st.session_state.current_question = ""
    if 'generated_sql' not in st.session_state:
        st.session_state.generated_sql = None
    if 'query_results' not in st.session_state:
        st.session_state.query_results = None
    
    # Display header
    display_header()
    
    # Check if .env file exists
    if not os.path.exists('.env'):
        st.error("""
        ⚠️ **Configuration Missing!**
        
        Please create a `.env` file with your credentials:
        1. Copy `.env.example` to `.env`
        2. Add your Supabase connection details
        3. Add your Google Gemini API key
        4. Restart the application
        """)
        st.stop()
    
    # Initialize Vanna and Database
    with st.spinner("🚀 Initializing Vanna AI..."):
        vanna = get_vanna_instance()
    
    if not vanna:
        st.error("Failed to initialize Vanna AI. Please check your configuration.")
        st.stop()
    
    db = vanna.db
    
    # Sidebar
    display_sidebar(vanna, db)
    
    
    # Main content
    st.divider()
    
    
    # Main query interface
    st.subheader("🔍 Ask Your Question")
    
    # Question input
    question = st.text_area(
        "Enter your question in natural language:",
        value=st.session_state.current_question,
        height=100,
        placeholder="e.g., Show me all users who registered in the last month"
    )
    
    # Generate SQL button
    col1, col2, col3 = st.columns([1, 1, 3])
    
    with col1:
        generate_btn = st.button("🧠 Generate SQL", type="primary", use_container_width=True)
    
    with col2:
        clear_btn = st.button("🔄 Clear", use_container_width=True)
    
    if clear_btn:
        st.session_state.current_question = ""
        st.session_state.generated_sql = None
        st.session_state.query_results = None
        st.rerun()
    
    # Generate SQL
    if generate_btn and question:
        with st.spinner("🤔 Thinking..."):
            try:
                sql = vanna.generate_sql(question)
                
                if sql:
                    st.session_state.generated_sql = sql
                    st.session_state.current_question = question
                    add_to_history(question, sql)
                else:
                    st.error("Failed to generate SQL. Please try rephrasing your question.")
            except Exception as e:
                st.error(f"Error generating SQL: {str(e)}")
    
    # Display generated SQL
    if st.session_state.generated_sql:
        st.divider()
        st.subheader("📝 Generated SQL Query")
        
        # Editable SQL
        edited_sql = st.text_area(
            "You can edit the SQL if needed:",
            value=st.session_state.generated_sql,
            height=150,
            key="sql_editor"
        )
        
        # Execute button
        col1, col2 = st.columns([1, 4])
        with col1:
            execute_btn = st.button("▶️ Execute Query", type="primary", use_container_width=True)
        
        if execute_btn:
            with st.spinner("⚡ Executing query..."):
                try:
                    results = db.execute_query(edited_sql)
                    st.session_state.query_results = results
                    
                    st.success(f"✅ Query executed successfully! ({len(results)} rows returned)")
                    
                except Exception as e:
                    st.error(f"❌ Query execution failed: {str(e)}")
                    st.session_state.query_results = None
        
        # Display results
        if st.session_state.query_results is not None:
            st.divider()
            st.subheader("📊 Query Results")
            
            df = st.session_state.query_results
            
            if not df.empty:
                # Display dataframe
                st.dataframe(df, use_container_width=True)
                
                # Download button
                csv = df.to_csv(index=False)
                st.download_button(
                    label="📥 Download as CSV",
                    data=csv,
                    file_name=f"query_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
                
                # Show statistics
                with st.expander("📈 Data Statistics"):
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Total Rows", len(df))
                    with col2:
                        st.metric("Total Columns", len(df.columns))
                    with col3:
                        st.metric("Memory Usage", f"{df.memory_usage(deep=True).sum() / 1024:.2f} KB")
            else:
                st.info("Query executed successfully but returned no results.")
    
    # Footer
    st.divider()
    st.caption("💡 Powered by Vanna AI with Ollama (Free Local AI) | Connected to Supabase PostgreSQL")


if __name__ == "__main__":
    main()
