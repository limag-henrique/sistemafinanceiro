from src.services.yfinance_client import buscar_ohlc
from src.services.taxa_service import obter_taxa_selic_cdi


class Meta:
    def __init__(
        self,
        nome,
        valor_alvo,
        prazo_meses,
        taxa_anual=None,
        valor_atual=0
    ):
        if valor_alvo <= 0:
            raise ValueError("Valor alvo deve ser positivo")

        if prazo_meses <= 0:
            raise ValueError("Prazo deve ser positivo")

        # Usa a taxa do módulo da Yasmin caso nenhuma seja informada
        if taxa_anual is None:
            taxa_anual = obter_taxa_selic_cdi()

        self.nome = nome
        self.valor_alvo = float(valor_alvo)
        self.prazo_meses = int(prazo_meses)
        self.taxa_anual = float(taxa_anual)
        self.valor_atual = float(valor_atual)

    def progresso(self):
        return (self.valor_atual / self.valor_alvo) * 100

    def _taxa_mensal(self):
        return (1 + self.taxa_anual) ** (1 / 12) - 1

    def calcular_aporte_mensal(self):
        i = self._taxa_mensal()
        n = self.prazo_meses
        fv = self.valor_alvo

        if i == 0:
            return fv / n

        return (fv * i) / ((1 + i) ** n - 1)

    def taxa_media_ativo(self, ticker: str):
        """
        Estima taxa anual média baseada no histórico do ativo.
        """

        df = buscar_ohlc(ticker, periodo="6mo", intervalo="1d")

        if df is None or len(df) < 2:
            return self.taxa_anual  # fallback seguro

        inicio = df["Close"].iloc[0]
        fim = df["Close"].iloc[-1]

        retorno_total = (fim / inicio) - 1

        meses = 6
        retorno_mensal = (1 + retorno_total) ** (1 / meses) - 1

        return retorno_mensal * 12  # anualizado

    def calcular_aporte_com_ativo(self, ticker: str):
        """
        Calcula aporte mensal usando retorno de mercado real.
        """

        taxa_anual = self.taxa_media_ativo(ticker)

        i = (1 + taxa_anual) ** (1 / 12) - 1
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
            taxa_anual=data.get("taxa_anual"),
            valor_atual=data.get("valor_atual", 0)
        )
