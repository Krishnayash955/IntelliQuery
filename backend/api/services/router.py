# api/services/router.py
"""
Very simple router that decides:

- "CSV"     -> for CSV/plot/dataframe type queries
- "MONGO"   -> for MongoDB queries
- "SQL_GEN" -> for SQL generation / analysis
"""

from dataclasses import dataclass
import re


@dataclass
class Router:
    def classify(self, message: str) -> str:
        msg = (message or "").lower()

        csv_keywords = [
            "csv",
            "dataframe",
            "plot",
            "chart",
            "graph",
            "visualize",
            "visualise",
            "histogram",
            "bar chart",
            "scatter",
        ]

        mongo_keywords = [
            "mongo",
            "mongodb",
            "document",
            "collection",
            "nosql",
            "aggregate",
            "$lookup",
            "$match",
            "$group",
            "$unwind",
            "$project",
            "$sort",
            "$limit",
            "$skip",
            "db.",
            ".find(",
            ".findone",
        ]

        has_csv = any(kw in msg for kw in csv_keywords)
        has_mongo = any(kw in msg for kw in mongo_keywords)
        
        # Also check for MongoDB query patterns (e.g., db.collection_name)
        is_mongo_pattern = bool(re.search(r'db\.\w+\.(find|aggregate|insert|update|delete)', msg))

        # If both CSV and MongoDB mentioned, prioritize MongoDB for conversion/analysis
        if has_mongo or is_mongo_pattern:
            return "MONGO"
        elif has_csv:
            return "CSV"

        return "SQL_GEN"
