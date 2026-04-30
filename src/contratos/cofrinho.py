from abc import ABC, abstractmethod


class Meta(ABC):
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
