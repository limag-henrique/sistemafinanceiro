from __future__ import annotations

from src.services.taxa_service import obter_taxa_selic_cdi
from src.services.validadores import inteiro_positivo, texto_obrigatorio, valor_nao_negativo, valor_positivo
from src.services.yfinance_client import buscar_ohlc


class Meta:
    """Meta financeira usada nos cofrinhos do sistema."""

    def __init__(self, nome, valor_alvo, prazo_meses, taxa_anual=None, valor_atual=0, ativo_vinculado=None):
        self.nome = texto_obrigatorio(nome, "nome da meta")
        self.valor_alvo = valor_positivo(valor_alvo, "valor alvo")
        self.prazo_meses = inteiro_positivo(prazo_meses, "prazo em meses")
        self.valor_atual = valor_nao_negativo(valor_atual, "valor atual")
        self.ativo_vinculado = ativo_vinculado

        if taxa_anual is None:
            taxa_anual = obter_taxa_selic_cdi()
        self.taxa_anual = float(taxa_anual)

    def progresso(self):
        return round((self.valor_atual / self.valor_alvo) * 100, 2)

    def _taxa_mensal(self):
        return (1 + self.taxa_anual) ** (1 / 12) - 1

    def calcular_aporte_mensal(self):
        valor_restante = max(0.0, self.valor_alvo - self.valor_atual)
        if valor_restante == 0:
            return 0.0

        i = self._taxa_mensal()
        n = self.prazo_meses
        if i == 0:
            return round(valor_restante / n, 2)
        return round((valor_restante * i) / ((1 + i) ** n - 1), 2)

    def taxa_media_ativo(self, ticker: str):
        df = buscar_ohlc(ticker, periodo="6mo", intervalo="1d")
        if df is None or len(df) < 2:
            return self.taxa_anual

        inicio = df["Close"].iloc[0]
        fim = df["Close"].iloc[-1]
        retorno_total = (fim / inicio) - 1
        retorno_mensal = (1 + retorno_total) ** (1 / 6) - 1
        return retorno_mensal * 12

    def calcular_aporte_com_ativo(self, ticker: str):
        taxa_anual = self.taxa_media_ativo(ticker)
        valor_restante = max(0.0, self.valor_alvo - self.valor_atual)
        if valor_restante == 0:
            return 0.0

        i = (1 + taxa_anual) ** (1 / 12) - 1
        n = self.prazo_meses
        if i == 0:
            return round(valor_restante / n, 2)
        return round((valor_restante * i) / ((1 + i) ** n - 1), 2)

    def to_dict(self):
        return {
            "nome": self.nome,
            "valor_alvo": self.valor_alvo,
            "prazo_meses": self.prazo_meses,
            "taxa_anual": self.taxa_anual,
            "valor_atual": self.valor_atual,
            "ativo_vinculado": self.ativo_vinculado,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            nome=data.get("nome", "Meta"),
            valor_alvo=data.get("valor_alvo", 0),
            prazo_meses=data.get("prazo_meses", 1),
            taxa_anual=data.get("taxa_anual"),
            valor_atual=data.get("valor_atual", 0),
            ativo_vinculado=data.get("ativo_vinculado", None),
        )
