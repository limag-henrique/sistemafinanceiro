"""@file src/services/ui_helpers.py
Funções utilitárias de mensagens e tratamento amigável de erros na UI.

Funções auxiliares para mensagens amigáveis na interface Streamlit.
Nenhum stack trace chega ao usuário final — erros técnicos ficam
escondidos em expanders opcionais, visíveis só para debug.
"""
 
from __future__ import annotations
 
from pathlib import Path
import traceback
 
import streamlit as st
import streamlit.components.v1 as components
 
from src.exceptions import (
    APIExternaError,
    AutenticacaoError,
    DominioError,
    OtimizacaoError,
    PersistenciaError,
    SistemaFinanceiroError,
    ValidacaoError,
)

_COMPONENT_DIR = Path(__file__).resolve().parents[1] / "components" / "currency_input"
_currency_input_component = components.declare_component(
    "currency_input",
    path=str(_COMPONENT_DIR),
)


def formatar_moeda_br(valor: float | int | str | None) -> str:
    """Formata um valor numerico no padrao brasileiro, sem simbolo."""
    try:
        numero = float(valor or 0)
    except (TypeError, ValueError):
        numero = 0.0

    texto = f"{numero:,.2f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def parse_moeda_br(valor: float | int | str | None) -> float:
    """Converte texto monetario brasileiro para float."""
    if valor is None:
        return 0.0
    if isinstance(valor, (float, int)):
        return float(valor)

    texto = str(valor).strip()
    if not texto:
        return 0.0

    texto = texto.replace("R$", "").replace(" ", "")
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    else:
        texto = texto.replace(".", "")
        if texto.isdigit():
            texto = f"{int(texto) / 100:.2f}"

    try:
        return float(texto)
    except ValueError:
        return 0.0


def moeda_input(
    label: str,
    *,
    value: float = 0.0,
    key: str,
    min_value: float = 0.0,
    help: str | None = None,
) -> float:
    """Exibe um input monetario com mascara de centavos e retorna float."""
    valor = _currency_input_component(
        label=label,
        value=formatar_moeda_br(value),
        min_value=min_value,
        help=help,
        key=key,
        default=float(value),
    )
    valor_float = parse_moeda_br(valor)
    return max(float(min_value), valor_float)
 
# ---------------------------------------------------------------------------
# Mapeamento de exceções → mensagens amigáveis
# ---------------------------------------------------------------------------
 
_MENSAGENS: dict[type, str] = {
    ValidacaoError:    "Verifique os dados informados e tente novamente.",
    DominioError:      "A operação não é permitida pelas regras do sistema.",
    PersistenciaError: "Não foi possível salvar ou carregar os dados. Verifique se o arquivo não está corrompido.",
    APIExternaError:   "Não conseguimos obter dados atualizados. Usando o último valor conhecido ou tente novamente mais tarde.",
    OtimizacaoError:   "O cálculo de otimização não convergiu. Tente com outros ativos ou período diferente.",
    AutenticacaoError: "Sessão inválida ou credenciais incorretas. Faça login novamente.",
}
 
# ---------------------------------------------------------------------------
# Função principal
# ---------------------------------------------------------------------------
 
def exibir_erro_amigavel(erro: Exception, contexto: str = "operação") -> None:
    """Exibe erros de forma amigável no Streamlit, sem expor stack trace ao usuário.
 
    Comportamento por tipo:
        - ValidacaoError      → st.warning  (erro do usuário, não técnico)
        - APIExternaError     → st.warning  (dado do cache pode estar em uso)
        - SistemaFinanceiroError (outros) → st.error com mensagem específica
        - Exception genérica  → st.error genérico + detalhes técnicos em expander
 
    Args:
        erro:     exceção capturada.
        contexto: descrição da ação que falhou (ex: 'cadastro do investimento').
    """
    # Erros de validação — culpa do usuário, tom mais suave
    if isinstance(erro, ValidacaoError):
        st.warning(f"{erro}")
        return
 
    # Erros de API — sistema funcionando, dado pode ser do cache
    if isinstance(erro, APIExternaError):
        st.warning(f"{_MENSAGENS[APIExternaError]}\n\nDetalhe: {erro}")
        return
 
    # Demais erros de domínio conhecidos — mensagem específica por tipo
    for tipo_erro, mensagem in _MENSAGENS.items():
        if isinstance(erro, tipo_erro):
            st.error(mensagem)
            _exibir_detalhes_tecnicos(erro)
            return
 
    # Erro genérico inesperado — mensagem neutra + detalhes escondidos
    st.error(
        f"Não foi possível concluir a **{contexto}**. "
        "Tente novamente ou revise os dados informados."
    )
    _exibir_detalhes_tecnicos(erro)
 
 
def exibir_aviso_cache(endpoint: str, atualizado_em: str | None = None) -> None:
    """Exibe aviso quando um dado veio do cache offline, não da API ao vivo.
 
    Chamado por taxa_service e yfinance_client quando usam cache como fallback.
 
    Args:
        endpoint:      nome do dado em cache (ex: 'Selic', 'PETR4').
        atualizado_em: timestamp do último valor real (ex: '2025-06-02T14:30:00').
 
    Examples:
        >>> exibir_aviso_cache("Selic", "2025-06-02T14:30:00")
    """
    msg = f"Dado de **{endpoint}** obtido do cache local"
    if atualizado_em:
        # Formata "2025-06-02T14:30:00" → "02/06/2025 às 14:30"
        try:
            from datetime import datetime
            dt = datetime.fromisoformat(atualizado_em)
            msg += f" (atualizado em {dt.strftime('%d/%m/%Y às %H:%M')})"
        except ValueError:
            msg += f" (atualizado em {atualizado_em})"
    msg += ". Os valores podem não refletir a cotação atual."
    st.caption(msg)
 
 
def exibir_sucesso(mensagem: str) -> None:
    """Exibe mensagem de sucesso padronizada.
 
    Args:
        mensagem: texto a exibir (ex: 'PETR4 adicionado com sucesso!').
    """
    st.success(mensagem)

def feedback_sucesso(mensagem: str) -> None:
    """Agenda um feedback de sucesso temporário (toast) para ser exibido após um rerun.

    Args:
        mensagem: texto a exibir.
    """
    if "mensagens_sucesso" not in st.session_state:
        st.session_state.mensagens_sucesso = []
    st.session_state.mensagens_sucesso.append(mensagem)

def mostrar_feedbacks_pendentes() -> None:
    """Exibe feedbacks de sucesso que foram agendados antes de um st.rerun()."""
    if "mensagens_sucesso" in st.session_state and st.session_state.mensagens_sucesso:
        for msg in st.session_state.mensagens_sucesso:
            st.toast(msg)
        st.session_state.mensagens_sucesso.clear()
 
 
def exibir_info_offline() -> None:
    """Exibe banner de aviso quando o sistema detecta ausência de conexão."""
    st.success(
        "**Modo offline detectado.** "
        "Os dados exibidos são os últimos valores conhecidos salvos localmente. "
        "Conecte-se à internet para obter cotações atualizadas."
    )
 
 
# ---------------------------------------------------------------------------
# Helper interno
# ---------------------------------------------------------------------------
 
def _exibir_detalhes_tecnicos(erro: Exception) -> None:
    """Exibe detalhes técnicos do erro em expander colapsado (só para debug).
 
    Nunca chamado diretamente pela UI — apenas por exibir_erro_amigavel().
    """
    with st.expander("Detalhes técnicos (para suporte)", expanded=False):
        st.code(
            "".join(traceback.format_exception_only(type(erro), erro)).strip(),
            language="python",
        )
 
