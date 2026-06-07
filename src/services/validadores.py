"""@file src/services/validadores.py
Validações reutilizáveis de dados financeiros e entradas do usuário.

Validadores reutilizáveis da camada de serviço.
As páginas Streamlit usam estes validadores indiretamente por meio dos modelos e
serviços. Isso evita duplicação de regras e garante programação defensiva para
valores negativos, datas inconsistentes, campos obrigatórios e tickers inválidos.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any, Iterable, Sequence

from src.exceptions import ValidacaoError

_FORMATOS_DATA = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y")


def texto_obrigatorio(valor: Any, nome_campo: str) -> str:
    """Valida e normaliza um campo textual obrigatório."""
    texto = "" if valor is None else str(valor).strip()
    if not texto:
        raise ValidacaoError(f"O campo '{nome_campo}' é obrigatório.")
    return texto


def valor_positivo(valor: Any, nome_campo: str = "valor") -> float:
    """Converte um valor numérico e exige que seja maior que zero."""
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        raise ValidacaoError(f"O campo '{nome_campo}' deve ser numérico.")

    if numero <= 0:
        raise ValidacaoError(f"O campo '{nome_campo}' deve ser maior que zero.")
    return numero


def valor_nao_negativo(valor: Any, nome_campo: str = "valor") -> float:
    """Converte um valor numérico e exige que não seja negativo."""
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        raise ValidacaoError(f"O campo '{nome_campo}' deve ser numérico.")

    if numero < 0:
        raise ValidacaoError(f"O campo '{nome_campo}' não pode ser negativo.")
    return numero


def inteiro_positivo(valor: Any, nome_campo: str = "valor") -> int:
    """Converte um valor para inteiro positivo."""
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        raise ValidacaoError(f"O campo '{nome_campo}' deve ser um número inteiro.")

    if numero <= 0:
        raise ValidacaoError(f"O campo '{nome_campo}' deve ser maior que zero.")
    return numero


def normalizar_data(valor: Any, nome_campo: str = "data") -> str:
    """Normaliza datas para o formato ISO ``AAAA-MM-DD``.

    Aceita objetos ``date``/``datetime`` e textos nos formatos ``AAAA-MM-DD``,
    ``DD/MM/AAAA`` ou ``DD-MM-AAAA``.
    """
    if isinstance(valor, datetime):
        return valor.date().isoformat()
    if isinstance(valor, date):
        return valor.isoformat()

    texto = texto_obrigatorio(valor, nome_campo)
    for formato in _FORMATOS_DATA:
        try:
            return datetime.strptime(texto, formato).date().isoformat()
        except ValueError:
            continue

    raise ValidacaoError(
        f"O campo '{nome_campo}' deve estar em uma data válida no formato DD/MM/AAAA ou AAAA-MM-DD."
    )


def formatar_data_br(valor: Any) -> str:
    """Converte uma data aceita pelo sistema para ``DD/MM/AAAA``."""
    iso = normalizar_data(valor)
    return datetime.strptime(iso, "%Y-%m-%d").strftime("%d/%m/%Y")


def categoria_valida(categoria: Any, categorias_validas: Sequence[str], nome_campo: str = "categoria") -> str:
    """Valida categoria contra uma lista permitida de valores."""
    categoria_norm = texto_obrigatorio(categoria, nome_campo).lower().strip()
    
    mapa_legado = {
        "alimentacao": "alimentação",
        "educacao": "educação",
        "saude": "saúde",
        "transferencia": "transferência",
        "acao": "ação",
        "acoes": "ações",
    }
    categoria_norm = mapa_legado.get(categoria_norm, categoria_norm)

    mapa = {c.lower().strip(): c for c in categorias_validas}
    if categoria_norm not in mapa:
        permitidas = ", ".join(categorias_validas)
        raise ValidacaoError(f"Categoria inválida. Use uma das opções: {permitidas}.")
    return mapa[categoria_norm]


def ticker_valido(ticker: Any, obrigatorio: bool = True) -> str:
    """Valida tickers financeiros usados nas integrações de mercado."""
    texto = "" if ticker is None else str(ticker).strip().upper()
    if not texto:
        if obrigatorio:
            raise ValidacaoError("O ticker do ativo é obrigatório.")
        return ""

    if len(texto) > 20 or not re.fullmatch(r"[A-Z0-9.=-]+", texto):
        raise ValidacaoError("Ticker inválido. Use apenas letras, números, ponto, hífen ou '='.")
    return texto


def lista_nao_vazia(valores: Iterable[Any], nome_campo: str = "lista") -> list[Any]:
    """Garante que uma coleção tenha ao menos um item."""
    lista = list(valores or [])
    if not lista:
        raise ValidacaoError(f"A lista '{nome_campo}' não pode ficar vazia.")
    return lista
