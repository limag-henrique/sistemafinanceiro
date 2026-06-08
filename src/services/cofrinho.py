"""@file src/services/cofrinho.py
Auxílio para cálculos de cofrinho e aporte mensal em metas financeiras.
"""

from src.models.meta import Meta
from src.services.taxa_service import obter_taxa_selic_cdi


class Cofrinho:

    @staticmethod
    def obter_taxa():
        try:
            return float(obter_taxa_selic_cdi())
        except Exception:
            return 0.14

    @staticmethod
    def calcular_aporte_mensal(valor_alvo, prazo_meses, taxa_anual=None):
        taxa = taxa_anual if taxa_anual is not None else Cofrinho.obter_taxa()
        return Meta.calcular_aporte_mensal_necessario(valor_alvo, prazo_meses, taxa, 0.0)
