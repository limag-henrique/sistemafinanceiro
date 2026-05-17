from abc import ABC, abstractmethod


class GerenciadorFinanceiro(ABC):
    """Interface do gerenciador de finanças.

    Junta todas as transações e calcula o fluxo de caixa.
    """

    @abstractmethod
    def calcular_balanco(self) -> float:
        """Calcula o saldo total (receitas menos despesas).

        Returns:
            float: O saldo final.
        """

    @abstractmethod
    def adicionar(self, transacao) -> None:
        """Adiciona uma transação no fluxo de caixa.

        Args:
            transacao: A transação que vai entrar.
        """

    @abstractmethod
    def calcular_balanco_mensal(self, mes: int, ano: int) -> float:
        """Calcula o saldo de um mês específico.

        Returns:
            float: O saldo daquele mês.
        """

    @abstractmethod
    def saldo_disponivel_aporte(self) -> float:
        """Retorna quanto sobra pra investir.

        Returns:
            float: O valor disponível pra aporte.
        """
