"""@file src/services/portfolio_service.py
Serviço de normalização e cálculo de posições e rendimentos do portfólio.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Iterable, Any

from src.exceptions import ValidacaoError
from src.services.validadores import ticker_valido, valor_nao_negativo, valor_positivo
from src.services.yfinance_client import buscar_precos_multiplos


class PortfolioService:
    """Serviço de carteira para marcação a mercado e saneamento de registros."""

    @staticmethod
    def normalizar_investimento(item) -> dict[str, Any]:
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
        dados.setdefault("aportes", [])
        return dados

    @staticmethod
    def extrair_tickers_cotacao(investimentos: Iterable[dict[str, Any]]) -> list[str]:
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
        from src.services.yfinance_client import buscar_precos_multiplos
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
                    
                    if nome_ativo not in precos and not is_usd:
                        try:
                            novos = buscar_precos_multiplos([nome_ativo])
                            if novos: precos.update(novos)
                        except: pass
                    if is_usd and "BRL=X" not in precos:
                        try:
                            novos = buscar_precos_multiplos([nome_ativo, "BRL=X"])
                            if novos: precos.update(novos)
                        except: pass
                        
                    preco_ativo = precos.get(nome_ativo) or precos.get(f"{nome_ativo}.SA") or float(inv_dict.get("preco_compra", 0))
                    
                    if is_usd:
                        cotacao_dolar = precos.get("BRL=X") or precos.get("BRL=X.SA") or 5.0
                        if pd.isna(cotacao_dolar): cotacao_dolar = 5.0
                        return preco_ativo * qtd * cotacao_dolar
                    else:
                        return preco_ativo * qtd
        return 0.0
