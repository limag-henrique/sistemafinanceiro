"""@file src/services/persistencia.py
Persistência local simples de dados financeiros usados pelo sistema.
"""

import json
import os


class Persistencia:

    @staticmethod
    def salvar(nome_arquivo, dados):
        os.makedirs("src/data", exist_ok=True)

        with open(f"src/data/{nome_arquivo}", "w", encoding="utf-8") as arquivo:
            json.dump(dados, arquivo, indent=4, ensure_ascii=False)

    @staticmethod
    def carregar(nome_arquivo):
        caminho = f"src/data/{nome_arquivo}"

        if not os.path.exists(caminho):
            return []

        with open(caminho, "r", encoding="utf-8") as arquivo:
            return json.load(arquivo)
