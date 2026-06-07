from abc import ABC, abstractmethod
from src.contratos.ativo import Ativo


class EstrategiaInvestimento(ABC):
    """
    @brief Define a interface para estratégias de alocação de investimento.
    """

    @abstractmethod
    def get_nome(self) -> str:
        """
        @brief Retorna o nome da estratégia de investimento.
        @return Nome identificador da estratégia.
        """

    @abstractmethod
    def recomendar_alocacao(self, ativos: list[Ativo], capital: float) -> dict[str, float]:
        """
        @brief Sugere a alocação ideal entre ativos.
        @param ativos Lista de ativos disponíveis para a estratégia.
        @param capital Capital disponível para investimento.
        @return Dicionário com o peso recomendado para cada ativo.
        """

    @abstractmethod
    def calcular_risco(self, ativos: list[Ativo], pesos: dict[str, float]) -> float:
        """
        @brief Calcula o risco estimado da carteira.
        @param ativos Ativos considerados na alocação.
        @param pesos Pesos atribuídos a cada ativo.
        @return Medida de risco da carteira.
        """

    @abstractmethod
    def calcular_retorno_esperado(self, ativos: list[Ativo], pesos: dict[str, float]) -> float:
        """
        @brief Calcula o retorno esperado da carteira.
        @param ativos Ativos considerados na alocação.
        @param pesos Pesos atribuídos a cada ativo.
        @return Retorno esperado da carteira.
        """
