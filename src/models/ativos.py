from __future__ import annotations

from datetime import datetime

from src.contratos.ativo import Ativo
from src.services.validadores import normalizar_data, texto_obrigatorio, ticker_valido, valor_positivo
from src.services.yfinance_client import buscar_historico_datas, buscar_preco_atual


class AtivoNegociavel(Ativo):
    """Base reutilizável para ativos com ticker e marcação a mercado."""

    TIPO = "Ativo"
    RETORNO_PADRAO = 0.10

    def __init__(self, ticker, nome, quantidade, preco_compra, data_compra, plataforma="Não informada", operacao_usd=False, valor_pago=None):
        self.ticker = ticker_valido(ticker)
        self.nome = texto_obrigatorio(nome or self.ticker, "nome do ativo")
        self.quantidade = valor_positivo(quantidade, "quantidade")
        self.preco_compra = valor_positivo(preco_compra, "preço de compra")
        self.data_compra = normalizar_data(data_compra, "data de compra")
        self.plataforma = plataforma or "Não informada"
        self.operacao_usd = bool(operacao_usd)
        self.valor_pago = valor_pago

    def get_ticker(self) -> str:
        return self.ticker

    def get_nome(self) -> str:
        return self.nome

    def get_tipo(self) -> str:
        return self.TIPO

    def preco_atual(self) -> float:
        preco = buscar_preco_atual(self.ticker)
        return preco if preco is not None and preco > 0 else self.preco_compra

    def valor_mercado(self) -> float:
        return round(self.preco_atual() * self.quantidade, 2)

    def retorno_estimado(self, dias: int) -> float:
        return self.RETORNO_PADRAO

    def historico_precos(self, inicio: str, fim: str) -> list[dict]:
        return buscar_historico_datas(self.ticker, inicio, fim)

    def to_dict(self) -> dict:
        return {
            "nome": self.nome,
            "ticker": self.ticker,
            "tipo": self.get_tipo(),
            "quantidade": self.quantidade,
            "preco_compra": self.preco_compra,
            "valor_investido": self.valor_pago if self.operacao_usd and self.valor_pago is not None else round(self.quantidade * self.preco_compra, 2),
            "valor_pago": self.valor_pago,
            "data_compra": self.data_compra,
            "plataforma": self.plataforma,
            "operacao_usd": self.operacao_usd,
            "status": "Ativo",
        }

    @classmethod
    def from_dict(cls, dados: dict):
        return cls(
            ticker=dados.get("ticker", dados.get("nome", "")),
            nome=dados.get("nome", dados.get("ticker", "")),
            quantidade=dados.get("quantidade", 1),
            preco_compra=dados.get("preco_compra", dados.get("valor_investido", 0)),
            data_compra=dados.get("data_compra", ""),
            plataforma=dados.get("plataforma", "Não informada"),
            operacao_usd=dados.get("operacao_usd", False),
            valor_pago=dados.get("valor_pago")
        )


class Acao(AtivoNegociavel):
    TIPO = "Ação"
    RETORNO_PADRAO = 0.10


class FII(AtivoNegociavel):
    TIPO = "FII"
    RETORNO_PADRAO = 0.08


class RendaFixa(Ativo):
    """Ativo de renda fixa com marcação por juros compostos."""

    def __init__(self, nome, quantidade, preco_compra, data_compra, taxa_anual=0.10,
                 plataforma="Não informada", is_custom=False, percentual_cdi=100.0,
                 prazo_meses=0, taxa_administracao=0.0, dias_resgate=0, banco=""):
        self.nome = texto_obrigatorio(nome, "nome do ativo")
        self.quantidade = valor_positivo(quantidade, "quantidade")
        self.preco_compra = valor_positivo(preco_compra, "preço de compra")
        self.data_compra = normalizar_data(data_compra, "data de compra")
        self.taxa_anual = float(taxa_anual)
        if self.taxa_anual < -1:
            self.taxa_anual = -1
        self.plataforma = plataforma or "Não informada"
        self.is_custom = bool(is_custom)
        self.percentual_cdi = percentual_cdi
        self.prazo_meses = prazo_meses
        self.taxa_administracao = taxa_administracao
        self.dias_resgate = dias_resgate
        self.banco = banco
    def get_ticker(self) -> str:
        return self.nome

    def get_nome(self) -> str:
        return self.nome

    def get_tipo(self) -> str:
        return "Renda Fixa"

    def preco_atual(self) -> float:
        try:
            data_c = datetime.strptime(self.data_compra, "%Y-%m-%d")
            dias_passados = (datetime.now() - data_c).days
        except ValueError:
            dias_passados = 0

        dias_passados = max(0, dias_passados)

        # Desconta taxa de administração da taxa efetiva
        taxa_efetiva = self.taxa_anual - (self.taxa_administracao / 100.0)
        if taxa_efetiva < 0:
            taxa_efetiva = 0
            
        taxa_diaria = (1 + taxa_efetiva) ** (1/365) - 1
        return round(self.preco_compra * ((1 + taxa_diaria) ** dias_passados), 2)

    def valor_mercado(self) -> float:
        return round(self.preco_atual() * self.quantidade, 2)

    def retorno_estimado(self, dias: int) -> float:
        return self.taxa_anual

    def historico_precos(self, inicio: str, fim: str) -> list[dict]:
        return []

    def to_dict(self) -> dict:
        return {
            "nome": self.nome,
            "tipo": self.get_tipo(),
            "quantidade": self.quantidade,
            "preco_compra": self.preco_compra,
            "valor_investido": round(self.quantidade * self.preco_compra, 2),
            "data_compra": self.data_compra,
            "taxa_anual": self.taxa_anual,
            "plataforma": self.plataforma,
            "is_custom": self.is_custom,
            "percentual_cdi": self.percentual_cdi,
            "prazo_meses": self.prazo_meses,
            "taxa_administracao": self.taxa_administracao,
            "dias_resgate": self.dias_resgate,
            "banco": self.banco,
            "status": "Ativo",
        }

    @classmethod
    def from_dict(cls, dados: dict) -> "RendaFixa":
        return cls(
            nome=dados.get("nome", "Renda Fixa"),
            quantidade=dados.get("quantidade", 1),
            preco_compra=dados.get("preco_compra", dados.get("valor_investido", 0)),
            data_compra=dados.get("data_compra", ""),
            taxa_anual=dados.get("taxa_anual", 0.10),
            plataforma=dados.get("plataforma", "Não informada"),
            is_custom=dados.get("is_custom", True),
            percentual_cdi=dados.get("percentual_cdi", 100.0),
            prazo_meses=dados.get("prazo_meses", 0),
            taxa_administracao=dados.get("taxa_administracao", 0.0),
            dias_resgate=dados.get("dias_resgate", 0),
            banco=dados.get("banco", "")
        )
