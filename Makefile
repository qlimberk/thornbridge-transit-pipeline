.PHONY: setup skeleton test lint features

setup:
	pip install -e ".[dev]"

skeleton:
	python -m src.ingest --months 2025-01
	python -m src.validate --months 2025-01

test:
	ruff check .
	pytest -v

features:
	.\.venv\Scripts\python.exe -m src.features