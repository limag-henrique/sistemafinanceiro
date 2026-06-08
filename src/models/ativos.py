from __future__ import annotations

from datetime import datetime

from src.contratos.ativo import Ativo
from src.services.validadores import normalizar_data, texto_obrigatorio, ticker_valido, valor_positivo
from src.services.yfinance_client import buscar_historico_datas, buscar_preco_atual


class AtivoNegociavel(Ativo):
    """
    @brief Base reutilizável para ativos negociáveis com cotação e ticker.
    """

    TIPO = "Ativo"
    RETORNO_PADRAO = 0.10

    def __init__(self, ticker, nome, quantidade, preco_compra, data_compra, plataforma="Não informada", operacao_usd=False, valor_pago=None, aportes=None, is_custom=False, tipo=None):
        """
        @brief Cria uma representação de ativo negociável.
        @param ticker Código do ativo na bolsa.
        @param nome Nome exibido do ativo.
        @param quantidade Quantidade adquirida.
        @param preco_compra Preço unitário de compra.
        @param data_compra Data da aquisição.
        @param plataforma Corretora ou plataforma de negociação.
        @param operacao_usd Indica se a operação foi realizada em dólar.
        @param valor_pago Valor total pago, quando houver.
        @param aportes Aportes já registrados para o ativo.
        """
        self.ticker = ticker_valido(ticker)
        self.nome = texto_obrigatorio(nome or self.ticker, "nome do ativo")
        self.quantidade = valor_positivo(quantidade, "quantidade")
        self.preco_compra = valor_positivo(preco_compra, "preço de compra")
        self.data_compra = normalizar_data(data_compra, "data de compra")
        self.plataforma = plataforma or "Não informada"
        self.operacao_usd = bool(operacao_usd)
        self.valor_pago = valor_pago
        self.aportes = aportes if aportes is not None else []
        self.is_custom = bool(is_custom)
        self.tipo_ativo = tipo or self.TIPO

    def get_ticker(self) -> str:
        """
        @brief Retorna o ticker do ativo.
        @return Código de negociação do ativo.
        """
        return self.ticker

    def get_nome(self) -> str:
        return self.nome

    def get_tipo(self) -> str:
        """
        @brief Retorna a categoria do ativo.
        @return Tipo do ativo em uso.
        """
        return getattr(self, "tipo_ativo", self.TIPO)

    def preco_atual(self) -> float:
        """
        @brief Obtém o preço atual do ativo.
        @return Preço mais recente disponível.
        """
        preco = buscar_preco_atual(self.ticker)
        return preco if preco is not None and preco > 0 else self.preco_compra

    def valor_mercado(self) -> float:
        return round(self.preco_atual() * self.quantidade, 2)

    def retorno_estimado(self, dias: int) -> float:
        """
        @brief Estima o retorno esperado para um horizonte de dias.
        @param dias Número de dias para a projeção.
        @return Taxa de retorno estimada.
        """
        return self.RETORNO_PADRAO

    def historico_precos(self, inicio: str, fim: str) -> list[dict]:
        """
        @brief Recupera o histórico de preços do ativo.
        @param inicio Data inicial do intervalo.
        @param fim Data final do intervalo.
        @return Lista de registros históricos.
        """
        return buscar_historico_datas(self.ticker, inicio, fim)

    def adicionar_aporte(self, valor, data, preco_unitario, quantidade, valor_pago_aporte=None):
        """
        @brief Adiciona um aporte ao ativo e recalcula os totais.
        @param valor Valor do aporte.
        @param data Data do aporte.
        @param preco_unitario Preço unitário no momento do aporte.
        @param quantidade Quantidade adquirida no aporte.
        @param valor_pago_aporte Valor pago no aporte, quando informado.
        """
        # Se não há aportes anteriores, cria o aporte inicial a partir dos dados atuais
        if not self.aportes:
            self.aportes.append({
                "valor": round(self.quantidade * self.preco_compra, 2) if not (self.operacao_usd and self.valor_pago) else self.valor_pago,
                "data": self.data_compra,
                "preco_unitario": self.preco_compra,
                "quantidade": self.quantidade,
                "valor_pago": self.valor_pago,
            })

        novo_aporte = {
            "valor": round(quantidade * preco_unitario, 2),
            "data": normalizar_data(data, "data do aporte"),
            "preco_unitario": preco_unitario,
            "quantidade": quantidade,
            "valor_pago": valor_pago_aporte,
        }
        self.aportes.append(novo_aporte)

        # Recalcula totais
        qtd_total = sum(a["quantidade"] for a in self.aportes)
        valor_total = sum(a["valor"] for a in self.aportes)
        self.quantidade = qtd_total
        self.preco_compra = round(valor_total / qtd_total, 2) if qtd_total > 0 else 0
        if self.operacao_usd:
            self.valor_pago = sum(a.get("valor_pago") or a["valor"] for a in self.aportes)

    def to_dict(self) -> dict:
        d = {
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
            "is_custom": getattr(self, "is_custom", False),
            "status": "Ativo",
        }
        if self.aportes:
            d["aportes"] = self.aportes
        return d

    @classmethod
    def from_dict(cls, dados: dict):
        """
        @brief Reconstrói um ativo a partir de dados persistidos.
        @param dados Dicionário serializado do ativo.
        @return Instância reconstruída do ativo.
        """
        return cls(
            ticker=dados.get("ticker", dados.get("nome", "")),
            nome=dados.get("nome", dados.get("ticker", "")),
            quantidade=dados.get("quantidade", 1),
            preco_compra=dados.get("preco_compra", dados.get("valor_investido", 0)),
            data_compra=dados.get("data_compra", ""),
            plataforma=dados.get("plataforma", "Não informada"),
            operacao_usd=dados.get("operacao_usd", False),
            valor_pago=dados.get("valor_pago"),
            aportes=dados.get("aportes", []),
            is_custom=dados.get("is_custom", False),
            tipo=dados.get("tipo")
        )


