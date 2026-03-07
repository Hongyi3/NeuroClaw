PYTHON ?= python

.PHONY: list show catalog validate test

list:
	$(PYTHON) clawneuro.py list

show:
	@echo "Usage: make show SKILL=<skill-name>"
	$(PYTHON) clawneuro.py show $(SKILL)

catalog:
	$(PYTHON) scripts/generate_catalog.py

validate:
	$(PYTHON) scripts/validate_scaffold.py

test:
	$(PYTHON) -m pytest -q
