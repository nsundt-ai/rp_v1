import requests
import streamlit as st

API_BASE_DEFAULT = "http://127.0.0.1:8000/api/v1"

st.set_page_config(page_title="Analysis", page_icon="📊")

api_base = st.session_state.get("api_base", API_BASE_DEFAULT)
api_base = st.text_input("API Base URL", value=api_base)
st.session_state["api_base"] = api_base

sid = st.text_input("Session ID", value=st.session_state.get("last_sid", ""))

if st.button("Evaluate Session", type="primary") and sid:
    try:
        resp = requests.post(f"{api_base}/sessions/{sid}/evaluate", json={"session_id": sid})
        resp.raise_for_status()
        res = resp.json()
        st.session_state["analysis"] = res
        st.success(res)
    except Exception as e:
        st.error(str(e))

if "analysis" in st.session_state:
    res = st.session_state["analysis"]
    st.subheader("Aspect Scores")
    aspects = res.get("details", {}).get("aspect_scores", {})
    if aspects:
        st.bar_chart(aspects)
    else:
        st.info("No aspect scores found.")

    suff = res.get("details", {}).get("sufficiency", {})
    if suff:
        st.subheader("Evidence Sufficiency")
        rows = [{"construct": k, "sufficient": bool(v)} for k, v in suff.items()]
        st.table(rows) 