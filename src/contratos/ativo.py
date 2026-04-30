from abc import ABC, abstractmethod


class Ativo(ABC):
    """Classe base para ativos financeiros.

    Ações, FIIs, Renda Fixa, etc. devem implementar essa interface.
    """

    @abstractmethod
    def get_ticker(self) -> str:
        """Pega o código de negociação do ativo.

        Returns:
            str: O código (ex: 'PETR4.SA').
        """

    @abstractmethod
    def get_nome(self) -> str:
        """Pega o nome do ativo.

        Returns:
            str: O nome completo (ex: 'Petrobras PN').
        """

    @abstractmethod
    def get_tipo(self) -> str:
        """Pega o tipo de ativo.

        Returns:
            str: O tipo ('acao', 'fii' ou 'renda_fixa').
        """

    @abstractmethod
    def preco_atual(self) -> float:
        """Busca a cotação atual do ativo.

        Returns:
            float: O preço mais recente.
        """

    @abstractmethod
    def valor_mercado(self) -> float:
        """Calcula o valor total da posição na carteira.

        Returns:
            float: Preço multiplicado pela quantidade.
        """

    @abstractmethod
    def retorno_estimado(self, dias: int) -> float:
        """Estima o retorno para um certo período de dias.

        Args:
            dias (int): Quantidade de dias da projeção.

        Returns:
            float: Retorno em decimal (ex: 0.05 significa 5%).
        """

    @abstractmethod
    def historico_precos(self, inicio: str, fim: str) -> list[dict]:
        """Pega o histórico de preços num intervalo de datas.

        Args:
            inicio (str): Data inicial ('AAAA-MM-DD').
            fim (str): Data final ('AAAA-MM-DD').

        Returns:
            list[dict]: Lista com dicionários contendo 'data' e 'fechamento'.
        """

    @abstractmethod
    def to_dict(self) -> dict:
        """Converte o ativo para dicionário.

        Returns:
            dict: Os dados do ativo para salvar em JSON.
        """

    @classmethod
    @abstractmethod
    def from_dict(cls, dados: dict) -> "Ativo":
        """Recria o ativo a partir de um dicionário.

        Args:
            dados (dict): Os dados salvos.

        Returns:
            Ativo: A instância do ativo.
        """
