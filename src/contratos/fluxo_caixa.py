from abc import ABC, abstractmethod


class IGerenciadorFinanceiro(ABC):
    """Interface do gerenciador financeiro.

    Ele que junta as transações e calcula o fluxo de caixa.
    """

    @abstractmethod
    def calcular_balanco(self) -> float:
        """Calcula o saldo total (Receitas menos Despesas).

        Returns:
            float: O balanço final.
        """
