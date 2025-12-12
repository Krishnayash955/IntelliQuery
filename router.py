# router.py
"""
Very simple router that decides:

- "CSV"     -> for CSV/plot/dataframe type queries
- "SQL_GEN" -> everything else (SQL generation / analysis)
"""

from dataclasses import dataclass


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

        if any(kw in msg for kw in csv_keywords):
            return "CSV"

        return "SQL_GEN"
