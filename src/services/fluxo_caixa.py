"""@file src/services/fluxo_caixa.py
Compatibilidade e utilidades para cálculo de fluxo de caixa no sistema.
"""

"""Compatibilidade com imports antigos do fluxo de caixa."""

from src.models.fluxo_caixa import GerenciadorFinanceiro


class FluxoCaixa:
    """Funções estáticas para cálculos simples a partir de listas de objetos."""

    @staticmethod
    def _valor(item):
        valor = getattr(item, "valor", 0)
        return valor() if callable(valor) else float(valor)

    @staticmethod
    def calcular_total_receitas(receitas):
        return round(sum(FluxoCaixa._valor(r) for r in receitas), 2)

    @staticmethod
    def calcular_total_despesas(despesas):
        return round(sum(FluxoCaixa._valor(d) for d in despesas), 2)

    @staticmethod
    def calcular_balanco(receitas, despesas):
        return round(FluxoCaixa.calcular_total_receitas(receitas) - FluxoCaixa.calcular_total_despesas(despesas), 2)

    @staticmethod
    def saldo_disponivel_aporte(receitas, despesas):
        saldo = FluxoCaixa.calcular_balanco(receitas, despesas)
        return round(max(0.0, saldo) * 0.20, 2)
