from __future__ import annotations

from src.services.taxa_service import obter_taxa_selic_cdi
from src.services.validadores import inteiro_positivo, texto_obrigatorio, valor_nao_negativo, valor_positivo
from src.services.yfinance_client import buscar_ohlc


class Meta:
    """
    @brief Representa uma meta financeira usada nos cofrinhos do sistema.
    """

    def __init__(self, nome, valor_alvo, prazo_meses, taxa_anual=None, valor_atual=0, ativos_vinculados=None):
        """
        @brief Cria uma nova meta financeira.
        @param nome Nome da meta.
        @param valor_alvo Valor desejado da meta.
        @param prazo_meses Prazo em meses para atingir a meta.
        @param taxa_anual Taxa anual aplicada na projeção.
        @param valor_atual Valor já acumulado na meta.
        @param ativos_vinculados Ativos associados à meta.
        """
        self.nome = texto_obrigatorio(nome, "nome da meta")
        self.valor_alvo = valor_positivo(valor_alvo, "valor alvo")
        self.prazo_meses = inteiro_positivo(prazo_meses, "prazo em meses")
        self.valor_atual = valor_nao_negativo(valor_atual, "valor atual")
        self.ativos_vinculados = ativos_vinculados if ativos_vinculados is not None else []

        if taxa_anual is None:
            taxa_anual = obter_taxa_selic_cdi()
        self.taxa_anual = float(taxa_anual)

    def progresso(self):
        """
        @brief Calcula o percentual de avanço da meta.
        @return Percentual concluído da meta.
        """
        return round((self.valor_atual / self.valor_alvo) * 100, 2)

    @staticmethod
    def calcular_aporte_mensal_necessario(valor_alvo, prazo_meses, taxa_anual, valor_atual=0.0):
        """Calcula o aporte mensal necessário usando a mesma fórmula do cofrinho."""
        valor_restante = max(0.0, float(valor_alvo) - float(valor_atual))
        if valor_restante == 0:
            return 0.0

        prazo = inteiro_positivo(int(prazo_meses), "prazo em meses")
        taxa = float(taxa_anual if taxa_anual is not None else obter_taxa_selic_cdi())
        i = (1 + taxa) ** (1 / 12) - 1
        if i == 0:
            return round(valor_restante / prazo, 2)
        return round((valor_restante * i) / ((1 + i) ** prazo - 1), 2)

    def _taxa_mensal(self):
        return (1 + self.taxa_anual) ** (1 / 12) - 1

    def calcular_aporte_mensal(self):
        """
        @brief Calcula o aporte mensal necessário para concluir a meta.
        @return Valor mensal recomendado.
        """
        return self.calcular_aporte_mensal_necessario(
            self.valor_alvo,
            self.prazo_meses,
            self.taxa_anual,
            self.valor_atual,
        )

    def taxa_media_ativo(self, ticker: str):
        """
        @brief Estima a taxa média de um ativo vinculado à meta.
        @param ticker Código do ativo consultado.
        @return Taxa anual média estimada do ativo.
        """
        df = buscar_ohlc(ticker, periodo="6mo", intervalo="1d")
        if df is None or len(df) < 2:
            return self.taxa_anual

        inicio = df["Close"].iloc[0]
        fim = df["Close"].iloc[-1]
        retorno_total = (fim / inicio) - 1
        retorno_mensal = (1 + retorno_total) ** (1 / 6) - 1
        return retorno_mensal * 12

    def calcular_aporte_com_ativo(self, ticker: str):
        """
        @brief Calcula o aporte mensal considerando um ativo específico.
        @param ticker Código do ativo usado na projeção.
        @return Valor mensal recomendado com o ativo.
        """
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
        """
        @brief Serializa a meta para persistência.
        @return Dicionário com os dados da meta.
        """
        return {
            "nome": self.nome,
            "valor_alvo": self.valor_alvo,
            "prazo_meses": self.prazo_meses,
            "taxa_anual": self.taxa_anual,
            "valor_atual": self.valor_atual,
            "ativos_vinculados": self.ativos_vinculados,
        }

    @classmethod
    def from_dict(cls, data):
        """
        @brief Reconstrói uma meta a partir de dados persistidos.
        @param data Dicionário serializado da meta.
        @return Instância restaurada da meta.
        """
        ativos = data.get("ativos_vinculados", [])
        if not ativos and "ativo_vinculado" in data and data["ativo_vinculado"]:
            ativos = [data["ativo_vinculado"]]
            
        return cls(
            nome=data.get("nome", "Meta"),
            valor_alvo=data.get("valor_alvo", 0),
            prazo_meses=data.get("prazo_meses", 1),
            taxa_anual=data.get("taxa_anual"),
            valor_atual=data.get("valor_atual", 0),
            ativos_vinculados=ativos,
        )
