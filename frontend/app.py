# frontend/app.py

import streamlit as st
import pandas as pd

from main import process

st.set_page_config(page_title="Querypls LangChain Pro", layout="wide")

st.title("Querypls LangChain – SQL + CSV Assistant")
st.caption("Backed by LangChain + llm7.io (OpenAI-compatible).")

st.markdown("### 1. (Optional) Upload CSV")
uploaded = st.file_uploader("Upload a CSV file if you want CSV/graph analysis", type=["csv"])

df = None
if uploaded is not None:
    df = pd.read_csv(uploaded)
    with st.expander("Preview uploaded CSV"):
        st.dataframe(df.head())

st.markdown("### 2. Ask your question")

default_prompt = "Write a SQL query that selects all customers who made a purchase in the last month and include name, email, and order amount."
user_msg = st.text_area("Enter natural language, SQL, or CSV analysis request:", value=default_prompt, height=100)

if st.button("Run"):
    if not user_msg.strip():
        st.error("Please enter a query.")
    else:
        result, meta = process(user_msg, df)

        st.markdown("## Result")

        # --- SQL side (dict with type='sql') ---
        if isinstance(result, dict) and result.get("type") == "sql":
            mode = result.get("mode")

            st.markdown(f"**SQL Mode:** `{mode}`")

            st.subheader("Detected Tables")
            st.write(result.get("tables") or "No tables detected")

            st.subheader("Table Schemas & Samples")
            st.code(result.get("schemas") or "No schema info", language="text")

            if mode == "generation":
                st.subheader("Generated SQL")
                st.code(result.get("generated_sql") or "", language="sql")
            elif mode == "analysis":
                st.subheader("SQL Analysis / Optimization")
                st.write(result.get("analysis") or "")

        # --- MongoDB side (dict with type='mongo') ---
        elif isinstance(result, dict) and result.get("type") == "mongo":
            mode = result.get("mode")

            st.markdown(f"**MongoDB Mode:** `{mode}`")

            st.subheader("Detected Collections")
            st.write(result.get("collections") or "No collections detected")

            # Show virtual collections if any
            virtual_cols = result.get("virtual_collections") or {}
            if virtual_cols:
                st.subheader("Virtual Collections (Inferred Schemas)")
                for coll_name, coll_data in virtual_cols.items():
                    with st.expander(f"Virtual Collection: {coll_name}"):
                        st.write("**Inferred Schema:**")
                        st.json(coll_data.get("schema", {}))
                        st.write("**Sample Documents:**")
                        st.json(coll_data.get("samples", [])[:3])  # Show first 3 samples

            if mode == "generation":
                st.subheader("Generated MongoDB Query")
                st.code(result.get("generated_query") or "", language="javascript")
            elif mode == "analysis":
                st.subheader("Original Query")
                st.code(result.get("original_input") or "", language="javascript")
                
                st.subheader("Optimized MongoDB Query")
                st.code(result.get("generated_query") or "", language="javascript")
                
                st.subheader("Analysis & Optimization Details")
                st.write(result.get("analysis") or "")

        # --- CSV side (figures / result / error) ---
        elif isinstance(result, dict) and ("figures" in result or "error" in result):
            if "error" in result and result["error"]:
                st.error(result["error"])

            figs = result.get("figures") or []
            if figs:
                st.subheader("Generated Graphs")
                for i, fig in enumerate(figs, start=1):
                    st.pyplot(fig)

            if result.get("result") is not None:
                st.subheader("Data Output")
                st.write(result["result"])

        # --- Fallback (plain text) ---
        else:
            st.write(result)

        st.subheader("Generated Query / Code")
        st.code(
            meta or "",
            language="sql" if isinstance(meta, str) and ("select" in meta.lower() or "from" in meta.lower()) else "javascript" if isinstance(meta, str) and ("db." in meta or "find" in meta.lower()) else "python"
        )
