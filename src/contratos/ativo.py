from abc import ABC, abstractmethod


class Ativo(ABC):
    """Classe base pra qualquer ativo financeiro.

    Ações, FIIs, Renda Fixa, etc. precisam seguir essa interface.
    """

    @abstractmethod
    def get_ticker(self) -> str:
        """Retorna o código do ativo na bolsa.

        Returns:
            str: O código (ex: 'PETR4.SA').
        """

    @abstractmethod
    def get_nome(self) -> str:
        """Retorna o nome do ativo.

        Returns:
            str: O nome completo (ex: 'Petrobras PN').
        """

    @abstractmethod
    def get_tipo(self) -> str:
        """Retorna o tipo do ativo.

        Returns:
            str: O tipo ('acao', 'fii' ou 'renda_fixa').
        """

    @abstractmethod
    def preco_atual(self) -> float:
        """Retorna o preço atual do ativo.

        Returns:
            float: O preço mais recente.
        """

    @abstractmethod
    def valor_mercado(self) -> float:
        """Calcula quanto vale a posição toda na carteira.

        Returns:
            float: Preço vezes a quantidade.
        """

    @abstractmethod
    def retorno_estimado(self, dias: int) -> float:
        """Faz uma estimativa de retorno pra um período.

        Args:
            dias (int): Quantos dias pra frente quer projetar.

        Returns:
            float: Retorno em decimal (ex: 0.05 = 5%).
        """

    @abstractmethod
    def historico_precos(self, inicio: str, fim: str) -> list[dict]:
        """Retorna o histórico de preços entre duas datas.

        Args:
            inicio (str): Data inicial ('AAAA-MM-DD').
            fim (str): Data final ('AAAA-MM-DD').

        Returns:
            list[dict]: Lista com dicionários contendo 'data' e 'fechamento'.
        """

    @abstractmethod
    def to_dict(self) -> dict:
        """Transforma o ativo num dicionário pra salvar.

        Returns:
            dict: Os dados do ativo em formato de dicionário.
        """

    @classmethod
    @abstractmethod
    def from_dict(cls, dados: dict) -> "Ativo":
        """Cria o ativo de volta a partir de um dicionário salvo.

        Args:
            dados (dict): Os dados que foram salvos.

        Returns:
            Ativo: O ativo recriado.
        """
