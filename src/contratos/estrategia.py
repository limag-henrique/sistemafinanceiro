# Interface pra estratégias de investimento (Markowitz, etc).
# Cada estratégia recebe ativos + capital e diz como alocar.

from abc import ABC, abstractmethod
from src.contratos.ativo import Ativo

class EstrategiaInvestimento(ABC):
    """Classe base pra qualquer estratégia de otimização de carteira."""

    @abstractmethod
    def get_nome(self) -> str:
        """Nome da estratégia, tipo 'Markowitz'."""

    @abstractmethod
    def recomendar_alocacao(self, ativos: list[Ativo], capital: float) -> dict[str, float]:
        """Dado uma lista de ativos e um capital, retorna como dividir o dinheiro.
        Retorno é tipo {'PETR4.SA': 0.3, 'VALE3.SA': 0.7} (soma = 1.0)."""

    @abstractmethod
    def calcular_risco(self, ativos: list[Ativo], pesos: dict[str, float]) -> float:
        """Calcula a volatilidade da carteira com os pesos dados.
        Ex: 0.15 = 15% ao ano."""

    @abstractmethod
    def calcular_retorno_esperado(self, ativos: list[Ativo], pesos: dict[str, float]) -> float:
        """Retorno esperado da carteira com os pesos dados.
        Ex: 0.12 = 12% ao ano."""
