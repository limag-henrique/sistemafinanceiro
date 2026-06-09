"""@file src/services/portfolio_service.py
Serviço de normalização e cálculo de posições e rendimentos do portfólio.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Iterable, Any

from src.services.validadores import valor_nao_negativo
from src.services.yfinance_client import buscar_precos_multiplos, normalizar_ticker_cotacao


class PortfolioService:
    """Serviço de carteira para marcação a mercado e saneamento de registros."""

    @staticmethod
    def normalizar_investimento(item) -> dict[str, Any]:
        dados = item.to_dict() if hasattr(item, "to_dict") else dict(item)
        nome = dados.get("nome")
        ticker = dados.get("ticker")
        nome_vazio = nome is None or nome == "" or nome != nome
        ticker_vazio = ticker is None or ticker == "" or ticker != ticker
        if nome_vazio:
            dados["nome"] = ticker if not ticker_vazio else "Ativo"
        if ticker_vazio:
            dados["ticker"] = dados.get("nome", "")
        dados.setdefault("tipo", "Outro")
        dados.setdefault("quantidade", 0.0)
        dados.setdefault("preco_compra", 0.0)
        dados.setdefault("valor_investido", float(dados.get("quantidade", 0) or 0) * float(dados.get("preco_compra", 0) or 0))
        dados.setdefault("data_compra", "")
        dados.setdefault("plataforma", "Não informada")
        dados.setdefault("status", "Ativo")
        dados.setdefault("operacao_usd", False)
        dados.setdefault("is_custom", False)
        dados.setdefault("aportes", [])
        return dados

    @staticmethod
    def _preco_valido(valor) -> float | None:
        try:
            preco = float(valor)
        except (TypeError, ValueError):
            return None
        if preco <= 0 or preco != preco:
            return None
        return preco

    @staticmethod
    def chaves_cotacao(investimento) -> list[str]:
        """Retorna chaves possiveis para localizar a cotacao de um ativo."""
        dados = PortfolioService.normalizar_investimento(investimento)
        candidatos: list[str] = []

        for campo in ("ticker", "nome"):
            valor_bruto = dados.get(campo)
            if valor_bruto is None or valor_bruto != valor_bruto:
                continue
            valor = str(valor_bruto).strip().upper()
            if not valor:
                continue
            candidatos.append(valor)
            ticker_norm = normalizar_ticker_cotacao(valor)
            if ticker_norm != "INVALIDO_NAO_BUSCAR":
                candidatos.append(ticker_norm)

        return list(dict.fromkeys(candidatos))

    @staticmethod
    def ticker_cotacao(investimento) -> str:
        """Retorna a chave principal de cotacao do ativo, ou vazio se invalida."""
        for chave in PortfolioService.chaves_cotacao(investimento):
            ticker_norm = normalizar_ticker_cotacao(chave)
            if ticker_norm != "INVALIDO_NAO_BUSCAR":
                return ticker_norm
        return ""

    @staticmethod
    def obter_preco_cotacao(investimento, precos: dict[str, Any] | None) -> float | None:
        """Busca o preco atual no mapa de cotacoes e no cache local."""
        precos = precos or {}
        for chave in PortfolioService.chaves_cotacao(investimento):
            preco = PortfolioService._preco_valido(precos.get(chave))
            if preco is not None:
                return preco

        try:
            from src.services.cache_service import obter_valor
            for chave in PortfolioService.chaves_cotacao(investimento):
                preco = PortfolioService._preco_valido(obter_valor(f"yfinance_preco_{chave}"))
                if preco is not None:
                    return preco
        except (ImportError, OSError, ValueError, TypeError):
            return None

        return None

    @staticmethod
    def cotacao_dolar(precos: dict[str, Any] | None, default: float | None = 5.0) -> float | None:
        preco = PortfolioService._preco_valido((precos or {}).get("BRL=X"))
        if preco is None:
            preco = PortfolioService._preco_valido((precos or {}).get("BRL=X.SA"))
        if preco is None:
            try:
                from src.services.cache_service import obter_valor
                preco = PortfolioService._preco_valido(obter_valor("yfinance_preco_BRL=X"))
            except (ImportError, OSError, ValueError, TypeError):
                preco = None
        return preco if preco is not None else default

    @staticmethod
    def extrair_tickers_cotacao(investimentos: Iterable[dict[str, Any]]) -> list[str]:
        tickers: list[str] = []
        for inv in investimentos:
            inv = PortfolioService.normalizar_investimento(inv)
            if inv.get("is_custom"):
                continue
            ticker = PortfolioService.ticker_cotacao(inv)
            if not ticker:
                continue
            if inv.get("operacao_usd"):
                tickers.append("BRL=X")
            if ticker != "USD":
                tickers.append(ticker)
        return list(dict.fromkeys(tickers))

    @staticmethod
    def extrair_tickers_pendentes(
        investimentos: Iterable[dict[str, Any]],
        precos: dict[str, Any] | None = None,
        forcar: bool = False,
    ) -> tuple[list[str], list[str]]:
        tickers_yfinance: list[str] = []
        tickers_kraken: list[str] = []
        precos = precos or {}

        for inv in investimentos:
            inv = PortfolioService.normalizar_investimento(inv)
            if inv.get("is_custom"):
                continue

            ticker = PortfolioService.ticker_cotacao(inv)
            if not ticker:
                continue

            tipo = str(inv.get("tipo", "")).lower()
            is_crypto = tipo == "criptomoeda" or "-USD" in ticker
            is_usd = bool(inv.get("operacao_usd"))

            if is_usd and (forcar or PortfolioService.cotacao_dolar(precos, default=None) is None):
                tickers_yfinance.append("BRL=X")

            if ticker != "USD" and (forcar or PortfolioService.obter_preco_cotacao(inv, precos) is None):
                if is_crypto:
                    tickers_kraken.append(ticker)
                else:
                    tickers_yfinance.append(ticker)

        return list(dict.fromkeys(tickers_yfinance)), list(dict.fromkeys(tickers_kraken))

    @staticmethod
    def buscar_precos_pendentes(
        investimentos: Iterable[dict[str, Any]],
        precos_existentes: dict[str, Any] | None = None,
        forcar: bool = False,
    ) -> dict[str, Any]:
        precos = dict(precos_existentes or {})
        tickers_yfinance, tickers_kraken = PortfolioService.extrair_tickers_pendentes(
            investimentos, precos, forcar=forcar
        )

        if tickers_yfinance:
            precos.update(buscar_precos_multiplos(tickers_yfinance))
        if tickers_kraken:
            from src.services.kraken_client import buscar_precos_kraken
            precos.update(buscar_precos_kraken(tickers_kraken))

        return precos

    @staticmethod
    def atualizar_precos(investimentos: Iterable[dict[str, Any]]) -> dict[str, Any]:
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

    @staticmethod
    def calcular_preco_medio_aportes(aportes: list[dict[str, Any]]) -> float:
        """Calcula o preço médio ponderado pela quantidade dos aportes."""
        if not aportes:
            return 0.0
        qtd_total = sum(float(a.get("quantidade", 0)) for a in aportes)
        valor_total = sum(float(a.get("valor", 0)) for a in aportes)
        return round(valor_total / qtd_total, 2) if qtd_total > 0 else 0.0

    @staticmethod
    def calcular_valor_total_aportes(aportes: list[dict[str, Any]]) -> float:
        """Soma o valor de todos os aportes."""
        return round(sum(float(a.get("valor", 0)) for a in aportes), 2)

    @staticmethod
    def calcular_valor_ativo_vinculado(nome_ativo: str, investimentos: list[dict[str, Any]], precos: dict[str, Any]) -> float:
        import pandas as pd
        from src.services.bacen_client import calcular_rendimento_renda_fixa
        import datetime
        
        for inv in investimentos:
            inv_dict = PortfolioService.normalizar_investimento(inv)
            if inv_dict.get("nome", "") == nome_ativo:
                qtd = float(inv_dict.get("quantidade", 0) or 0)
                tipo = inv_dict.get("tipo", "").lower()
                if "renda fixa" in tipo or (inv_dict.get("is_custom") and "renda" in tipo):
                    data_compra_str = inv_dict.get("data_compra", datetime.date.today().strftime("%d/%m/%Y"))
                    taxa = inv_dict.get("taxa_anual", 0.10)
                    pct_cdi = inv_dict.get("percentual_cdi", 0.0)
                    valor_base = inv_dict.get("valor_investido", 0)
                    if pd.isna(valor_base): valor_base = 0
                    return calcular_rendimento_renda_fixa(data_compra_str, taxa, valor_base, pct_cdi)
                else:
                    is_usd = inv_dict.get("operacao_usd", False)
                    precos.update(PortfolioService.buscar_precos_pendentes([inv_dict], precos))
                    preco_ativo = PortfolioService.obter_preco_cotacao(inv_dict, precos)
                    if preco_ativo is None:
                        preco_ativo = float(inv_dict.get("preco_compra", 0))
                    
                    if is_usd:
                        cotacao_dolar = PortfolioService.cotacao_dolar(precos)
                        return preco_ativo * qtd * cotacao_dolar
                    else:
                        return preco_ativo * qtd
        return 0.0
