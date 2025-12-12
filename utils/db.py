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

DB_URL = "sqlite:///app.db"
_engine = None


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
