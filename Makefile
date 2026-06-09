PYTHON ?= python
VENV ?= .venv

ifeq ($(OS),Windows_NT)
	VENV_PYTHON = $(VENV)/Scripts/python
else
	VENV_PYTHON = $(VENV)/bin/python
endif

.PHONY: all install run test clean docs docs-open

all: install

install:
	$(PYTHON) -m venv $(VENV)
	$(VENV_PYTHON) -m pip install --upgrade pip
	$(VENV_PYTHON) -m pip install -r requirements.txt

run:
	$(VENV_PYTHON) -m streamlit run src/app.py

test:
	$(VENV_PYTHON) -m pytest -q

clean:
	rm -rf $(VENV)
	find . -type d -name "__pycache__" -exec rm -rf {} +

docs:
	doxygen Doxyfile

docs-open: docs
	$(PYTHON) -c "import webbrowser, os; webbrowser.open('file://' + os.path.realpath('docs/html/index.html'))"
