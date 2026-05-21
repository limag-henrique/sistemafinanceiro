from datetime import datetime
from src.contratos.transacao import Transacao


class Receita(Transacao):
    def __init__(self, descricao: str, valor: float, data: str, categoria: str = "geral"):
        if valor <= 0:
            raise ValueError("O valor da receita deve ser positivo")

        self._descricao = descricao
        self._valor = float(valor)
        self._data = data
        self._categoria = categoria

        if not self.validar():
            raise ValueError("Data inválida")

    def valor(self) -> float:
        return self._valor

    def data(self) -> str:
        return self._data

    def descricao(self) -> str:
        return self._descricao

    def categoria(self) -> str:
        return self._categoria

    def validar(self) -> bool:
        try:
            datetime.strptime(self._data, "%Y-%m-%d")
            return True
        except ValueError:
            return False

    def to_dict(self) -> dict:
        return {
            "descricao": self._descricao,
            "valor": self._valor,
            "data": self._data,
            "categoria": self._categoria
        }

    @classmethod
    def from_dict(cls, dados: dict) -> "Transacao":
        return cls(
            descricao=dados["descricao"],
            valor=dados["valor"],
            data=dados["data"],
            categoria=dados.get("categoria", "geral")
        )
