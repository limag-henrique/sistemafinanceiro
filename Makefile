VENV = .venv
PYTHON = $(VENV)/Scripts/python
PIP = $(PYTHON) -m pip

all: install

install:
	@echo "Criando ambiente virtual..."
	python -m venv $(VENV)

	@echo "Atualizando pip..."
	$(PIP) install --upgrade pip

	@echo "Instalando dependências..."
	$(PIP) install -r requirements.txt

	@echo "Pronto!"

run:
	@echo "Abrindo o sistema..."
	$(PYTHON) -m streamlit run src/app.py

clean:
	rm -rf $(VENV)
	find . -type d -name "__pycache__" -exec rm -rf {} +