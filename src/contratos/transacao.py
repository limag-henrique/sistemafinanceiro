from abc import ABC, abstractmethod


class Transacao(ABC):
    """Classe base para movimentações financeiras.

    Define o contrato para as classes Receita e Despesa, seguindo
    a modelagem de Cartões CRC do projeto.
    """

    @abstractmethod
    def get_valor(self) -> float:
        """Pega o valor da transação.

        Returns:
            float: O valor.
        """

    @abstractmethod
    def get_data(self) -> str:
        """Pega a data da transação.

        Returns:
            str: Data no formato 'AAAA-MM-DD'.
        """

    @abstractmethod
    def get_descricao(self) -> str:
        """Pega a descrição da transação.

        Returns:
            str: Descrição (ex: 'Salário de abril').
        """

    @abstractmethod
    def get_categoria(self) -> str:
        """Pega a categoria da transação.

        Returns:
            str: Categoria (ex: 'essencial', 'lazer').
        """

    @abstractmethod
    def validar(self) -> bool:
        """Verifica se os dados estão consistentes.

        Returns:
            bool: True se estiver tudo ok, False se não.
        """

    @abstractmethod
    def to_dict(self) -> dict:
        """Converte a transação para dicionário.

        Returns:
            dict: Os dados da transação pra salvar em JSON.
        """

    @classmethod
    @abstractmethod
    def from_dict(cls, dados: dict) -> "Transacao":
        """Cria uma Transacao a partir de um dicionário.

        Args:
            dados (dict): Os dados salvos.

        Returns:
            Transacao: A transação recriada.
        """
