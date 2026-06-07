from abc import ABC, abstractmethod


class MetaFinanceira(ABC):
    """
    @brief Define a interface para metas financeiras do sistema.
    """

    @abstractmethod
    def __init__(self, nome: str, valor_alvo: float, prazo_meses: int) -> None:
        """
        @brief Cria uma nova meta financeira.
        @param nome Nome da meta.
        @param valor_alvo Valor desejado para a meta.
        @param prazo_meses Prazo em meses para atingir a meta.
        """

    @abstractmethod
    def adicionar_aporte(self, valor: float) -> None:
        """
        @brief Adiciona um aporte à meta financeira.
        @param valor Valor depositado na meta.
        """

    @abstractmethod
    def calcular_viabilidade(self, taxa_selic: float) -> float:
        """
        @brief Avalia a viabilidade da meta com base em uma taxa de juros.
        @param taxa_selic Taxa Selic usada no cálculo.
        @return Indicador de viabilidade calculado.
        """

    @abstractmethod
    def calcular_aporte_mensal(self) -> float:
        """
        @brief Calcula o valor mensal necessário para atingir a meta.
        @return Valor recomendado por mês.
        """

    @abstractmethod
    def obter_taxa_com_fallback(self) -> float:
        """
        @brief Obtém a taxa utilizada no cálculo da meta.
        @return Taxa financeira aplicada.
        """

    @abstractmethod
    def get_progresso(self) -> float:
        """
        @brief Retorna o percentual de conclusão da meta.
        @return Progresso da meta em porcentagem.
        """
