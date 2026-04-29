class MetaFinanceira:
    def __init__(self, nome, valor_alvo, prazo_meses):
        self.nome = nome
        self.valor_alvo = valor_alvo
        self.prazo_meses = prazo_meses
        self.valor_acumulado = 0.0

    def calcular_aporte_mensal(self, taxa_selic_anual):
        """Fórmula de juros compostos para atingir o valor alvo."""
        try:
            # Converte taxa anual para mensal
            taxa_mensal = (1 + taxa_selic_anual/100)**(1/12) - 1
            if taxa_mensal <= 0: 
                return self.valor_alvo / self.prazo_meses
            
            # Fórmula: PMT = V * [i / ((1 + i)^n - 1)]
            aporte = self.valor_alvo * (taxa_mensal / ((1 + taxa_mensal)**self.prazo_meses - 1))
            return round(aporte, 2)
        except Exception:
            # Fallback (E9): Se a taxa vier errada ou falhar, usa 10% padrão
            return self.calcular_aporte_mensal(10.0) 
