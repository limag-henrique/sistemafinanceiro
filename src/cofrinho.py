class MetaFinanceira:
    def __init__(self, nome: str, valor_alvo: float, prazo_meses: int):
        # Validação básica de entrada [1]
        if valor_alvo <= 0 or prazo_meses <= 0:
            raise ValueError("Valor alvo e prazo devem ser positivos.")
            
        self._nome = nome
        self._valor_alvo = valor_alvo
        self._prazo_meses = prazo_meses
        self._valor_acumulado = 0.0

    def depositar(self, valor: float):
        if valor > 0:
            self._valor_acumulado += valor

    def calcular_aporte_mensal(self, taxa_anual: float):
        """
        Implementa a fórmula de juros compostos para o aporte mensal (PMT) [1].
        PMT = V * [i / ((1 + i)^n - 1)]
        """
        try:
            # Conversão de taxa anual para mensal (taxa equivalente)
            taxa_mensal = (1 + taxa_anual/100)**(1/12) - 1
            
            if taxa_mensal <= 0:
                return (self._valor_alvo - self._valor_acumulado) / self._prazo_meses
            
            # Cálculo do PMT (Aporte Mensal Necessário)
            falta = self._valor_alvo - self._valor_acumulado
            pmt = falta * (taxa_mensal / ((1 + taxa_mensal)**self._prazo_meses - 1))
            return round(pmt, 2)
            
        except Exception:
            # Fallback (E9): Caso o cálculo falhe, assume taxa padrão de 10% [1, 3]
            print("Erro no cálculo. Usando taxa fallback de 10% a.a.")
            return self.calcular_aporte_mensal(10.0)

    def status_progresso(self):
        """Retorna o percentual concluído da meta [1]."""
        return round((self._valor_acumulado / self._valor_alvo) * 100, 2)
