from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
from dotenv import load_dotenv
import sqlite3
import logging
from datetime import datetime

load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="SQL MCP Server", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

class DBQueryRequest(BaseModel):
    query: str
    customer_id: str

# Database configuration
DB_PATH = os.getenv('DB_PATH', 'customer_support.db')

# Fallback mock data if database is not available
MOCK_DB_DATA = {
    "123": {
        "balance": 100.00,
        "last_login": "2024-01-15",
        "subscription": "premium",
        "orders": 5
    },
    "456": {
        "balance": 250.50,
        "last_login": "2024-01-20",
        "subscription": "basic",
        "orders": 12
    }
}

def get_db_connection():
    """Get SQLite database connection with error handling."""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row  # Enable dict-like access
        return conn
    except Exception as e:
        logger.warning(f"Database connection failed: {e}")
        return None

def init_database():
    """Initialize SQLite database with sample data if it doesn't exist."""
    conn = get_db_connection()
    if not conn:
        logger.warning("Using mock data - database not available")
        return
    
    try:
        cursor = conn.cursor()
        
        # Create customers table if it doesn't exist
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS customers (
                id TEXT PRIMARY KEY,
                name TEXT,
                email TEXT,
                balance REAL DEFAULT 0.00,
                last_login TEXT,
                subscription TEXT DEFAULT 'basic',
                orders INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Insert sample data if table is empty
        cursor.execute("SELECT COUNT(*) FROM customers")
        if cursor.fetchone()[0] == 0:
            cursor.execute("""
                INSERT INTO customers (id, name, email, balance, last_login, subscription, orders) VALUES
                ('123', 'John Doe', 'john@example.com', 100.00, '2024-01-15', 'premium', 5),
                ('456', 'Jane Smith', 'jane@example.com', 250.50, '2024-01-20', 'basic', 12),
                ('789', 'Bob Johnson', 'bob@example.com', 75.25, '2024-01-18', 'basic', 3)
            """)
        
        conn.commit()
        logger.info("SQLite database initialized successfully")
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
    finally:
        conn.close()

@app.post("/query_db")
async def query_db(request: DBQueryRequest):
    """Query database via MCP with real database connection."""
    try:
        customer_id = request.customer_id
        query = request.query.lower()
        
        # Try to connect to real database first
        conn = get_db_connection()
        if conn:
            try:
                cursor = conn.cursor()
                
                # Parse and execute the query
                if "balance" in query:
                    cursor.execute("SELECT balance FROM customers WHERE id = ?", (customer_id,))
                elif "login" in query or "last" in query:
                    cursor.execute("SELECT last_login FROM customers WHERE id = ?", (customer_id,))
                elif "subscription" in query:
                    cursor.execute("SELECT subscription FROM customers WHERE id = ?", (customer_id,))
                elif "orders" in query:
                    cursor.execute("SELECT orders FROM customers WHERE id = ?", (customer_id,))
                else:
                    cursor.execute("SELECT * FROM customers WHERE id = ?", (customer_id,))
                
                result = cursor.fetchone()
                if result:
                    # Convert to dict for JSON serialization
                    result_dict = dict(result)
                    return {"result": f"Database query result: {result_dict}"}
                else:
                    return {"result": f"Customer {customer_id} not found in database"}
                    
            except Exception as e:
                logger.error(f"Database query error: {e}")
            finally:
                conn.close()
        
        # Fallback to mock data if database is not available
        if customer_id not in MOCK_DB_DATA:
            return {"result": f"Customer {customer_id} not found in database"}
        
        customer_data = MOCK_DB_DATA[customer_id]
        
        # Simple query parsing for demo
        if "balance" in query:
            return {"result": f"Account balance: ${customer_data['balance']} (mock data)"}
        elif "login" in query or "last" in query:
            return {"result": f"Last login: {customer_data['last_login']} (mock data)"}
        elif "subscription" in query:
            return {"result": f"Subscription: {customer_data['subscription']} (mock data)"}
        elif "orders" in query:
            return {"result": f"Total orders: {customer_data['orders']} (mock data)"}
        else:
            return {"result": f"Customer data: {customer_data} (mock data)"}
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "sql-mcp-server"}

if __name__ == "__main__":
    import uvicorn
    # Initialize database on startup
    init_database()
    uvicorn.run(app, host="0.0.0.0", port=8001)
