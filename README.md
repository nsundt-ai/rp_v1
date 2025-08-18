# Educational Assessment Research Platform (Phase 1)

Quickstart

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# optional LLM SDKs
pip install -r requirements-llm.txt

# add keys in .env (OPENAI_API_KEY / ANTHROPIC_API_KEY / Vertex)

# one-command run (auto-starts backend)
streamlit run dashboard/app.py
```

Make targets

```bash
make venv
make install
make install-llm
make run        # streamlit
make backend    # uvicorn
make kill       # free port 8000
```

Notes
- Per-task LLM configuration lives under `data/configs/llm_config.json` and can be managed in the UI (Configuration page) or via API.
- Providers: OpenAI, Anthropic, Vertex. Agent replies and evaluation honor per-task provider/model/params if set.
- Data persists in `data/` (SQLite). 