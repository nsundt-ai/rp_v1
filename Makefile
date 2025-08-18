PY?=python3
VENV=.venv

.PHONY: venv install install-llm run backend frontend kill

venv:
	$(PY) -m venv $(VENV)
	. $(VENV)/bin/activate

install:
	. $(VENV)/bin/activate && pip install -r requirements.txt

install-llm:
	. $(VENV)/bin/activate && pip install -r requirements-llm.txt

run:
	. $(VENV)/bin/activate && streamlit run dashboard/app.py

backend:
	. $(VENV)/bin/activate && uvicorn app.main:app --host 127.0.0.1 --port 8000

frontend:
	. $(VENV)/bin/activate && streamlit run dashboard/app.py

kill:
	pkill -f "uvicorn app.main:app" || true 