"""@file src/services/portfolio_service.py
Serviço de normalização e cálculo de posições e rendimentos do portfólio.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Iterable, Any

from src.exceptions import ValidacaoError
from src.services.validadores import normalizar_data, valor_nao_negativo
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
    def _parse_data(valor) -> date | None:
        if isinstance(valor, datetime):
            return valor.date()
        if isinstance(valor, date):
            return valor
        try:
            return datetime.strptime(normalizar_data(valor), "%Y-%m-%d").date()
        except (TypeError, ValueError, ValidacaoError):
            return None

    @staticmethod
    def chaves_cotacao(investimento) -> list[str]:
        """Retorna chaves possiveis para localizar a cotacao de um ativo."""
        dados = PortfolioService.normalizar_investimento(investimento)
        candidatos: list[str] = []

        tipo = str(dados.get("tipo", "")).lower()
        if dados.get("is_custom") or "renda fixa" in tipo:
            return candidatos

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
        preco = PortfolioService.obter_preco_no_mapa(investimento, precos)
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
    def obter_preco_no_mapa(investimento, precos: dict[str, Any] | None) -> float | None:
        """Busca cotacao apenas no mapa informado, sem consultar cache local."""
        precos = precos or {}
        for chave in PortfolioService.chaves_cotacao(investimento):
            preco = PortfolioService._preco_valido(precos.get(chave))
            if preco is not None:
                return preco
        return None

    @staticmethod
    def obter_preco_historico(ticker: str, data_referencia, janela_dias: int = 7) -> float | None:
        """Busca o primeiro fechamento disponivel a partir da data informada.

        Esta funcao nao cai para cotacao atual/cache: quando nao ha historico
        para a janela solicitada, retorna None para evitar sugestoes enganosas.
        """
        data_ref = PortfolioService._parse_data(data_referencia)
        if data_ref is None or data_ref > date.today():
            return None

        ticker_norm = normalizar_ticker_cotacao(str(ticker))
        if not ticker_norm or ticker_norm == "INVALIDO_NAO_BUSCAR" or ticker_norm == "USD":
            return None

        janela = max(1, int(janela_dias))
        data_fim = data_ref + timedelta(days=janela)

        try:
            from src.services.yfinance_client import buscar_ohlc
            df = buscar_ohlc(ticker_norm, inicio=data_ref.isoformat(), fim=data_fim.isoformat())
            if df is not None and not df.empty:
                primeiro_fechamento = float(df["Close"].iloc[0])
                if primeiro_fechamento > 0:
                    return primeiro_fechamento
        except (ImportError, OSError, ValueError, TypeError, KeyError):
            pass

        return None

    @staticmethod
    def obter_preco_historico_investimento(investimento, data_referencia, janela_dias: int = 7) -> float | None:
        ticker = PortfolioService.ticker_cotacao(investimento)
        if not ticker:
            return None
        return PortfolioService.obter_preco_historico(ticker, data_referencia, janela_dias)

    @staticmethod
    def _tipo_recebe_proventos(tipo: str) -> bool:
        import unicodedata

        tipo_norm = unicodedata.normalize("NFKD", str(tipo or "")).encode("ascii", "ignore").decode("ascii").lower()
        return any(chave in tipo_norm for chave in ("acao", "fii", "etf", "bdr"))

    @staticmethod
    def calcular_proventos_recebidos(investimento) -> float:
        """Calcula proventos recebidos desde a compra, respeitando aportes."""
        dados = PortfolioService.normalizar_investimento(investimento)
        if not PortfolioService._tipo_recebe_proventos(dados.get("tipo", "")):
            return 0.0

        ticker = PortfolioService.ticker_cotacao(dados)
        if not ticker or ticker == "USD":
            return 0.0

        data_compra = PortfolioService._parse_data(dados.get("data_compra"))
        qtd_total = float(dados.get("quantidade", 0) or 0)
        if data_compra is None or qtd_total <= 0 or qtd_total != qtd_total:
            return 0.0

        posicoes: list[tuple[date, float]] = []
        aportes_raw = dados.get("aportes")
        aportes = aportes_raw if isinstance(aportes_raw, list) else []
        if aportes:
            for aporte in aportes:
                if not isinstance(aporte, dict):
                    continue
                data_aporte = PortfolioService._parse_data(aporte.get("data")) or data_compra
                quantidade = float(aporte.get("quantidade", 0) or 0)
                if quantidade > 0 and quantidade == quantidade:
                    posicoes.append((data_aporte, quantidade))
        else:
            posicoes.append((data_compra, qtd_total))

        if not posicoes:
            return 0.0

        try:
            from src.services import proventos_service
            df = proventos_service.buscar_proventos(ticker)
        except (ImportError, OSError, ValueError, TypeError, KeyError):
            return 0.0

        if df is None or df.empty:
            return 0.0

        total = 0.0
        for _, row in df.iterrows():
            data_provento = PortfolioService._parse_data(row.get("data"))
            valor_por_cota = PortfolioService._preco_valido(row.get("valor"))
            if data_provento is None or valor_por_cota is None:
                continue
            quantidade_na_data = sum(qtd for data_pos, qtd in posicoes if data_pos <= data_provento)
            total += quantidade_na_data * valor_por_cota

        return round(total, 2)

    @staticmethod
    def cotacao_dolar(
        precos: dict[str, Any] | None,
        default: float | None = 5.0,
        usar_cache: bool = True,
    ) -> float | None:
        preco = PortfolioService._preco_valido((precos or {}).get("BRL=X"))
        if preco is None:
            preco = PortfolioService._preco_valido((precos or {}).get("BRL=X.SA"))
        if preco is None and usar_cache:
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

            if is_usd and (forcar or PortfolioService.cotacao_dolar(precos, default=None, usar_cache=False) is None):
                tickers_yfinance.append("BRL=X")

            if ticker != "USD" and (forcar or PortfolioService.obter_preco_no_mapa(inv, precos) is None):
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
        precos = {} if forcar else dict(precos_existentes or {})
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
    def calcular_lucro_prejuizo(valor_atual, valor_base) -> float:
        """Calcula lucro/prejuizo a partir dos valores exibidos na carteira."""
        try:
            valor_atual_float = float(valor_atual)
            valor_base_float = float(valor_base)
        except (TypeError, ValueError):
            return 0.0

        if valor_atual_float != valor_atual_float or valor_base_float != valor_base_float:
            return 0.0

        return valor_atual_float - valor_base_float

    @staticmethod
    def calcular_rendimento_percentual(lucro, valor_base) -> float:
        """Calcula o rendimento percentual sobre o valor efetivamente investido."""
        try:
            lucro_float = float(lucro)
            valor_base_float = float(valor_base)
        except (TypeError, ValueError):
            return 0.0

        if (
            valor_base_float <= 0
            or valor_base_float != valor_base_float
            or lucro_float != lucro_float
        ):
            return 0.0

        return (lucro_float / valor_base_float) * 100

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
