from abc import ABC, abstractmethod


class Transacao(ABC):
    """Classe base pra movimentações de dinheiro.

    As classes Receita e Despesa precisam seguir esse modelo,
    conforme os Cartões CRC do projeto.
    """

    @abstractmethod
    def valor(self) -> float:
        """Retorna o valor da transação.

        Returns:
            float: O valor.
        """

    @abstractmethod
    def data(self) -> str:
        """Retorna a data da transação.

        Returns:
            str: Data no formato 'AAAA-MM-DD'.
        """

    @abstractmethod
    def descricao(self) -> str:
        """Retorna a descrição da transação.

        Returns:
            str: Descrição (ex: 'Salário de abril').
        """

    @abstractmethod
    def categoria(self) -> str:
        """Retorna a categoria da transação.

        Returns:
            str: Categoria (ex: 'essencial', 'lazer').
        """

    @abstractmethod
    def validar(self) -> bool:
        """Verifica se os dados estão corretos.

        Returns:
            bool: True se tiver tudo certo, False se não.
        """

    @abstractmethod
    def to_dict(self) -> dict:
        """Transforma a transação num dicionário pra salvar.

        Returns:
            dict: Os dados da transação em formato de dicionário.
        """

    @classmethod
    @abstractmethod
    def from_dict(cls, dados: dict) -> "Transacao":
        """Cria uma Transacao a partir de dados salvos.

        Args:
            dados (dict): Os dados que foram salvos.

        Returns:
            Transacao: A transação recriada.
        """
