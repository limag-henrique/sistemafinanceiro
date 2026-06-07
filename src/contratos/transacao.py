from abc import ABC, abstractmethod


class Transacao(ABC):
    """
    @brief Define a interface comum para movimentos financeiros do sistema.
    """

    @abstractmethod
    def valor(self) -> float:
        """
        @brief Retorna o valor monetário da transação.
        @return Valor da transação.
        """

    @abstractmethod
    def data(self) -> str:
        """
        @brief Retorna a data associada à transação.
        @return Data no formato ISO.
        """

    @abstractmethod
    def descricao(self) -> str:
        """
        @brief Retorna a descrição textual da transação.
        @return Texto descritivo da movimentação.
        """

    @abstractmethod
    def categoria(self) -> str:
        """
        @brief Retorna a categoria da transação.
        @return Categoria associada à movimentação.
        """

    @abstractmethod
    def validar(self) -> bool:
        """
        @brief Verifica se a transação está em um estado válido.
        @return True quando os dados são válidos.
        """

    @abstractmethod
    def to_dict(self) -> dict:
        """
        @brief Serializa a transação para persistência.
        @return Dicionário com os dados da transação.
        """

    @classmethod
    @abstractmethod
    def from_dict(cls, dados: dict) -> "Transacao":
        """
        @brief Reconstrói uma transação a partir de dados salvos.
        @param dados Dados serializados da transação.
        @return Nova instância reconstruída.
        """
