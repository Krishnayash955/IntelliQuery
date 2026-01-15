# api/utils/db.py
"""
Database utilities.

- Uses SQLite file: app.db
- Provides:
    - get_engine()  -> shared SQLAlchemy engine
    - init_demo_schema() -> create demo tables/customers/orders
    - describe_table(name) -> human-readable schema (using PRAGMA)
"""

import os
from pathlib import Path
from sqlalchemy import create_engine, text
import pandas as pd
from pymongo import MongoClient
from django.conf import settings

# PostgreSQL connection
DB_NAME = os.environ.get('DB_NAME', 'intelliquery')
DB_USER = os.environ.get('DB_USER', 'postgres')
DB_PASSWORD = os.environ.get('DB_PASSWORD', 'postgres')
DB_HOST = os.environ.get('DB_HOST', 'localhost')
DB_PORT = os.environ.get('DB_PORT', '5432')
DB_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
_engine = None

# MongoDB setup
MONGO_URI = getattr(settings, 'MONGO_URI', 'mongodb://localhost:27017/')
MONGO_DB_NAME = getattr(settings, 'MONGO_DB_NAME', 'intelliquery')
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


def init_demo_schema():
    """
    Create some demo tables and seed minimal data.
    Safe to call multiple times.
    """
    engine = get_engine()

    create_customers = """
    CREATE TABLE IF NOT EXISTS customers (
        id SERIAL PRIMARY KEY,
        name VARCHAR(255),
        email VARCHAR(255),
        city VARCHAR(255),
        age INTEGER,
        total_purchase DECIMAL(10, 2)
    );
    """

    create_orders = """
    CREATE TABLE IF NOT EXISTS orders (
        id SERIAL PRIMARY KEY,
        customer_id INTEGER REFERENCES customers(id),
        amount DECIMAL(10, 2),
        order_date DATE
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
                        (1, 2000, CURRENT_DATE - INTERVAL '10 days'),
                        (1, 3000, CURRENT_DATE - INTERVAL '40 days'),
                        (2, 5000, CURRENT_DATE - INTERVAL '5 days'),
                        (3, 8000, CURRENT_DATE - INTERVAL '20 days');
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


def describe_table(table_name: str, engine=None) -> str:
    """
    Return a textual schema for the given table using PostgreSQL information_schema.
    If table doesn't exist, returns an [ERROR] message string.
    engine: SQLAlchemy engine (uses default if not provided)
    """
    if engine is None:
        engine = get_engine()
    try:
        query = """
            SELECT column_name, data_type, is_nullable, column_default
            FROM information_schema.columns
            WHERE table_name = :table_name
            ORDER BY ordinal_position;
        """
        df = pd.read_sql(text(query), engine, params={"table_name": table_name})
        if df.empty:
            return f"[ERROR] No such table: {table_name}"
        return df.to_string(index=False)
    except Exception as e:
        return f"[ERROR] Could not inspect table '{table_name}': {e}"


def describe_collection(collection_name: str, mongo_db=None) -> str:
    """
    Return a textual description of the MongoDB collection.
    Shows sample documents and inferred schema.
    mongo_db: PyMongo database instance (uses default if not provided)
    """
    try:
        if mongo_db is None:
            mongo_db = get_mongo_db()
        collection = mongo_db[collection_name]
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
