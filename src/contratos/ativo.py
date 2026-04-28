# Classe base (abstrata) pra representar qualquer ativo financeiro.
# Ações, FIIs, renda fixa, etc. devem herdar dessa classe.

from abc import ABC, abstractmethod


class Ativo(ABC):
    """Classe base pra ativos financeiros. Toda subclasse precisa
    implementar os métodos abstratos abaixo."""

    @abstractmethod
    def get_ticker(self) -> str:
        """Retorna o código do ativo, tipo 'PETR4.SA'."""

    @abstractmethod
    def get_nome(self) -> str:
        """Retorna o nome do ativo, tipo 'Petrobras PN'."""

    @abstractmethod
    def get_tipo(self) -> str:
        """Retorna o tipo: 'acao', 'fii' ou 'renda_fixa'."""

    @abstractmethod
    def preco_atual(self) -> float:
        """Busca e retorna o preço atual do ativo."""

    @abstractmethod
    def valor_mercado(self) -> float:
        """Retorna preço * quantidade (valor total da posição)."""

    @abstractmethod
    def retorno_estimado(self, dias: int) -> float:
        """Projeção de retorno em percentual pra um período de N dias.
        Ex: 0.05 significa 5%."""

    @abstractmethod
    def historico_precos(self, inicio: str, fim: str) -> list[dict]:
        """Retorna histórico de preços entre duas datas (formato 'AAAA-MM-DD').
        Cada item da lista é um dict com 'data' e 'fechamento'."""

    @abstractmethod
    def to_dict(self) -> dict:
        """Converte o ativo pra dicionário, pra salvar em JSON."""

    @classmethod
    @abstractmethod
    def from_dict(cls, dados: dict) -> "Ativo":
        """Cria um ativo a partir de um dicionário salvo."""
