from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from src.exceptions import PersistenciaError, ValidacaoError
from src.models.ativos import Acao, FII, RendaFixa

BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
USERS_DATA_DIR = DATA_DIR / "usuarios_dados"

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(USERS_DATA_DIR, exist_ok=True)


def _usuario_seguro(usuario: str | None) -> str:
    usuario = (usuario or "default").strip().lower()
    usuario = re.sub(r"[^a-z0-9_.-]", "_", usuario)
    return usuario or "default"


def obter_usuario_ativo() -> str:
    """@brief Obtém o usuário autenticado no Streamlit com fallback seguro.

    @return Nome do usuário ativo normalizado.
    """
    """Obtém o usuário autenticado no Streamlit, com fallback seguro."""
    try:
        import streamlit as st

        return _usuario_seguro(st.session_state.get("usuario_atual", "default"))
    except (ImportError, AttributeError, KeyError):
        return _usuario_seguro(os.environ.get("SISTEMA_FINANCEIRO_USUARIO", "default"))


def obter_diretorio_usuario(usuario: str | None = None) -> Path:
    """@brief Retorna o diretório de dados do usuário informado.

    @param usuario Nome do usuário opcional.
    @return Caminho do diretório do usuário.
    """
    usuario_ok = _usuario_seguro(usuario or obter_usuario_ativo())
    caminho = USERS_DATA_DIR / usuario_ok
    caminho.mkdir(parents=True, exist_ok=True)
    return caminho


def _caminho(chave: str, usuario: str | None = None) -> Path:
    chave_segura = re.sub(r"[^a-zA-Z0-9_-]", "", chave)
    if not chave_segura:
        raise PersistenciaError("Nome de arquivo de dados inválido.")
    return obter_diretorio_usuario(usuario) / f"{chave_segura}.json"





def _serializar_item(item: Any) -> Any:
    if hasattr(item, "to_dict"):
        return item.to_dict()
    return item


def salvar_dados(chave: str, dados: list, usuario: str | None = None) -> None:
    """@brief Salva uma lista em JSON no espaço do usuário autenticado.

    @param chave Nome do conjunto de dados a persistir.
    @param dados Lista de itens a ser armazenada.
    @param usuario Usuário opcional para isolamento de dados.
    @return None.
    """
    """Salva uma lista em JSON no espaço do usuário autenticado com escrita atômica."""
    caminho = _caminho(chave, usuario)
    caminho_tmp = caminho.with_suffix(".tmp")
    dados_para_salvar = [_serializar_item(item) for item in dados]
    try:
        with open(caminho_tmp, "w", encoding="utf-8") as f:
            json.dump(dados_para_salvar, f, indent=4, ensure_ascii=False)
        
        # Retry os.replace to handle Windows file locking issues (e.g. from antivirus)
        import time
        max_retries = 5
        for attempt in range(max_retries):
            try:
                os.replace(caminho_tmp, caminho)
                break
            except OSError as e:
                if attempt < max_retries - 1:
                    time.sleep(0.1)
                else:
                    raise
    except OSError as exc:
        raise PersistenciaError(f"Não foi possível salvar os dados de {chave}. Detalhe: {str(exc)}") from exc
    finally:
        if caminho_tmp.exists():
            try:
                caminho_tmp.unlink()
            except OSError:
                pass


def _carregar_json(caminho: Path) -> list:
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            dados = json.load(f)
    except json.JSONDecodeError as exc:
        raise PersistenciaError(f"O arquivo {caminho.name} está corrompido ou fora do formato esperado.") from exc
    except OSError as exc:
        raise PersistenciaError(f"Não foi possível ler o arquivo {caminho.name}.") from exc

    if dados is None:
        return []
    if not isinstance(dados, list):
        raise PersistenciaError(f"O arquivo {caminho.name} deveria conter uma lista de registros.")
    return dados


def _reconstruir_investimento(dados: dict) -> Any:
    tipo = str(dados.get("tipo", "")).lower()
    status = str(dados.get("status", "Ativo")).lower()

    # Registros vendidos ou operações especiais possuem campos extras que não
    # fazem parte das subclasses Ativo; por isso permanecem como dicionário.
    if status not in ["ativo", "concluída", "concluida"] or "preco_venda" in dados or dados.get("is_custom"):
        # Garante que aportes é preservado mesmo em registros tipo dicionário
        dados.setdefault("aportes", [])
        return dados

    try:
        if tipo in ["ação", "acao", "bdr", "criptomoeda"]:
            return Acao.from_dict(dados)
        if tipo in ["fii", "etf"]:
            return FII.from_dict(dados)
        if tipo == "renda fixa":
            return RendaFixa.from_dict(dados)
    except (ValueError, KeyError, TypeError, ValidacaoError):
        # Se um registro antigo estiver incompleto, mantém o dicionário para a UI não quebrar.
        dados.setdefault("aportes", [])
        return dados
    return dados


def carregar_dados(chave: str, usuario: str | None = None) -> list:
    """@brief Carrega os dados persistidos de um usuário.

    @param chave Nome do conjunto de dados a ler.
    @param usuario Usuário opcional para isolamento de dados.
    @return Lista com os registros carregados.
    """
    """Carrega dados do usuário autenticado. Não faz fallback para dados legados para garantir isolamento."""
    caminho = _caminho(chave, usuario)

    if caminho.exists():
        dados = _carregar_json(caminho)
    else:
        return []

    if chave == "investimentos":
        return [_reconstruir_investimento(d) if isinstance(d, dict) else d for d in dados]
    return dados


def dados_usuario_existem(chave: str, usuario: str | None = None) -> bool:
    """@brief Verifica se existe um arquivo de dados para a chave informada.

    @param chave Nome do conjunto de dados.
    @param usuario Usuário opcional para isolamento de dados.
    @return True quando o arquivo existe.
    """
    return _caminho(chave, usuario).exists()
