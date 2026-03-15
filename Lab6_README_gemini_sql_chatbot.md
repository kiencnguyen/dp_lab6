# Gemini SQL Chatbot

This application combines Google's Gemini AI with a MySQL database to create a natural language interface for database queries. Users can ask questions in plain English, and the application will:

1. Generate appropriate SQL queries using Gemini AI
2. Execute these queries against the database
3. Format and present the results in a user-friendly way
4. Provide natural language explanations of the data

## Features

- **Natural Language Interface**: Ask questions about your data in plain English
- **Metadata-Enhanced SQL Generation**: Uses database metadata to improve query accuracy
- **Interactive Chatbot UI**: Built with Gradio for a seamless user experience
- **Data Previews**: Shows both the answer and a preview of the retrieved data
- **Transparency**: Displays the generated SQL queries for educational purposes

## Prerequisites

- Python 3.8 or higher
- Google API key for Gemini
- MySQL database access
- PyYAML for metadata parsing

## Installation

1. Clone this repository
2. Install the required packages:

```bash
pip install -r requirements.txt
```

## Configuration

The script uses:

- Google Gemini API key: 
- Database credentials for sql12.freesqldatabase.com
- A `metadata.yml` file for enhancing query generation

### Metadata Configuration

The application uses a `metadata.yml` file to provide additional context about your database structure to the Gemini AI model. This metadata enhances the SQL query generation by giving the model more information about:

- Database tables and their purpose
- Column descriptions and data types
- Primary and foreign key relationships
- Common query patterns

If the `metadata.yml` file doesn't exist, the application will create a default one. You can customize this file to better describe your specific database structure.

#### Sample Metadata Structure

```yaml
database_description: "Description of your database"

tables:
  table_name:
    description: "Table purpose"
    primary_key: "id_column"
    columns:
      column_name:
        description: "What this column represents"
        type: "data_type"

relationships:
  - type: "one-to-many"
    from: "parent_table"
    to: "child_table"
    using: "column_name"
```

## Usage

Run the chatbot with:

```bash
python gemini_sql_chatbot.py
```

This will start a Gradio web interface where you can ask questions about your data.

### Example Questions

- "Show me all companies in the technology sector"
- "What is the average price of stocks in the financial sector?"
- "Which company has the highest market capitalization?"
- "How many companies are there in each sector?"

## How It Works

1. The application connects to the database and extracts schema information
2. It loads additional metadata from the `metadata.yml` file
3. When you ask a question, it's sent to Google's Gemini API along with the schema and metadata
4. Gemini generates an appropriate SQL query
5. The query is executed against the database
6. The results are formatted and presented, along with a natural language explanation

## Components

- **Database Connector**: Handles secure connections to the MySQL database
- **Schema Analyzer**: Extracts table structures and sample data for context
- **Metadata Manager**: Loads and provides enhanced database context
- **Query Generator**: Uses Gemini to generate SQL from natural language
- **Answer Generator**: Uses Gemini to explain query results in natural language
- **Gradio Interface**: Provides the chat-based UI

## Security Note

This application embeds database credentials and API keys directly in the code for demonstration purposes. In a production environment, you should:

1. Use environment variables or a secure configuration file
2. Implement proper authentication and authorization
3. Consider using a read-only database user with limited permissions 