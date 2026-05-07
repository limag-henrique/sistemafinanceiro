from abc import ABC, abstractmethod


class GerenciadorFinanceiro(ABC):
    """Interface do gerenciador financeiro.

    Ele que junta as transações e calcula o fluxo de caixa.
    """

    @abstractmethod
    def calcular_balanco(self) -> float:
        """Calcula o saldo total (Receitas menos Despesas).

        Returns:
            float: O balanço final.
        """
    @abstractmethod
    def adicionar(self, transacao: Transacao) -> None:
        """ Adiciona uma transação ao fluxo de caixa.
        Args:
            transacao (Transacao): A transação que será adicionada.
        """ 

    @abstractmethod
    def calcular_balanco_mensal(self, mes: int, ano: int) -> float:
         """Calcula o balanço mensal do fluxo de caixa.

          Returns:
            float: O saldo mensal disponível.
        """

    @abstractmethod
    def saldo_disponivel_aporte(self) -> float:
         """Pega o saldo disponível para aporte.
         Returns:
            float: O valor disponível para aporte.
        """
