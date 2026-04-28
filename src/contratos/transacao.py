# Classe base pra transações (receitas e despesas).
# Segue a modelagem dos Cartões CRC do projeto.

from abc import ABC, abstractmethod

class Transacao(ABC):
    """Classe base pra qualquer movimentação financeira.
    Receita e Despesa herdam dessa aqui."""

    @abstractmethod
    def get_valor(self) -> float:
        """Valor da transação."""

    @abstractmethod
    def get_data(self) -> str:
        """Data no formato 'AAAA-MM-DD'."""

    @abstractmethod
    def get_descricao(self) -> str:
        """Descrição livre, tipo 'Salário de abril'."""

    @abstractmethod
    def get_categoria(self) -> str:
        """Categoria: 'essencial', 'lazer', 'salario', etc."""

    @abstractmethod
    def validar(self) -> bool:
        """Checa se a transação tá válida.
        Ex: receita precisa ter valor positivo."""

    @abstractmethod
    def to_dict(self) -> dict:
        """Converte pra dicionário, pra salvar em JSON."""

    @classmethod
    @abstractmethod
    def from_dict(cls, dados: dict) -> "Transacao":
        """Cria uma transação a partir de um dicionário salvo."""
