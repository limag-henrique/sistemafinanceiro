import math

class MetaFinanceira:
    def __init__(self, nome: str, valor_alvo: float, prazo_meses: int):
        if valor_alvo <= 0 or prazo_meses <= 0:
            raise ValueError("Valor alvo e prazo devem ser positivos.")
            
        self._nome = nome
        self._valor_alvo = valor_alvo
        self._prazo_meses = prazo_meses
        self._montante_atual = 0.0

    def adicionar_aporte(self, valor: float):
        if valor > 0:
            self._montante_atual += valor

    def calcular_aporte_mensal(self, taxa_anual_selic: float):
        """
        Calcula quanto precisa depositar por mês pra bater a meta.
        Usa a fórmula de juros compostos pra aporte mensal (PMT):
        PMT = V * [i / ((1 + i)^n - 1)]
        """
        valor_restante = self._valor_alvo - self._montante_atual
        if valor_restante <= 0:
            return 0.0

        # Converte a Selic anual pra taxa mensal
        i = (1 + taxa_anual_selic/100)**(1/12) - 1
        n = self._prazo_meses

        if i == 0:
            return round(valor_restante / n, 2)

        # Calcula o aporte necessário
        pmt = valor_restante * (i / ((1 + i)**n - 1))
        return round(pmt, 2)

    def obter_taxa_com_fallback(self, modulo_yasmin=None):
        """Tenta pegar a taxa da API. Se falhar, usa 10.75% como padrão."""
        try:
            if modulo_yasmin:
                return modulo_yasmin.get_selic_atual()
            raise Exception("Módulo externo não disponível.")
        except Exception as e:
            print(f"Erro ao pegar a taxa: {e}. Usando taxa padrão (10.75% a.a.).")
            return 10.75

    def get_progresso(self):
        """Retorna quanto da meta já foi completado, em porcentagem."""
        return round((self._montante_atual / self._valor_alvo) * 100, 2)
