from __future__ import annotations

from src.contratos.transacao import Transacao
from src.services.validadores import normalizar_data, texto_obrigatorio, valor_positivo


class Receita(Transacao):
    """Representa uma entrada financeira do usuário.

    A classe implementa o contrato ``Transacao`` e é usada tanto pelo motor de
    fluxo de caixa quanto pelas operações CRUD da interface.
    """

    CATEGORIAS_VALIDAS = [
        "geral",
        "salario",
        "trabalho",
        "freelance",
        "extra",
        "investimento",
        "outros",
    ]

    def __init__(
        self,
        descricao: str,
        valor: float,
        data: str,
        categoria: str = "geral",
        fixa: bool = False,
        repetir: bool = False,
        repeticoes: int = 1,
    ):
        self._descricao = texto_obrigatorio(descricao, "descrição")
        self._valor = valor_positivo(valor, "valor da receita")
        self._data = normalizar_data(data, "data da receita")
        self._categoria = self._normalizar_categoria(categoria)
        self._fixa = bool(fixa)
        self._repetir = bool(repetir)
        self._repeticoes = max(1, int(repeticoes))

    @staticmethod
    def _normalizar_categoria(categoria: str) -> str:
        texto = (categoria or "geral").strip().lower()
        return texto if texto else "geral"

    def valor(self) -> float:
        return self._valor

    def data(self) -> str:
        return self._data

    def descricao(self) -> str:
        return self._descricao

    def categoria(self) -> str:
        return self._categoria

    def fixa(self) -> bool:
        return self._fixa

    def repetir(self) -> bool:
        return self._repetir

    def repeticoes(self) -> int:
        return self._repeticoes

    def validar(self) -> bool:
        return self._valor > 0 and bool(self._descricao) and bool(self._data)

    def to_dict(self) -> dict:
        return {
            "descricao": self._descricao,
            "valor": self._valor,
            "data": self._data,
            "categoria": self._categoria,
            "fixa": self._fixa,
            "repetir": self._repetir,
            "repeticoes": self._repeticoes,
        }

    @classmethod
    def from_dict(cls, dados: dict) -> "Receita":
        return cls(
            descricao=dados.get("descricao", ""),
            valor=dados.get("valor", 0),
            data=dados.get("data", ""),
            categoria=dados.get("categoria", "geral"),
            fixa=dados.get("fixa", False),
            repetir=dados.get("repetir", False),
            repeticoes=dados.get("repeticoes", 1),
        )
