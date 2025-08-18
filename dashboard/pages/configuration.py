import json
import requests
import streamlit as st

API_BASE_DEFAULT = "http://127.0.0.1:8000/api/v1"

st.set_page_config(page_title="Configuration", page_icon="⚙️")

# Shared API base
api_base = st.session_state.get("api_base", API_BASE_DEFAULT)
api_base = st.text_input("API Base URL", value=api_base)
st.session_state["api_base"] = api_base

st.header("LLM Task Configurations")

cols = st.columns(3)
with cols[0]:
    task = st.text_input("Task", value="agent_reply")
with cols[1]:
    provider = st.selectbox("Provider", options=["openai", "anthropic", "vertex", ""], index=0)
with cols[2]:
    model = st.text_input("Model", value="")

params = st.text_area("Params (JSON)", value=json.dumps({"temperature": 0.7, "max_tokens": 256}, indent=2))

c1, c2 = st.columns(2)
with c1:
    if st.button("Save Config", type="primary"):
        try:
            payload = {"task": task, "provider": provider, "model": model, "params": json.loads(params or "{}")}
            r = requests.post(f"{api_base}/providers/config", json=payload)
            r.raise_for_status()
            st.success(r.json())
        except Exception as e:
            st.error(str(e))
with c2:
    if st.button("Refresh All"):
        try:
            r = requests.get(f"{api_base}/providers/config")
            r.raise_for_status()
            st.json(r.json())
        except Exception as e:
            st.error(str(e))

st.subheader("Test Complete")
msg = st.text_area("Test prompt", value="Say hello and include your model name.")
if st.button("Run Test"):
    try:
        payload = {
            "task": task or None,
            "provider": provider or None,
            "model": model or None,
            "params": json.loads(params or "{}"),
            "messages": [
                {"role": "user", "content": msg or "Hello"}
            ],
        }
        r = requests.post(f"{api_base}/providers/test-complete", json=payload)
        r.raise_for_status()
        st.json(r.json())
    except Exception as e:
        st.error(str(e)) 