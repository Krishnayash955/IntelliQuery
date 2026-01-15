# api/services/mongo_agent.py
"""
Smart MongoDB engine.

Features:
- Natural language -> MongoDB query generation.
- Raw MongoDB query -> explanation, optimization.
- Virtual collections for missing collections.
- Schema inference and sample data generation.
"""

from __future__ import annotations

from typing import Any, Dict, List
import json
import re
import random
import datetime

from langchain_core.prompts import PromptTemplate

from .config import get_llm
from ..utils.db import get_mongo_db, describe_collection

# ---------------------------------------------------------------------------
# GLOBALS
# ---------------------------------------------------------------------------

# Main LLM for MongoDB query generation & analysis
_llm = get_llm()

# In-memory registry of synthetic ("virtual") collections
# { collection_name: { "schema": inferred schema, "samples": [ {doc}...] } }
VIRTUAL_COLLECTIONS: Dict[str, Dict[str, Any]] = {}

MONGO_START_KEYWORDS = ("db.", "find", "aggregate", "insert", "update", "delete", "collection")


# ---------------------------------------------------------------------------
# BASIC PARSING HELPERS
# ---------------------------------------------------------------------------

def looks_like_mongo_query(text: str) -> bool:
    """
    Check if the text looks like a MongoDB query.
    """
    stripped = text.strip().lower()
    if not stripped:
        return False
    return any(kw in stripped for kw in MONGO_START_KEYWORDS) or "{" in stripped


def extract_collections(query: str) -> List[str]:
    """
    Extract collection names from MongoDB query.
    """
    # Simple regex to find db.collection_name patterns
    matches = re.findall(r'db\.(\w+)', query)
    return list(set(matches))


def extract_fields(query: str) -> List[str]:
    """
    Extract field names from MongoDB query.
    """
    # Look for field names in projections or filters
    fields = set()
    # Find patterns like "field": 1 or "field": value
    field_matches = re.findall(r'"(\w+)":\s*[^}]+', query)
    fields.update(field_matches)
    return list(fields)


# ---------------------------------------------------------------------------
# VIRTUAL COLLECTIONS: SCHEMA INFERENCE + SYNTHETIC DOCS
# ---------------------------------------------------------------------------

def infer_schema_from_query(query: str) -> Dict[str, str]:
    """
    Infer field types from query patterns.
    """
    schema = {}
    fields = extract_fields(query)
    
    for field in fields:
        field_lower = field.lower()
        if any(x in field_lower for x in ["id", "_id"]):
            schema[field] = "ObjectId"
        elif any(x in field_lower for x in ["price", "amount", "total", "salary"]):
            schema[field] = "double"
        elif any(x in field_lower for x in ["count", "quantity", "age"]):
            schema[field] = "int"
        elif any(x in field_lower for x in ["date", "time"]):
            schema[field] = "date"
        else:
            schema[field] = "string"
    
    return schema


def synthetic_docs(schema: Dict[str, str], n: int = 5) -> List[Dict[str, Any]]:
    """
    Generate synthetic documents based on inferred schema.
    """
    docs = []
    for _ in range(n):
        doc = {}
        for field, ftype in schema.items():
            if ftype == "ObjectId":
                doc[field] = f"ObjectId('{random.randint(1000, 9999)}')"
            elif ftype == "int":
                doc[field] = random.randint(1, 100)
            elif ftype == "double":
                doc[field] = round(random.uniform(10.0, 9999.0), 2)
            elif ftype == "date":
                date = (datetime.datetime.now() - datetime.timedelta(days=random.randint(1, 365))).date()
                doc[field] = str(date)
            else:
                names = ["Alice", "Bob", "Charlie", "Diana", "Eve", "Frank", "Grace", "Henry"]
                cities = ["Mumbai", "Delhi", "Bangalore", "Chennai", "Hyderabad", "Pune"]
                if "name" in field.lower():
                    doc[field] = random.choice(names)
                elif "city" in field.lower():
                    doc[field] = random.choice(cities)
                else:
                    doc[field] = f"sample_{field}_{random.randint(1, 100)}"
        docs.append(doc)
    return docs


