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
        Fórmula de Juros Compostos para Aporte Mensal (PMT):
        PMT = V * [i / ((1 + i)^n - 1)]
        """
        # Modelo de Entrada: Valor alvo, prazo e taxa vinda do módulo da Yasmin
        valor_restante = self._valor_alvo - self._montante_atual
        if valor_restante <= 0:
            return 0.0

        # Converte Selic Anual para Taxa Mensal equivalente
        i = (1 + taxa_anual_selic/100)**(1/12) - 1
        n = self._prazo_meses

        if i == 0:
            return round(valor_restante / n, 2)

        # Implementação do cálculo de aporte necessário
        pmt = valor_restante * (i / ((1 + i)**n - 1))
        return round(pmt, 2)

    def obter_taxa_com_fallback(self, modulo_yasmin=None):
        """Integração com módulo externo e Programação Defensiva (E9)."""
        try:
            # Tenta obter a taxa em tempo real da API buscada pela Yasmin
            if modulo_yasmin:
                return modulo_yasmin.get_selic_atual()
            raise Exception("Módulo da Yasmin não disponível.")
        except Exception as e:
            # Fallback: Caso a API falhe, usa uma taxa padrão de segurança (10.75%)
            print(f"Erro ao obter taxa: {e}. Usando fallback (10.75% a.a.).")
            return 10.75

    def get_progresso(self):
        """US06: Percentual de conclusão da meta."""
        return round((self._montante_atual / self._valor_alvo) * 100, 2)
