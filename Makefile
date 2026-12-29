PY=.venv/bin/python
setup:
	python3 -m venv .venv
	$(PY) -m pip install -r requirements-dev.txt
run:
	$(PY) -m uvicorn main:app --host 127.0.0.1 --port 8765 --no-proxy-headers
test:
	$(PY) -m pytest -q
bench:
	$(PY) benchmark.py