class Acao(AtivoNegociavel):
    """
    @brief Representa uma ação negociável na carteira.
    """
    TIPO = "Ação"
    RETORNO_PADRAO = 0.10


class FII(AtivoNegociavel):
    """
    @brief Representa um fundo imobiliário negociável.
    """
    TIPO = "FII"
    RETORNO_PADRAO = 0.08


class RendaFixa(Ativo):
    """
    @brief Representa um investimento de renda fixa com projeção por juros compostos.
    """

    def __init__(self, nome, quantidade, preco_compra, data_compra, taxa_anual=0.10,
                 plataforma="Não informada", is_custom=False, percentual_cdi=100.0,
                 prazo_meses=0, taxa_administracao=0.0, dias_resgate=0, banco="", aportes=None, tipo=None):
        """
        @brief Cria um ativo de renda fixa.
        @param nome Nome do título ou investimento.
        @param quantidade Quantidade do investimento.
        @param preco_compra Preço unitário de aquisição.
        @param data_compra Data da compra.
        @param taxa_anual Taxa anual de rendimento.
        @param plataforma Banco ou corretora responsável.
        @param is_custom Indica se o ativo foi cadastrado manualmente.
        @param percentual_cdi Percentual do CDI aplicado.
        @param prazo_meses Prazo em meses do investimento.
        @param taxa_administracao Taxa de administração aplicada.
        @param dias_resgate Prazo de resgate em dias.
        @param banco Emissor ou instituição financeira.
        @param aportes Aportes já registrados.
        """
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
        self.aportes = aportes if aportes is not None else []
        self.tipo_ativo = tipo or "Renda Fixa"
    def get_ticker(self) -> str:
        """
        @brief Retorna o identificador do investimento de renda fixa.
        @return Nome do título como identificador.
        """
        return self.nome

    def get_nome(self) -> str:
        """
        @brief Retorna o nome do investimento.
        @return Nome do título de renda fixa.
        """
        return self.nome

    def get_tipo(self) -> str:
        """
        @brief Retorna o tipo do ativo.
        @return Categoria fixa como 'Renda Fixa' ou o tipo editado.
        """
        return getattr(self, "tipo_ativo", "Renda Fixa")

    def preco_atual(self) -> float:
        """
        @brief Calcula o valor atual do investimento com juros compostos ou via CDI Bacen.
        @return Preço atualizado do título.
        """
        from src.services.bacen_client import calcular_rendimento_renda_fixa
        try:
            data_c = datetime.strptime(self.data_compra, "%Y-%m-%d")
            dias_passados = (datetime.now() - data_c).days
        except ValueError:
            try:
                data_c = datetime.strptime(self.data_compra, "%d/%m/%Y")
                dias_passados = (datetime.now() - data_c).days
            except ValueError:
                dias_passados = 0

        dias_passados = max(0, dias_passados)

        if getattr(self, "percentual_cdi", 0.0) > 0:
            valor_atual = calcular_rendimento_renda_fixa(
                self.data_compra, 
                self.taxa_anual, 
                self.preco_compra, 
                self.percentual_cdi
            )
            if self.taxa_administracao > 0 and dias_passados > 0:
                desconto = self.preco_compra * (self.taxa_administracao / 100.0) * (dias_passados / 365.25)
                valor_atual -= desconto
            return round(max(valor_atual, 0), 2)
        else:
            taxa_efetiva = self.taxa_anual - (self.taxa_administracao / 100.0)
            if taxa_efetiva < 0:
                taxa_efetiva = 0
                
            taxa_diaria = (1 + taxa_efetiva) ** (1/365) - 1
            return round(self.preco_compra * ((1 + taxa_diaria) ** dias_passados), 2)

    def valor_mercado(self) -> float:
        """
        @brief Calcula o valor total do investimento de renda fixa.
        @return Valor de mercado do investimento.
        """
        return round(self.preco_atual() * self.quantidade, 2)

    def retorno_estimado(self, dias: int) -> float:
        """
        @brief Estima o retorno anual do investimento.
        @param dias Horizonte de projeção em dias.
        @return Taxa anual estimada.
        """
        return self.taxa_anual

    def historico_precos(self, inicio: str, fim: str) -> list[dict]:
        """
        @brief Retorna o histórico de preços da renda fixa.
        @param inicio Data inicial da consulta.
        @param fim Data final da consulta.
        @return Lista vazia, pois não há cotação externa.
        """
        return []

    def adicionar_aporte(self, valor, data, preco_unitario=None, quantidade=1):
        """
        @brief Adiciona um aporte à renda fixa e recalcula o custo médio.
        @param valor Valor aplicado no aporte.
        @param data Data do aporte.
        @param preco_unitario Preço unitário do investimento.
        @param quantidade Quantidade adicionada.
        """
        if not self.aportes:
            self.aportes.append({
                "valor": round(self.quantidade * self.preco_compra, 2),
                "data": self.data_compra,
                "preco_unitario": self.preco_compra,
                "quantidade": self.quantidade,
            })

        preco_unit = preco_unitario if preco_unitario is not None else valor
        novo_aporte = {
            "valor": round(quantidade * preco_unit, 2),
            "data": normalizar_data(data, "data do aporte"),
            "preco_unitario": preco_unit,
            "quantidade": quantidade,
        }
        self.aportes.append(novo_aporte)

        qtd_total = sum(a["quantidade"] for a in self.aportes)
        valor_total = sum(a["valor"] for a in self.aportes)
        self.quantidade = qtd_total
        self.preco_compra = round(valor_total / qtd_total, 2) if qtd_total > 0 else 0

    def to_dict(self) -> dict:
        """
        @brief Serializa a renda fixa para persistência.
        @return Dicionário com os dados do investimento.
        """
        d = {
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
        if self.aportes:
            d["aportes"] = self.aportes
        return d

    @classmethod
    def from_dict(cls, dados: dict) -> "RendaFixa":
        """
        @brief Reconstrói um investimento de renda fixa a partir de dados persistidos.
        @param dados Dicionário serializado do investimento.
        @return Instância restaurada de renda fixa.
        """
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
            banco=dados.get("banco", ""),
            aportes=dados.get("aportes", []),
            tipo=dados.get("tipo")
        )
