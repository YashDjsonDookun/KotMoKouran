.PHONY: install venv dev fetch parse serve-api serve-admin serve-pwa test lint clean k8s-build k8s-apply

VENV_DIR ?= .venv
PYTHON_SYS ?= python3
PYTHON ?= $(VENV_DIR)/bin/python
PIP ?= $(VENV_DIR)/bin/pip
NPM ?= npm

venv:
	@if [ ! -d "$(VENV_DIR)" ]; then \
		echo "Creating virtual environment..."; \
		$(PYTHON_SYS) -m venv $(VENV_DIR); \
	fi

install: venv
	$(PIP) install -e ".[dev]"
	cd ui-pwa && $(NPM) install

dev:
	./launch.sh dev

fetch: venv
	$(PYTHON) -m app fetch ceb

parse: venv
	$(PYTHON) -m app pipeline ceb

serve-api: venv
	$(PYTHON) -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload --reload-dir app

serve-admin: venv
	$(VENV_DIR)/bin/streamlit run ui-admin/streamlit_app/main.py --server.port 8501

serve-pwa:
	cd ui-pwa && $(NPM) run dev

test: venv
	$(PYTHON) -m pytest tests/ -v
	cd ui-pwa && $(NPM) test
	cd ui-pwa && npx playwright test

test-python: venv
	$(PYTHON) -m pytest tests/ -v

test-frontend:
	cd ui-pwa && $(NPM) test

test-e2e:
	cd ui-pwa && npx playwright test

lint: venv
	$(VENV_DIR)/bin/ruff check app/ tests/
	$(VENV_DIR)/bin/ruff format --check app/ tests/

format: venv
	$(VENV_DIR)/bin/ruff check --fix app/ tests/
	$(VENV_DIR)/bin/ruff format app/ tests/

# Set API_PUBLIC_URL to the URL browsers use to reach the API (e.g. http://api.kotmokouran.local)
k8s-build:
	docker build -t kotmokouran-api:latest --target api .
	docker build -t kotmokouran-admin:latest --target admin .
	docker build -t kotmokouran-pwa:latest --target pwa \
		--build-arg NEXT_PUBLIC_API_URL=$${API_PUBLIC_URL:-http://api.kotmokouran.local} .

k8s-apply:
	kubectl apply -k deploy/k8s/

clean:
	rm -rf __pycache__ .pytest_cache htmlcov .coverage
	find . -type d -name __pycache__ -exec rm -rf {} +
	rm -rf ui-pwa/.next ui-pwa/node_modules
	rm -rf $(VENV_DIR)
