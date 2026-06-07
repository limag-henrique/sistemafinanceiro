from abc import ABC, abstractmethod


class GerenciadorFinanceiro(ABC):
    """
    @brief Define a interface para o cálculo do fluxo de caixa.
    """

    @abstractmethod
    def calcular_balanco(self) -> float:
        """
        @brief Calcula o saldo líquido do fluxo de caixa.
        @return Saldo final entre receitas e despesas.
        """

    @abstractmethod
    def adicionar(self, transacao) -> None:
        """
        @brief Adiciona uma transação ao gerenciador financeiro.
        @param transacao Transação a ser registrada no fluxo de caixa.
        """

    @abstractmethod
    def calcular_balanco_mensal(self, mes: int, ano: int) -> float:
        """
        @brief Calcula o saldo de um mês e ano específicos.
        @param mes Mês a ser analisado.
        @param ano Ano a ser analisado.
        @return Saldo líquido do período informado.
        """

    @abstractmethod
    def saldo_disponivel_aporte(self) -> float:
        """
        @brief Indica o valor disponível para aportes de investimento.
        @return Montante sugerido para aporte.
        """
