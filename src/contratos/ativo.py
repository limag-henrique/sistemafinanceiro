from abc import ABC, abstractmethod


class Ativo(ABC):
    """
    @brief Define a interface comum para ativos financeiros do sistema.
    """

    @abstractmethod
    def get_ticker(self) -> str:
        """
        @brief Retorna o código de negociação do ativo.
        @return Código do ativo no mercado.
        """

    @abstractmethod
    def get_nome(self) -> str:
        """
        @brief Retorna o nome descritivo do ativo.
        @return Nome do ativo financeiro.
        """

    @abstractmethod
    def get_tipo(self) -> str:
        """
        @brief Identifica a categoria do ativo.
        @return Tipo do ativo, como ação, FII ou renda fixa.
        """

    @abstractmethod
    def preco_atual(self) -> float:
        """
        @brief Obtém o preço atual do ativo.
        @return Valor de mercado mais recente.
        """

    @abstractmethod
    def valor_mercado(self) -> float:
        """
        @brief Calcula o valor total da posição na carteira.
        @return Valor total da quantidade multiplicada pelo preço atual.
        """

    @abstractmethod
    def retorno_estimado(self, dias: int) -> float:
        """
        @brief Estima o retorno esperado para um horizonte de tempo.
        @param dias Número de dias para a projeção.
        @return Retorno estimado em formato decimal.
        """

    @abstractmethod
    def historico_precos(self, inicio: str, fim: str) -> list[dict]:
        """
        @brief Recupera o histórico de preços em um intervalo de datas.
        @param inicio Data inicial da consulta.
        @param fim Data final da consulta.
        @return Lista com registros de preço do período.
        """

    @abstractmethod
    def to_dict(self) -> dict:
        """
        @brief Serializa o ativo para armazenamento.
        @return Dicionário com os dados do ativo.
        """

    @classmethod
    @abstractmethod
    def from_dict(cls, dados: dict) -> "Ativo":
        """
        @brief Reconstrói um ativo a partir de um dicionário serializado.
        @param dados Dados salvos do ativo.
        @return Instância reconstruída do ativo.
        """
