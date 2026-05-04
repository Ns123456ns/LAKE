.PHONY: test lint typecheck eval-quick

test:
	PYTHONPATH=agentcore-be/src python -m unittest discover -s agentcore-be/tests

lint:
	python -m ruff check agentcore-be/src agentcore-be/tests

typecheck:
	python -m mypy agentcore-be/src

eval-quick:
	PYTHONPATH=agentcore-be/src python -m eval.runner --quick

