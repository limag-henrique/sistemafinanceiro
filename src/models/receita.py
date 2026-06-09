from __future__ import annotations

from src.contratos.transacao import Transacao
from src.services.validadores import categoria_valida, normalizar_data, texto_obrigatorio, valor_positivo


class Receita(Transacao):
    """
    @brief Representa uma entrada financeira do usuário.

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
        "aluguel",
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
        return categoria_valida(categoria or "geral", Receita.CATEGORIAS_VALIDAS, "categoria da receita")

    def valor(self) -> float:
        """
        @brief Retorna o valor da receita.
        @return Montante monetário da receita.
        """
        return self._valor

    def data(self) -> str:
        """
        @brief Retorna a data da receita.
        @return Data da movimentação.
        """
        return self._data

    def descricao(self) -> str:
        """
        @brief Retorna a descrição da receita.
        @return Texto descritivo da entrada.
        """
        return self._descricao

    def categoria(self) -> str:
        """
        @brief Retorna a categoria da receita.
        @return Categoria da movimentação.
        """
        return self._categoria

    def fixa(self) -> bool:
        """
        @brief Indica se a receita é fixa.
        @return True para receita recorrente fixa.
        """
        return self._fixa

    def repetir(self) -> bool:
        """
        @brief Indica se a receita deve se repetir.
        @return True quando a receita é recorrente.
        """
        return self._repetir

    def repeticoes(self) -> int:
        """
        @brief Retorna a quantidade de repetições da receita.
        @return Número de recorrências da receita.
        """
        return self._repeticoes

    def validar(self) -> bool:
        """
        @brief Verifica se a receita é válida.
        @return True quando os dados da receita estão consistentes.
        """
        return self._valor > 0 and bool(self._descricao) and bool(self._data)

    def to_dict(self) -> dict:
        """
        @brief Serializa a receita para persistência.
        @return Dicionário com os dados da receita.
        """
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
