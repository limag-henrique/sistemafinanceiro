from abc import ABC, abstractmethod


class MetaFinanceira(ABC):
    """Interface pros cofrinhos (metas de economia).

    Define o que toda meta financeira precisa ter.
    """

    @abstractmethod
    def __init__(self, nome: str, valor_alvo: float, prazo_meses: int) -> None:
        """Cria uma nova meta.

        Args:
            nome (str): Nome da meta (ex: 'Viagem').
            valor_alvo (float): Quanto quer juntar.
            prazo_meses (int): Em quantos meses quer chegar lá.
        """

    @abstractmethod
    def adicionar_aporte(self, valor: float) -> None:
        """Coloca dinheiro na meta.

        Args:
            valor (float): Quanto vai depositar.
        """

    @abstractmethod
    def calcular_viabilidade(self, taxa_selic: float) -> float:
        """Calcula se dá pra bater a meta no prazo, considerando os juros.

        Args:
            taxa_selic (float): A taxa de juros atual.

        Returns:
            float: Tempo que falta ou chance de conseguir.
        """

    @abstractmethod
    def calcular_aporte_mensal(self) -> float:
        """Calcula quanto precisa depositar por mês.

        Returns:
            float: O valor mensal necessário.
        """

    @abstractmethod
    def obter_taxa_com_fallback(self) -> float:
        """Pega a taxa usada no cálculo da meta.

        Returns:
            float: A taxa financeira.
        """

    @abstractmethod
    def get_progresso(self) -> float:
        """Retorna quanto já completou da meta, em porcentagem.

        Returns:
            float: O percentual de conclusão.
        """