def build_virtual_collection(collection: str, query: str) -> Dict[str, Any]:
    """
    Build and register a virtual collection.
    """
    schema = infer_schema_from_query(query)
    if not schema:
        schema = {"_id": "ObjectId", "name": "string", "value": "int"}
    
    samples = synthetic_docs(schema)
    
    VIRTUAL_COLLECTIONS[collection] = {
        "schema": schema,
        "samples": samples
    }
    
    return VIRTUAL_COLLECTIONS[collection]


# ---------------------------------------------------------------------------
# PROMPTS
# ---------------------------------------------------------------------------

GEN_PROMPT = PromptTemplate(
    input_variables=["user_query", "collections"],
    template="""
You are a MongoDB expert. Generate a MongoDB query from the following natural language request.

Available collections and their schemas:
{collections}

User request: {user_query}

Generate a valid MongoDB query (JavaScript syntax) that answers the request.
Return only the query code, no explanations.

Examples:
db.customers.find({{"city": "Mumbai"}})
db.orders.aggregate([{{$group: {{"_id": "$customer_id", "total": {{$sum: "$amount"}}}}}}])
"""
)

ANALYZE_PROMPT = PromptTemplate(
    input_variables=["query", "collections"],
    template="""
You are a MongoDB expert. Analyze the following MongoDB query.

Available collections:
{collections}

Query: {query}

Provide:
1. What the query does
2. Performance considerations
3. Potential optimizations
4. Index suggestions if applicable

Keep the analysis concise but comprehensive.
"""
)

OPTIMIZE_PROMPT = PromptTemplate(
    input_variables=["query", "collections"],
    template="""
You are a MongoDB expert. Optimize the following MongoDB query.

Available collections:
{collections}

Original Query:
{query}

Provide BOTH:

1. OPTIMIZED QUERY:
Return a fully optimized MongoDB query (in valid JavaScript syntax).
Focus on:
- Index-friendly operations
- Query structure optimization
- Aggregation pipeline efficiency
- Early filtering with $match
- Projection to reduce data transfer
- Avoid unnecessary stages

2. EXPLANATION:
Explain the improvements and why the optimized version is better.

Format the response clearly with "OPTIMIZED QUERY:" followed by the code, then "EXPLANATION:" followed by the explanation.
"""
)


# ---------------------------------------------------------------------------
# PUBLIC FUNCTIONS
# ---------------------------------------------------------------------------

def generate_mongo_from_nl(user_query: str, mongo_db=None) -> Dict[str, Any]:
    """
    Natural-language → MongoDB query.
    mongo_db: PyMongo database instance for user's MongoDB connection (optional)
    """
    try:
        if mongo_db is None:
            mongo_db = get_mongo_db()
        collections_info = ""
        for collection_name in mongo_db.list_collection_names():
            collections_info += f"\n{describe_collection(collection_name, mongo_db=mongo_db)}\n"
    except Exception as e:
        collections_info = f"Could not connect to MongoDB: {e}\nUsing generic MongoDB knowledge."

    query = _llm.invoke(GEN_PROMPT.format(
        user_query=user_query,
        collections=collections_info
    )).content.strip()

    collections = extract_collections(query)
    
    # Check if collections exist, create virtual ones if needed
    for coll in collections:
        if coll not in VIRTUAL_COLLECTIONS:
            try:
                if mongo_db is None:
                    mongo_db = get_mongo_db()
                if coll not in mongo_db.list_collection_names():
                    build_virtual_collection(coll, query)
            except:
                build_virtual_collection(coll, query)

    return {
        "type": "mongo",
        "mode": "generation",
        "original_input": user_query,
        "generated_query": query,
        "analysis": None,
        "collections": collections,
        "virtual_collections": {k: v for k, v in VIRTUAL_COLLECTIONS.items() if k in collections}
    }


