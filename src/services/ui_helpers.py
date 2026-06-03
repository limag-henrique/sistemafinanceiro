"""Funções auxiliares para mensagens amigáveis na interface Streamlit."""

from __future__ import annotations

import traceback

import streamlit as st

from src.exceptions import SistemaFinanceiroError


def exibir_erro_amigavel(erro: Exception, contexto: str = "operação") -> None:
    """Mostra erros esperados de forma amigável e oculta detalhes técnicos."""
    if isinstance(erro, SistemaFinanceiroError):
        st.error(str(erro))
        return

    st.error(f"Não foi possível concluir a {contexto}. Tente novamente ou revise os dados informados.")
    with st.expander("Detalhes técnicos", expanded=False):
        st.code("".join(traceback.format_exception_only(type(erro), erro)).strip())
