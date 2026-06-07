"""@file src/services/transacao_service.py
Camada de operações CRUD e agregação de receitas, despesas e metas.
"""

from __future__ import annotations

from src.exceptions import DominioError
from src.models.fluxo_caixa import GerenciadorFinanceiro
from src.models.despesa import Despesa
from src.models.receita import Receita
from src.services.storage_service import carregar_dados, salvar_dados


class TransacaoService:
    """Camada de aplicação para CRUD de receitas/despesas."""

    @staticmethod
    def _modelo(chave: str):
        if chave == "receitas":
            return Receita
        if chave == "despesas":
            return Despesa
        raise DominioError("Tipo de transação inválido.")

    @classmethod
    def listar_objetos(cls, chave: str) -> list:
        modelo = cls._modelo(chave)
        objetos = []
        for item in carregar_dados(chave):
            if isinstance(item, modelo):
                objetos.append(item)
            elif isinstance(item, dict):
                objetos.append(modelo.from_dict(item))
        return objetos

    @classmethod
    def listar_dicts(cls, chave: str) -> list[dict]:
        return [obj.to_dict() for obj in cls.listar_objetos(chave)]

    @classmethod
    def salvar_objetos(cls, chave: str, objetos: list) -> None:
        salvar_dados(chave, [obj.to_dict() if hasattr(obj, "to_dict") else obj for obj in objetos])

    @classmethod
    def adicionar(cls, chave: str, **dados) -> list[dict]:
        modelo = cls._modelo(chave)
        objetos = cls.listar_objetos(chave)
        objetos.append(modelo(**dados))
        cls.salvar_objetos(chave, objetos)
        return [obj.to_dict() for obj in objetos]

    @classmethod
    def atualizar(cls, chave: str, indice: int, **dados) -> list[dict]:
        modelo = cls._modelo(chave)
        objetos = cls.listar_objetos(chave)
        if indice < 0 or indice >= len(objetos):
            raise DominioError("Registro não encontrado para edição.")
        objetos[indice] = modelo(**dados)
        cls.salvar_objetos(chave, objetos)
        return [obj.to_dict() for obj in objetos]

    @classmethod
    def excluir(cls, chave: str, indice: int) -> list[dict]:
        objetos = cls.listar_objetos(chave)
        if indice < 0 or indice >= len(objetos):
            raise DominioError("Registro não encontrado para exclusão.")
        objetos.pop(indice)
        cls.salvar_objetos(chave, objetos)
        return [obj.to_dict() for obj in objetos]

    @staticmethod
    def gerar_fluxo_caixa() -> GerenciadorFinanceiro:
        transacoes = []
        transacoes.extend(TransacaoService.listar_objetos("receitas"))
        transacoes.extend(TransacaoService.listar_objetos("despesas"))
        return GerenciadorFinanceiro(transacoes)