def analyze_mongo_query(query: str, mongo_db=None) -> Dict[str, Any]:
    """
    Raw MongoDB query → analysis and optimization.
    mongo_db: PyMongo database instance for user's MongoDB connection (optional)
    """
    try:
        if mongo_db is None:
            mongo_db = get_mongo_db()
        collections_info = ""
        for collection_name in mongo_db.list_collection_names():
            collections_info += f"\n{describe_collection(collection_name, mongo_db=mongo_db)}\n"
    except Exception as e:
        collections_info = f"Could not connect to MongoDB: {e}\nUsing generic MongoDB knowledge."

    # First get analysis
    analysis = _llm.invoke(ANALYZE_PROMPT.format(
        query=query,
        collections=collections_info
    )).content.strip()

    # Then get optimization
    optimization_response = _llm.invoke(OPTIMIZE_PROMPT.format(
        query=query,
        collections=collections_info
    )).content.strip()

    # Parse the optimization response
    optimized_query = ""
    optimization_explanation = ""
    
    if "OPTIMIZED QUERY:" in optimization_response:
        parts = optimization_response.split("EXPLANATION:")
        optimized_part = parts[0].replace("OPTIMIZED QUERY:", "").strip()
        optimized_query = optimized_part
        
        if len(parts) > 1:
            optimization_explanation = parts[1].strip()
    else:
        optimized_query = query
        optimization_explanation = optimization_response

    # Combine analysis and optimization
    combined_analysis = f"ANALYSIS:\n{analysis}\n\nOPTIMIZATION:\n{optimization_explanation}"

    collections = extract_collections(query)
    
    # Check if collections exist, create virtual ones if needed
    for coll in collections:
        if coll not in VIRTUAL_COLLECTIONS:
            try:
                if mongo_db is None:
                    mongo_db = get_mongo_db()
                if coll not in mongo_db.list_collection_names():
                    build_virtual_collection(coll, query)
            except:
                build_virtual_collection(coll, query)

    return {
        "type": "mongo",
        "mode": "analysis",
        "original_input": query,
        "generated_query": optimized_query,
        "analysis": combined_analysis,
        "collections": collections,
        "virtual_collections": {k: v for k, v in VIRTUAL_COLLECTIONS.items() if k in collections}
    }


def handle_mongo_with_csv(user_text: str, documents: List[Dict[str, Any]], mongo_db=None) -> Dict[str, Any]:
    """
    Handle MongoDB queries with CSV data context.
    Convert CSV documents to MongoDB collection context.
    mongo_db: PyMongo database instance (optional, not used for CSV but kept for consistency)
    """
    # Create a virtual collection from the CSV data
    if documents:
        collection_name = "csv_data"
        schema = {}
        for doc in documents[:5]:  # Sample first 5 docs for schema inference
            for key, value in doc.items():
                if key not in schema:
                    if isinstance(value, int):
                        schema[key] = "int"
                    elif isinstance(value, float):
                        schema[key] = "double"
                    elif isinstance(value, str):
                        # Check if it looks like a date
                        if re.match(r'\d{4}-\d{2}-\d{2}', str(value)):
                            schema[key] = "date"
                        else:
                            schema[key] = "string"
                    else:
                        schema[key] = "string"
        
        VIRTUAL_COLLECTIONS[collection_name] = {
            "schema": schema,
            "samples": documents[:5]  # Store sample documents
        }
        
        # Add CSV context to the user query
        enhanced_query = f"Using CSV data with documents like: {documents[:3]}\n\n{user_text}"
    else:
        enhanced_query = user_text
        collection_name = "csv_data"
    
    # Now handle as normal MongoDB query with the virtual collection
    result = handle_mongo(enhanced_query)
    
    # Add the virtual collection info to the result
    if "virtual_collections" not in result:
        result["virtual_collections"] = {}
    result["virtual_collections"][collection_name] = VIRTUAL_COLLECTIONS.get(collection_name, {})
    
    return result


def handle_mongo(user_text: str, mongo_db=None) -> Dict[str, Any]:
    """
    Entry point for MongoDB queries.
    - If text looks like MongoDB query, analyze it.
    - Otherwise, treat as natural-language and generate MongoDB query.
    - mongo_db: PyMongo database instance for user's MongoDB connection (optional)
    """
    if looks_like_mongo_query(user_text):
        return analyze_mongo_query(user_text, mongo_db=mongo_db)
    else:
        return generate_mongo_from_nl(user_text, mongo_db=mongo_db)
