import requests
import streamlit as st
import pandas as pd

API_BASE_DEFAULT = "http://127.0.0.1:8000/api/v1"

st.set_page_config(page_title="Comparison", page_icon="🧪", layout="wide")

api_base = st.session_state.get("api_base", API_BASE_DEFAULT)
api_base = st.text_input("API Base URL", value=api_base)
st.session_state["api_base"] = api_base

limit = st.slider("How many recent sessions?", min_value=1, max_value=50, value=10)

try:
    sessions = requests.get(f"{api_base}/sessions").json()[:limit]
except Exception as e:
    st.error(str(e))
    sessions = []

rows = []
for s in sessions:
    sid = s["id"]
    try:
        export = requests.get(f"{api_base}/export/session/{sid}").json()
        eval_ = export.get("evaluation") or {}
        aspects = (eval_.get("scores") or {}).get("aspects") or {}
        rows.append({"session": sid, **aspects})
    except Exception:
        continue

if rows:
    df = pd.DataFrame(rows).set_index("session")
    st.dataframe(df, use_container_width=True)
    st.bar_chart(df)
else:
    st.info("No comparable evaluations yet.") 