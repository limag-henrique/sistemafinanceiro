from __future__ import annotations

from src.contratos.transacao import Transacao
from src.services.validadores import categoria_valida, normalizar_data, texto_obrigatorio, valor_positivo


class Despesa(Transacao):
    """Representa uma saída financeira do usuário."""

    CATEGORIAS_VALIDAS = [
        "essencial",
        "alimentação",
        "transporte",
        "lazer",
        "moradia",
        "educação",
        "saúde",
        "transferência",
        "investimento",
        "outros",
    ]

    def __init__(
        self,
        descricao: str,
        valor: float,
        data: str,
        categoria: str = "outros",
        repetir: bool = False,
        repeticoes: int = 1,
    ):
        self._descricao = texto_obrigatorio(descricao, "descrição")
        self._valor = valor_positivo(valor, "valor da despesa")
        self._data = normalizar_data(data, "data da despesa")
        self._categoria = categoria_valida(categoria or "outros", self.CATEGORIAS_VALIDAS)
        self._repetir = bool(repetir)
        self._repeticoes = max(1, int(repeticoes))

    def valor(self) -> float:
        return self._valor

    def data(self) -> str:
        return self._data

    def descricao(self) -> str:
        return self._descricao

    def categoria(self) -> str:
        return self._categoria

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
            "repetir": self._repetir,
            "repeticoes": self._repeticoes,
        }

    @classmethod
    def from_dict(cls, dados: dict) -> "Despesa":
        cat = dados.get("categoria", "outros")
        mapa_legado = {
            "alimentacao": "alimentação",
            "educacao": "educação",
            "saude": "saúde",
            "transferencia": "transferência",
        }
        if cat in mapa_legado:
            cat = mapa_legado[cat]
            
        return cls(
            descricao=dados.get("descricao", ""),
            valor=dados.get("valor", 0),
            data=dados.get("data", ""),
            categoria=cat,
            repetir=dados.get("repetir", False),
            repeticoes=dados.get("repeticoes", 1),
        )
