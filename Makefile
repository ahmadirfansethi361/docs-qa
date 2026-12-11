.PHONY: install test lint eval eval-dense run docker

install:
	pip install -e ".[dev]"

test:
	pytest -q

lint:
	ruff check . && ruff format --check .

eval:
	python evals/run_eval.py

eval-dense:
	python evals/run_eval.py --dense

run:
	uvicorn docs_qa.service:app --reload --app-dir src

docker:
	docker build -t docs-qa . && docker run --rm -p 8000:8000 --env-file .env docs-qa
