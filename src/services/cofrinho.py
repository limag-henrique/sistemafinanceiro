"""@file src/services/cofrinho.py
Auxílio para cálculos de cofrinho e aporte mensal em metas financeiras.
"""


class Cofrinho:

    @staticmethod
    def obter_taxa():
        try:
            taxa = 0.14
            return taxa

        except Exception:
            return 0.14

    @staticmethod
    def calcular_aporte_mensal(valor_alvo, prazo_meses, taxa_anual):
        taxa_mensal = taxa_anual / 12

        if taxa_mensal == 0:
            return valor_alvo / prazo_meses

        aporte = valor_alvo * taxa_mensal / ((1 + taxa_mensal) ** prazo_meses - 1)

        return aporte
