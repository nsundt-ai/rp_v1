import requests
import streamlit as st
import pandas as pd
from io import StringIO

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

    # Scenario anchors for progress
    total_anchors = 0
    anchors_list = []
    try:
        sc = requests.get(f"{api_base}/scenarios").json()
        scenario = sc.get(det.get("scenario_id"), {})
        anchors_list = scenario.get("anchors", []) or []
        total_anchors = len(anchors_list)
    except Exception:
        pass

    # Conversation with anchor badges
    st.subheader("Conversation")
    conv_rows = []
    seen_anchors = set()
    for e in det.get("interaction_log", []) or []:
        anchor = e.get("anchor_id")
        if anchor:
            seen_anchors.add(anchor)
        conv_rows.append({
            "timestamp": e.get("timestamp"),
            "speaker": e.get("speaker"),
            "content": e.get("content"),
            "anchor": anchor or "",
        })
    st.table(conv_rows)

    # Anchor progress
    if total_anchors:
        st.info(f"Anchors completed: {len(seen_anchors)}/{total_anchors}  — required: {', '.join(anchors_list) if anchors_list else 'n/a'}")

    st.subheader("Evidence")
    ev = det.get("evidence", []) or []
    ev_rows = [{k: x.get(k) for k in ("timestamp","construct","strength","source")} for x in ev]
    st.table(ev_rows)

    cxa, cxb = st.columns(2)
    with cxa:
        if st.button("Download Conversation CSV"):
            df = pd.DataFrame(conv_rows)
            st.download_button("Save Conversation CSV", data=df.to_csv(index=False), file_name=f"conversation_{sid}.csv", mime="text/csv")
    with cxb:
        if st.button("Download Evidence CSV"):
            df = pd.DataFrame(ev_rows)
            st.download_button("Save Evidence CSV", data=df.to_csv(index=False), file_name=f"evidence_{sid}.csv", mime="text/csv")

    # Timeline chart
    if ev_rows:
        data_points = []
        for i, x in enumerate(ev):
            data_points.append({
                "turn": i,
                "construct": x.get("construct"),
                "strength": float(x.get("strength", 0.0)),
            })
        df = pd.DataFrame(data_points)
        if not df.empty:
            for construct in sorted(df["construct"].unique()):
                sub = df[df["construct"] == construct][["turn","strength"]].set_index("turn")
                st.line_chart(sub, height=150) 