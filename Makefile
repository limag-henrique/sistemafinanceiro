VENV = .venv
PYTHON = $(VENV)/bin/python
PIP = $(PYTHON) -m pip

all: install

install:
	@echo "Criando ambiente virtual..."
	python3 -m venv $(VENV)

	@echo "Atualizando pip..."
	$(PIP) install --upgrade pip

	@echo "Instalando dependências..."
	$(PIP) install -r requirements.txt

	@echo "Instalação concluída!"

run:
	@echo "Iniciando aplicação..."
	$(PYTHON) -m streamlit run src/main.py

clean:
	rm -rf $(VENV)
	find . -type d -name "__pycache__" -exec rm -rf {} +
