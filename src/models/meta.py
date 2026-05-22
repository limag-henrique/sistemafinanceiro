class Meta:
    def __init__(self, nome, valor_alvo, prazo_meses, taxa_anual, valor_atual=0):
        if valor_alvo <= 0:
            raise ValueError("Valor alvo deve ser positivo")

        if prazo_meses <= 0:
            raise ValueError("Prazo deve ser positivo")

        self.nome = nome
        self.valor_alvo = float(valor_alvo)
        self.prazo_meses = int(prazo_meses)
        self.taxa_anual = float(taxa_anual)
        self.valor_atual = float(valor_atual)


    def progresso(self):
        return (self.valor_atual / self.valor_alvo) * 100

    def _taxa_mensal(self):
        return (1 + self.taxa_anual) ** (1/12) - 1

    def calcular_aporte_mensal(self):
        i = self._taxa_mensal()
        n = self.prazo_meses
        fv = self.valor_alvo

        if i == 0:
            return fv / n

        return (fv * i) / ((1 + i) ** n - 1)


    def to_dict(self):
        return {
            "nome": self.nome,
            "valor_alvo": self.valor_alvo,
            "prazo_meses": self.prazo_meses,
            "taxa_anual": self.taxa_anual,
            "valor_atual": self.valor_atual
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            nome=data["nome"],
            valor_alvo=data["valor_alvo"],
            prazo_meses=data["prazo_meses"],
            taxa_anual=data["taxa_anual"],
            valor_atual=data.get("valor_atual", 0)
        )
