import os
import sys
import re
import pandas as pd
import gradio as gr
import google.generativeai as genai
from sqlalchemy import create_engine
import pymysql
import json
import yaml
from typing import Dict, List, Tuple, Any

# Load Gemini API key from environment or use the one from the extraction script
GEMINI_API_KEY = ""# Your Gemini API key

# Database configuration
DB_CONFIG = {
    "host": "", # Your host
    "database": "", # Your database
    "user": "", # Your user
    "password": "", # Your password
    "port": 3306
}

# Function to load metadata from YAML file
def load_metadata():
    """
    Load metadata from metadata.yml file.
    If the file doesn't exist, return an empty dictionary.
    """
    try:
        with open("metadata.yml", "r") as file:
            metadata = yaml.safe_load(file)
            print("Successfully loaded metadata from metadata.yml")
            return metadata
    except FileNotFoundError:
        print("Warning: metadata.yml file not found. Creating a default one.")
        # Create a default metadata file if it doesn't exist
        default_metadata = {
            "database_description": "DJIA companies database",
            "tables": {
                "company": "Contains information about companies in the DJIA index",
                "price": "Contains price information for the DJIA companies"
            }
        }
        
        # Save the default metadata
        with open("metadata.yml", "w") as file:
            yaml.dump(default_metadata, file, default_flow_style=False)
        
        return default_metadata
    except Exception as e:
        print(f"Error loading metadata: {e}")
        return {}

# Initialize Gemini API
def initialize_gemini():
    genai.configure(api_key=GEMINI_API_KEY)
    # Using gemini-2.0-flash for better performance and compatibility
    model = genai.GenerativeModel(
        model_name='gemini-2.0-flash',
        safety_settings=[
            {
                "category": "HARM_CATEGORY_HARASSMENT",
                "threshold": "BLOCK_NONE"
            },
            {
                "category": "HARM_CATEGORY_HATE_SPEECH",
                "threshold": "BLOCK_NONE"
            },
            {
                "category": "HARM_CATEGORY_SEXUALLY_EXPLICIT",
                "threshold": "BLOCK_NONE"
            },
            {
                "category": "HARM_CATEGORY_DANGEROUS_CONTENT",
                "threshold": "BLOCK_NONE"
            }
        ]
    )
    return model

# Database connection function
def connect_to_database():
    """Connect to MySQL database using SQLAlchemy."""
    connection_str = f"mysql+pymysql://{DB_CONFIG['user']}:{DB_CONFIG['password']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}"
    
    try:
        engine = create_engine(connection_str)
        # Test connection
        with engine.connect() as conn:
            print(f"Successfully connected to database: {DB_CONFIG['database']}")
        return engine
    except Exception as e:
        print(f"Error connecting to database: {e}")
        return None

# Function to get database schema information
def get_database_schema(engine):
    """Get schema information for the database tables."""
    schema_info = {}
    
    try:
        # Get list of tables
        tables_query = "SHOW TABLES"
        tables = pd.read_sql(tables_query, engine)
        table_names = tables.iloc[:, 0].tolist()
        
        # Get schema for each table
        for table in table_names:
            columns_query = f"DESCRIBE {table}"
            columns = pd.read_sql(columns_query, engine)
            schema_info[table] = columns.to_dict('records')
            
            # Get a few sample rows to understand the data
            sample_query = f"SELECT * FROM {table} LIMIT 3"
            samples = pd.read_sql(sample_query, engine)
            schema_info[f"{table}_samples"] = samples.to_dict('records')
        
        return schema_info
    except Exception as e:
        print(f"Error getting schema information: {e}")
        return {"error": str(e)}

# Function to generate SQL query using Gemini
def generate_sql_query(model, user_question, schema_info):
    """Generate SQL query using Gemini based on user question and schema info."""
    # Load metadata from YAML file
    metadata = load_metadata()
    
    # Create a prompt for the model, including the metadata
    prompt = f"""
    You are an expert SQL query generator. 

    Database metadata:
    {yaml.dump(metadata, default_flow_style=False)}
    
    Database schema information:
    {json.dumps(schema_info, indent=2)}
    
    User question: {user_question}
    
    Based on the database metadata, schema, and the user's question, generate a single SQL query that will answer the question.
    Return only the SQL query without any explanations or markdown formatting. 
    The query should be syntactically correct and compatible with MySQL.
    """
    
    try:
        response = model.generate_content(prompt)
        sql_query = response.text.strip()
        
        # Clean up the response to extract just the SQL query
        sql_query = re.sub(r'^```sql', '', sql_query)
        sql_query = re.sub(r'```$', '', sql_query)
        sql_query = sql_query.strip()
        
        return sql_query
    except Exception as e:
        print(f"Error generating SQL query: {e}")
        return None

