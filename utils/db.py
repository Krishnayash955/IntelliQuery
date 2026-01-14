# utils/db.py
"""
Database utilities.

- Uses SQLite file: app.db
- Provides:
    - get_engine()  -> shared SQLAlchemy engine
    - init_demo_schema() -> create demo tables/customers/orders
    - describe_table(name) -> human-readable schema (using PRAGMA)
"""

from sqlalchemy import create_engine, text
import pandas as pd
from pymongo import MongoClient

DB_URL = "sqlite:///app.db"
_engine = None

# MongoDB setup
MONGO_URI = "mongodb://localhost:27017/"
MONGO_DB_NAME = "intelliquery"
_mongo_client = None
_mongo_db = None


def get_engine():
    global _engine
    if _engine is None:
        _engine = create_engine(DB_URL)
    return _engine


def get_mongo_client():
    global _mongo_client
    if _mongo_client is None:
        _mongo_client = MongoClient(MONGO_URI)
    return _mongo_client


def get_mongo_db():
    global _mongo_db
    if _mongo_db is None:
        client = get_mongo_client()
        _mongo_db = client[MONGO_DB_NAME]
    return _mongo_db


def get_engine():
    global _engine
    if _engine is None:
        _engine = create_engine(DB_URL)
    return _engine


def init_demo_schema():
    """
    Create some demo tables and seed minimal data.
    Safe to call multiple times.
    """
    engine = get_engine()

    create_customers = """
    CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT,
        city TEXT,
        age INTEGER,
        total_purchase REAL
    );
    """

    create_orders = """
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER,
        amount REAL,
        order_date TEXT,
        FOREIGN KEY (customer_id) REFERENCES customers(id)
    );
    """

    with engine.begin() as conn:
        conn.execute(text(create_customers))
        conn.execute(text(create_orders))

        # Seed customers if empty
        count = conn.execute(text("SELECT COUNT(*) FROM customers")).scalar()
        if count == 0:
            conn.execute(
                text(
                    """
                    INSERT INTO customers (name, email, city, age, total_purchase)
                    VALUES
                        ('Alice', 'alice@example.com', 'Mumbai', 25, 5000),
                        ('Bob', 'bob@example.com', 'Bangalore', 32, 15000),
                        ('Charlie', 'charlie@example.com', 'Delhi', 29, 8000);
                    """
                )
            )

        # Seed orders if empty
        count_orders = conn.execute(text("SELECT COUNT(*) FROM orders")).scalar()
        if count_orders == 0:
            conn.execute(
                text(
                    """
                    INSERT INTO orders (customer_id, amount, order_date)
                    VALUES
                        (1, 2000, date('now','-10 day')),
                        (1, 3000, date('now','-40 day')),
                        (2, 5000, date('now','-5 day')),
                        (3, 8000, date('now','-20 day'));
                    """
                )
            )


def init_mongo_demo():
    """
    Initialize demo MongoDB collections with sample data.
    Safe to call multiple times.
    """
    try:
        db = get_mongo_db()

        # Customers collection
        if db.customers.count_documents({}) == 0:
            customers = [
                {"_id": 1, "name": "Alice", "email": "alice@example.com", "city": "Mumbai", "age": 25, "total_purchase": 5000},
                {"_id": 2, "name": "Bob", "email": "bob@example.com", "city": "Bangalore", "age": 32, "total_purchase": 15000},
                {"_id": 3, "name": "Charlie", "email": "charlie@example.com", "city": "Delhi", "age": 29, "total_purchase": 8000}
            ]
            db.customers.insert_many(customers)

        # Orders collection
        if db.orders.count_documents({}) == 0:
            orders = [
                {"_id": 1, "customer_id": 1, "amount": 2000, "order_date": "2023-01-01"},
                {"_id": 2, "customer_id": 1, "amount": 3000, "order_date": "2023-02-01"},
                {"_id": 3, "customer_id": 2, "amount": 5000, "order_date": "2023-03-01"},
                {"_id": 4, "customer_id": 3, "amount": 8000, "order_date": "2023-04-01"}
            ]
            db.orders.insert_many(orders)
    except Exception as e:
        print(f"Warning: Could not initialize MongoDB demo data: {e}")
        print("MongoDB functionality will be limited until MongoDB is running.")


def describe_table(table_name: str) -> str:
    """
    Return a textual schema for the given table using SQLite PRAGMA.
    If table doesn't exist, returns an [ERROR] message string.
    """
    engine = get_engine()
    try:
        df = pd.read_sql(f"PRAGMA table_info({table_name})", engine)
        if df.empty:
            return f"[ERROR] No such table: {table_name}"
        return df.to_string(index=False)
    except Exception as e:
        return f"[ERROR] Could not inspect table '{table_name}': {e}"


def describe_collection(collection_name: str) -> str:
    """
    Return a textual description of the MongoDB collection.
    Shows sample documents and inferred schema.
    """
    try:
        db = get_mongo_db()
        collection = db[collection_name]
        sample_docs = list(collection.find().limit(3))
        if not sample_docs:
            return f"[INFO] Collection '{collection_name}' exists but is empty."

        # Infer schema from sample documents
        schema_info = f"Collection: {collection_name}\nSample documents:\n"
        for i, doc in enumerate(sample_docs):
            schema_info += f"Document {i+1}: {doc}\n"
        return schema_info
    except Exception as e:
        return f"[ERROR] Could not inspect collection '{collection_name}': {e}"
