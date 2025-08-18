import streamlit as st
import requests
import json
import sys
import subprocess
import time

API_BASE_DEFAULT = "http://127.0.0.1:8000/api/v1"


def ping_backend(api_base: str, timeout_s: float = 0.5) -> bool:
    try:
        r = requests.get(f"{api_base}/scenarios", timeout=timeout_s)
        return r.status_code == 200
    except Exception:
        return False


def ensure_backend_running(api_base: str) -> tuple[bool, str]:
    if ping_backend(api_base):
        return True, "Backend is running"

    try:
        if "backend_proc" not in st.session_state or st.session_state["backend_proc"] is None:
            proc = subprocess.Popen([
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                "8000",
            ])
            st.session_state["backend_proc"] = proc
        for _ in range(20):
            if ping_backend(api_base, timeout_s=0.25):
                return True, "Backend started"
            time.sleep(0.25)
        return False, "Timed out waiting for backend"
    except FileNotFoundError:
        return False, "uvicorn not found in this environment. Run: pip install uvicorn[standard]"
    except Exception as e:
        return False, f"Failed to start backend: {e}"


st.set_page_config(page_title="Research Dashboard", page_icon="🔬", layout="wide")

st.title("🔬 Educational Assessment Research Platform - MVP")

with st.sidebar:
    st.header("Backend")
    use_auto = st.checkbox("Auto-start backend", value=True)
    # Share API base with pages
    api_base = st.text_input("API Base URL", st.session_state.get("api_base", API_BASE_DEFAULT))
    st.session_state["api_base"] = api_base

    status_placeholder = st.empty()
    if use_auto:
        ok, msg = ensure_backend_running(api_base)
        status_placeholder.info(msg if ok else f"⚠️ {msg}")
    else:
        status_placeholder.info("Auto-start disabled")

    st.markdown("---")
    st.header("Pages")
    st.markdown("- Configuration\n- Live Monitor\n- Analysis\n- Comparison")

    with st.expander("LLM quick config"):
        q_task = st.text_input("Task", key="qc_task", value="agent_reply")
        q_provider = st.selectbox("Provider", ["openai", "anthropic", "vertex", ""], index=0, key="qc_provider")
        q_model = st.text_input("Model", key="qc_model", value="")
        q_params = st.text_area("Params (JSON)", key="qc_params", value=json.dumps({"temperature": 0.7, "max_tokens": 256}, indent=2))
        cqa, cqb = st.columns(2)
        with cqa:
            if st.button("Save", key="qc_save"):
                try:
                    payload = {"task": q_task, "provider": q_provider, "model": q_model, "params": json.loads(q_params or "{}")}
                    r = requests.post(f"{api_base}/providers/config", json=payload)
                    r.raise_for_status()
                    st.success("Saved")
                except Exception as e:
                    st.error(str(e))
        with cqb:
            if st.button("Show All", key="qc_show"):
                try:
                    r = requests.get(f"{api_base}/providers/config")
                    r.raise_for_status()
                    st.json(r.json())
                except Exception as e:
                    st.error(str(e))

st.subheader("Start Session")
col1, col2 = st.columns(2)
with col1:
    participant_id = st.text_input("Participant ID", value="demo_user")
    scenario_id = st.text_input("Scenario ID", value="business_stakeholder_negotiation_v1")
with col2:
    config_json = st.text_area("Optional Config (JSON)", value="{}")
    auto_agent = st.selectbox("Auto-reply agent (optional)", ["", "project_manager", "stakeholder"], index=0)

if st.button("Start Session", type="primary"):
    try:
        cfg = json.loads(config_json) if config_json else {}
        if auto_agent:
            cfg["auto_reply_agent"] = auto_agent
        resp = requests.post(f"{api_base}/sessions/start", json={
            "participant_id": participant_id,
            "scenario_id": scenario_id,
            "config": cfg,
        })
        resp.raise_for_status()
        st.session_state["session"] = resp.json()
        st.session_state["last_sid"] = resp.json().get("session_id")
        st.success(resp.json())
    except Exception as e:
        st.error(str(e))

st.divider()

st.subheader("Interact")
if "session" in st.session_state:
    sid = st.session_state["session"]["session_id"]
    speaker = st.selectbox("Speaker", ["learner", "project_manager", "stakeholder"])
    content = st.text_area("Content")
    if st.button("Send Turn"):
        try:
            resp = requests.post(f"{api_base}/sessions/{sid}/interact", json={
                "session_id": sid,
                "speaker": speaker,
                "content": content,
            })
            st.write(resp.json())
        except Exception as e:
            st.error(str(e))

    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("Get Status"):
            try:
                resp = requests.get(f"{api_base}/sessions/{sid}/status")
                st.write(resp.json())
            except Exception as e:
                st.error(str(e))
    with c2:
        if st.button("Evaluate", type="primary"):
            try:
                resp = requests.post(f"{api_base}/sessions/{sid}/evaluate", json={"session_id": sid})
                st.success(resp.json())
            except Exception as e:
                st.error(str(e))
    with c3:
        if st.button("Export Session"):
            try:
                resp = requests.get(f"{api_base}/export/session/{sid}")
                st.json(resp.json())
            except Exception as e:
                st.error(str(e))

    st.markdown("---")
    ar_cols = st.columns(3)
    with ar_cols[0]:
        ar_agent = st.selectbox("Agent to reply now", ["project_manager", "stakeholder"], index=0)
    with ar_cols[1]:
        ar_temp = st.number_input("Temp", min_value=0.0, max_value=2.0, value=0.7, step=0.1)
    with ar_cols[2]:
        ar_max = st.number_input("Max tokens", min_value=1, max_value=4000, value=256, step=16)
    if st.button("Agent Reply Now"):
        try:
            payload = {"session_id": sid, "agent_id": ar_agent, "params": {"temperature": ar_temp, "max_tokens": int(ar_max)}}
            resp = requests.post(f"{api_base}/sessions/{sid}/agent-reply", json=payload)
            resp.raise_for_status()
            st.success(resp.json())
        except Exception as e:
            st.error(str(e))

else:
    st.info("Start a session first.")

st.divider()

st.subheader("Live Sessions")
try:
    sessions = requests.get(f"{api_base}/sessions").json()
    st.dataframe(sessions, use_container_width=True)
except Exception:
    st.info("No sessions yet or backend unavailable.") 