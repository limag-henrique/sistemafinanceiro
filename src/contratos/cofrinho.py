from abc import ABC, abstractmethod


class MetaFinanceira(ABC):
    """Interface para metas de economia (os cofrinhos).

    Define o básico para acompanhar o progresso de um objetivo financeiro.
    """

    @abstractmethod
    def __init__(self, nome: str, valor_alvo: float, prazo_meses: int) -> None:
        """Cria uma nova meta.

        Args:
            nome (str): O nome da meta (ex: 'Viagem').
            valor_alvo (float): Quanto dinheiro precisa juntar.
            prazo_meses (int): Em quantos meses quer alcançar.
        """

    @abstractmethod
    def adicionar_aporte(self, valor: float) -> None:
        """Adiciona dinheiro na meta.

        Args:
            valor (float): O valor depositado no cofrinho.
        """

    @abstractmethod
    def calcular_viabilidade(self, taxa_selic: float) -> float:
        """Calcula quanto tempo falta pra bater a meta considerando os juros.

        Args:
            taxa_selic (float): A taxa de juros atual.

        Returns:
            float: Tempo restante estimado ou chance de dar certo.
        """
        
    @abstractmethod
    def calcular_aporte_mensal(self) -> float:
        """Calcula o valor necessário de aporte mensal.

        Returns:
            float: O valor estimado de aporte mensal.
        """

    @abstractmethod
    def obter_taxa_com_fallback(self) -> float:
        """Pega a taxa financeira usada no cálculo da meta.

        Returns:
            float: A taxa financeira usada no cálculo.
        """

    @abstractmethod
    def get_progresso(self) -> float:
        """Pega o percentual de progresso da meta financeira.

        Returns:
            float: O percentual de conclusão da meta.
        """
