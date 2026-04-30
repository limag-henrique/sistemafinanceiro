from abc import ABC, abstractmethod
from src.contratos.ativo import Ativo


class EstrategiaInvestimento(ABC):
    """Interface para estratégias de investimento.

    Define como a estratégia deve recomendar a alocação de ativos
    e calcular o risco/retorno da carteira.
    """

    @abstractmethod
    def get_nome(self) -> str:
        """Pega o nome da estratégia.

        Returns:
            str: O nome (ex: 'Markowitz').
        """

    @abstractmethod
    def recomendar_alocacao(self, ativos: list[Ativo], capital: float) -> dict[str, float]:
        """Calcula como dividir o dinheiro entre os ativos.

        Args:
            ativos (list[Ativo]): Os ativos disponíveis.
            capital (float): Total de dinheiro pra investir.

        Returns:
            dict[str, float]: Quanto colocar em cada ativo (ex: {'PETR4.SA': 0.3}).
                A soma de tudo deve dar 1.0.
        """

    @abstractmethod
    def calcular_risco(self, ativos: list[Ativo], pesos: dict[str, float]) -> float:
        """Calcula o risco (volatilidade) da carteira.

        Args:
            ativos (list[Ativo]): Os ativos da carteira.
            pesos (dict[str, float]): O peso de cada ativo.

        Returns:
            float: Risco estimado ao ano (ex: 0.15 pra 15%).
        """

    @abstractmethod
    def calcular_retorno_esperado(self, ativos: list[Ativo], pesos: dict[str, float]) -> float:
        """Calcula quanto a carteira deve render.

        Args:
            ativos (list[Ativo]): Os ativos da carteira.
            pesos (dict[str, float]): O peso de cada ativo.

        Returns:
            float: Retorno esperado ao ano (ex: 0.12 pra 12%).
        """
