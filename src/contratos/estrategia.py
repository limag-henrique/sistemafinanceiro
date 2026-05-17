from abc import ABC, abstractmethod
from src.contratos.ativo import Ativo


class EstrategiaInvestimento(ABC):
    """Interface pra estratégias de investimento.

    Define como uma estratégia deve distribuir o dinheiro
    entre os ativos e calcular o risco e retorno.
    """

    @abstractmethod
    def get_nome(self) -> str:
        """Retorna o nome da estratégia.

        Returns:
            str: O nome (ex: 'Markowitz').
        """

    @abstractmethod
    def recomendar_alocacao(self, ativos: list[Ativo], capital: float) -> dict[str, float]:
        """Calcula como dividir o dinheiro entre os ativos.

        Args:
            ativos (list[Ativo]): Os ativos disponíveis.
            capital (float): Quanto tem pra investir.

        Returns:
            dict[str, float]: Quanto colocar em cada ativo (ex: {'PETR4.SA': 0.3}).
                A soma deve dar 1.0.
        """

    @abstractmethod
    def calcular_risco(self, ativos: list[Ativo], pesos: dict[str, float]) -> float:
        """Calcula o risco da carteira.

        Args:
            ativos (list[Ativo]): Os ativos da carteira.
            pesos (dict[str, float]): O peso de cada ativo.

        Returns:
            float: Risco ao ano (ex: 0.15 = 15%).
        """

    @abstractmethod
    def calcular_retorno_esperado(self, ativos: list[Ativo], pesos: dict[str, float]) -> float:
        """Calcula quanto a carteira deve render.

        Args:
            ativos (list[Ativo]): Os ativos da carteira.
            pesos (dict[str, float]): O peso de cada ativo.

        Returns:
            float: Retorno ao ano (ex: 0.12 = 12%).
        """
