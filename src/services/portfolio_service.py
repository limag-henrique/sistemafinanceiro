from __future__ import annotations

from datetime import datetime, timedelta
from typing import Iterable

from src.exceptions import ValidacaoError
from src.services.validadores import ticker_valido, valor_nao_negativo, valor_positivo
from src.services.yfinance_client import buscar_precos_multiplos


class PortfolioService:
    """Serviço de carteira para marcação a mercado e saneamento de registros."""

    @staticmethod
    def normalizar_investimento(item) -> dict:
        dados = item.to_dict() if hasattr(item, "to_dict") else dict(item)
        dados.setdefault("nome", dados.get("ticker", "Ativo"))
        dados.setdefault("tipo", "Outro")
        dados.setdefault("quantidade", 0.0)
        dados.setdefault("preco_compra", 0.0)
        dados.setdefault("valor_investido", float(dados.get("quantidade", 0) or 0) * float(dados.get("preco_compra", 0) or 0))
        dados.setdefault("data_compra", "")
        dados.setdefault("plataforma", "Não informada")
        dados.setdefault("status", "Ativo")
        dados.setdefault("operacao_usd", False)
        dados.setdefault("is_custom", False)
        return dados

    @staticmethod
    def extrair_tickers_cotacao(investimentos: Iterable[dict]) -> list[str]:
        tickers: list[str] = []
        for inv in investimentos:
            if inv.get("is_custom"):
                continue
            nome = str(inv.get("ticker") or inv.get("nome") or "").strip().upper()
            if not nome:
                continue
            try:
                if inv.get("operacao_usd"):
                    tickers.append("BRL=X")
                    if nome != "USD":
                        tickers.append(ticker_valido(nome))
                elif nome != "USD":
                    tickers.append(ticker_valido(nome))
            except ValidacaoError:
                continue
        return list(dict.fromkeys(tickers))

    @staticmethod
    def atualizar_precos(investimentos: Iterable[dict]) -> dict:
        tickers = PortfolioService.extrair_tickers_cotacao(investimentos)
        if not tickers:
            return {}
        return buscar_precos_multiplos(tickers)

    @staticmethod
    def precisa_atualizar(ultima_atualizacao, minutos: int = 15) -> bool:
        if not ultima_atualizacao:
            return True
        if isinstance(ultima_atualizacao, str):
            try:
                ultima_atualizacao = datetime.fromisoformat(ultima_atualizacao)
            except ValueError:
                return True
        return datetime.now() - ultima_atualizacao > timedelta(minutes=minutos)

    @staticmethod
    def calcular_valor_investido(quantidade, preco_compra) -> float:
        qtd = valor_nao_negativo(quantidade, "quantidade")
        preco = valor_nao_negativo(preco_compra, "preço de compra")
        return round(qtd * preco, 2)
