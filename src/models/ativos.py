from src.contratos.ativo import Ativo
from src.services.yfinance_client import buscar_preco_atual, buscar_historico_datas

class Acao(Ativo):
    def __init__(self, ticker, nome, quantidade, preco_compra, data_compra, plataforma="Não informada", operacao_usd=False):
        self.ticker = ticker
        self.nome = nome
        self.quantidade = quantidade
        self.preco_compra = preco_compra
        self.data_compra = data_compra
        self.plataforma = plataforma
        self.operacao_usd = operacao_usd

    def get_ticker(self) -> str:
        return self.ticker

    def get_nome(self) -> str:
        return self.nome

    def get_tipo(self) -> str:
        return "Ação"

    def preco_atual(self) -> float:
        preco = buscar_preco_atual(self.ticker)
        return preco if preco is not None else self.preco_compra

    def valor_mercado(self) -> float:
        return self.preco_atual() * self.quantidade

    def retorno_estimado(self, dias: int) -> float:
        return 0.10

    def historico_precos(self, inicio: str, fim: str) -> list[dict]:
        return buscar_historico_datas(self.ticker, inicio, fim)

    def to_dict(self) -> dict:
        return {
            "nome": self.nome,
            "ticker": self.ticker,
            "tipo": self.get_tipo(),
            "quantidade": self.quantidade,
            "preco_compra": self.preco_compra,
            "valor_investido": self.quantidade * self.preco_compra,
            "data_compra": self.data_compra,
            "plataforma": self.plataforma,
            "operacao_usd": self.operacao_usd
        }

    @classmethod
    def from_dict(cls, dados: dict) -> "Acao":
        return cls(
            ticker=dados.get("ticker", dados.get("nome")),
            nome=dados["nome"],
            quantidade=dados.get("quantidade", 1),
            preco_compra=dados.get("preco_compra", dados.get("valor_investido", 0)),
            data_compra=dados.get("data_compra", ""),
            plataforma=dados.get("plataforma", "Não informada"),
            operacao_usd=dados.get("operacao_usd", False)
        )

class FII(Ativo):
    def __init__(self, ticker, nome, quantidade, preco_compra, data_compra, plataforma="Não informada", operacao_usd=False):
        self.ticker = ticker
        self.nome = nome
        self.quantidade = quantidade
        self.preco_compra = preco_compra
        self.data_compra = data_compra
        self.plataforma = plataforma
        self.operacao_usd = operacao_usd

    def get_ticker(self) -> str:
        return self.ticker

    def get_nome(self) -> str:
        return self.nome

    def get_tipo(self) -> str:
        return "FII"

    def preco_atual(self) -> float:
        preco = buscar_preco_atual(self.ticker)
        return preco if preco is not None else self.preco_compra

    def valor_mercado(self) -> float:
        return self.preco_atual() * self.quantidade

    def retorno_estimado(self, dias: int) -> float:
        return 0.08

    def historico_precos(self, inicio: str, fim: str) -> list[dict]:
        return buscar_historico_datas(self.ticker, inicio, fim)

    def to_dict(self) -> dict:
        return {
            "nome": self.nome,
            "ticker": self.ticker,
            "tipo": self.get_tipo(),
            "quantidade": self.quantidade,
            "preco_compra": self.preco_compra,
            "valor_investido": self.quantidade * self.preco_compra,
            "data_compra": self.data_compra,
            "plataforma": self.plataforma,
            "operacao_usd": self.operacao_usd
        }

    @classmethod
    def from_dict(cls, dados: dict) -> "FII":
        return cls(
            ticker=dados.get("ticker", dados.get("nome")),
            nome=dados["nome"],
            quantidade=dados.get("quantidade", 1),
            preco_compra=dados.get("preco_compra", dados.get("valor_investido", 0)),
            data_compra=dados.get("data_compra", ""),
            plataforma=dados.get("plataforma", "Não informada"),
            operacao_usd=dados.get("operacao_usd", False)
        )

class RendaFixa(Ativo):
    def __init__(self, nome, quantidade, preco_compra, data_compra, taxa_anual=0.10,
                 plataforma="Não informada", is_custom=False, percentual_cdi=100.0,
                 prazo_meses=0, taxa_administracao=0.0, dias_resgate=0, banco=""):
        self.nome = nome
        self.quantidade = quantidade
        self.preco_compra = preco_compra
        self.data_compra = data_compra
        self.taxa_anual = taxa_anual
        self.plataforma = plataforma
        self.is_custom = is_custom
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
        from datetime import datetime
        try:
            data_c = datetime.strptime(self.data_compra, "%d/%m/%Y")
            dias_passados = (datetime.now() - data_c).days
        except ValueError:
            dias_passados = 0
            
        if dias_passados < 0:
            dias_passados = 0

        # Desconta taxa de administração da taxa efetiva
        taxa_efetiva = self.taxa_anual - (self.taxa_administracao / 100.0)
        if taxa_efetiva < 0:
            taxa_efetiva = 0
            
        taxa_diaria = (1 + taxa_efetiva) ** (1/365) - 1
        return self.preco_compra * ((1 + taxa_diaria) ** dias_passados)

    def valor_mercado(self) -> float:
        return self.preco_atual() * self.quantidade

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
            "valor_investido": self.quantidade * self.preco_compra,
            "data_compra": self.data_compra,
            "taxa_anual": self.taxa_anual,
            "plataforma": self.plataforma,
            "is_custom": self.is_custom,
            "percentual_cdi": self.percentual_cdi,
            "prazo_meses": self.prazo_meses,
            "taxa_administracao": self.taxa_administracao,
            "dias_resgate": self.dias_resgate,
            "banco": self.banco
        }

    @classmethod
    def from_dict(cls, dados: dict) -> "RendaFixa":
        return cls(
            nome=dados["nome"],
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