# Function to execute SQL query
def execute_sql_query(engine, query):
    """Execute SQL query and return results as DataFrame."""
    try:
        results = pd.read_sql(query, engine)
        return results
    except Exception as e:
        print(f"Error executing SQL query: {e}")
        return None

# Function to generate answer using Gemini
def generate_answer(model, user_question, query_results):
    """Generate a natural language answer using Gemini based on query results."""
    # Convert DataFrame to string representation
    if query_results is None or query_results.empty:
        results_str = "No results found."
    else:
        results_str = query_results.to_string(index=False)
    
    prompt = f"""
    User question: {user_question}
    
    Query results:
    {results_str}

    First retrieve the table `company` to get the map between symbols and company names. 
    When the user uses a company name, find the best matched symbol from the table `company`.
    Then use the symbol to query the table `price` to get the price information.
    
    Based on the query results, provide a clear and concise answer to the user's question.
    Focus on directly answering what was asked, and include relevant numbers or facts from the data.
    If the results don't answer the question directly, explain what information was found.
    """
    
    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        print(f"Error generating answer: {e}")
        return f"Error generating answer: {str(e)}"

# Chatbot handler function
def chatbot_handler(message, history):
    # Initialize components
    model = initialize_gemini()
    engine = connect_to_database()
    
    if engine is None:
        return history + [
            {"role": "user", "content": message},
            {"role": "assistant", "content": "Sorry, I couldn't connect to the database. Please try again later."}
        ]
    
    try:
        # Get database schema information
        schema_info = get_database_schema(engine)
        
        # Generate SQL query
        sql_query = generate_sql_query(model, message, schema_info)
        
        if sql_query is None:
            return history + [
                {"role": "user", "content": message},
                {"role": "assistant", "content": "Sorry, I couldn't generate a SQL query for your question. Please try rephrasing."}
            ]
        
        # Execute the SQL query
        query_results = execute_sql_query(engine, sql_query)
        
        if query_results is None:
            response = f"I generated this SQL query: \n```sql\n{sql_query}\n```\nBut there was an error executing it."
            return history + [
                {"role": "user", "content": message},
                {"role": "assistant", "content": response}
            ]
        
        # Generate answer
        answer = generate_answer(model, message, query_results)
        
        # Format response with query and results
        response = f"""
### SQL Query Generated:
```sql
{sql_query}
```

### Answer:
{answer}

### Data Preview:
```
{query_results.head(5).to_string(index=False) if not query_results.empty else "No data returned"}
```
        """
        
        # Return in the format expected by Gradio chatbot messages format
        return history + [
            {"role": "user", "content": message},
            {"role": "assistant", "content": response}
        ]
    
    except Exception as e:
        error_msg = f"An error occurred: {str(e)}"
        print(error_msg)
        return history + [
            {"role": "user", "content": message},
            {"role": "assistant", "content": error_msg}
        ]

# Create Gradio interface
def create_gradio_interface():
    with gr.Blocks(title="SQL Database Chatbot", theme=gr.themes.Soft()) as interface:
        gr.Markdown("# SQL Database Query Chatbot")
        gr.Markdown("Ask questions about the data in the sql12768918 database and get answers!")
        
        # Use messages format for the chatbot
        chatbot = gr.Chatbot(height=500, type='messages')
        msg = gr.Textbox(placeholder="Ask a question about the database...", label="Your Question")
        clear = gr.Button("Clear")
        
        msg.submit(
            fn=chatbot_handler,
            inputs=[msg, chatbot],
            outputs=[chatbot],
            queue=True
        ).then(
            fn=lambda: "",
            outputs=[msg]
        )
        
        clear.click(
            fn=lambda: [],  # Return empty list to clear chat
            outputs=[chatbot],
            queue=False
        )
        
    return interface

# Main function
def main():
    # Test database connection before launching interface
    engine = connect_to_database()
    if engine is None:
        print("Failed to connect to the database. Please check your connection settings.")
        sys.exit(1)
        
    # Test Gemini API
    try:
        model = initialize_gemini()
        test_response = model.generate_content("Hello, can you generate a simple SQL query to select all columns from a table named 'test'?")
        print("Gemini API test successful!")
    except Exception as e:
        print(f"Error connecting to Gemini API: {e}")
        print("Please check your API key and internet connection.")
        sys.exit(1)
    
    # Launch the interface if all tests pass
    print("All systems operational! Launching Gradio interface...")
    interface = create_gradio_interface()
    interface.launch(share=True)

if __name__ == "__main__":
    main() 