import requests
import streamlit as st

API_BASE_DEFAULT = "http://127.0.0.1:8000/api/v1"

st.set_page_config(page_title="Live Monitor", page_icon="📡", layout="wide")

api_base = st.session_state.get("api_base", API_BASE_DEFAULT)
api_base = st.text_input("API Base URL", value=api_base)
st.session_state["api_base"] = api_base

st.header("Recent Sessions")
try:
    sessions = requests.get(f"{api_base}/sessions").json()
    st.dataframe(sessions, use_container_width=True)
except Exception as e:
    st.info(f"Backend not reachable: {e}")

sid = st.text_input("Session ID to inspect", value=(sessions[0]["id"] if sessions else ""))

c1, c2 = st.columns(2)
with c1:
    if st.button("Load Session Detail") and sid:
        try:
            data = requests.get(f"{api_base}/sessions/{sid}/detail").json()
            st.session_state["detail"] = data
        except Exception as e:
            st.error(str(e))

with c2:
    if st.button("Export Session JSON") and sid:
        try:
            data = requests.get(f"{api_base}/export/session/{sid}").json()
            st.json(data)
        except Exception as e:
            st.error(str(e))

if "detail" in st.session_state:
    det = st.session_state["detail"]
    st.subheader("Conversation")
    st.table([{k: e.get(k) for k in ("timestamp","speaker","content","anchor_id")} for e in det.get("interaction_log", [])])

    st.subheader("Evidence")
    ev = det.get("evidence", []) or []
    rows = [{k: x.get(k) for k in ("timestamp","construct","strength","source")} for x in ev]
    st.table(rows) 