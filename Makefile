.PHONY: install test migrate api
install:
	pip install -r requirements.txt
test:
	pytest -q
migrate:
	python scripts/migrate.py
api:
	uvicorn app.main:app --reload
