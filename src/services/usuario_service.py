from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

from src.exceptions import AutenticacaoError, PersistenciaError
from src.services.storage_service import DATA_DIR, obter_diretorio_usuario
from src.services.validadores import texto_obrigatorio

USERS_FILE = DATA_DIR / "usuarios.json"


def _normalizar_login(login: str) -> str:
    login = texto_obrigatorio(login, "usuário").strip().lower()
    if len(login) < 3:
        raise AutenticacaoError("O usuário deve ter pelo menos 3 caracteres.")
    if not re.fullmatch(r"[a-z0-9_.-]+", login):
        raise AutenticacaoError("Use apenas letras, números, ponto, hífen ou sublinhado no usuário.")
    return login


def _hash_senha(senha: str) -> str:
    senha = texto_obrigatorio(senha, "senha")
    if len(senha) < 4:
        raise AutenticacaoError("A senha deve ter pelo menos 4 caracteres.")
    return hashlib.sha256(senha.encode("utf-8")).hexdigest()


def _carregar_usuarios() -> dict:
    if not USERS_FILE.exists():
        return {}
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            dados = json.load(f)
    except json.JSONDecodeError as exc:
        raise PersistenciaError("O cadastro de usuários está corrompido.") from exc
    except OSError as exc:
        raise PersistenciaError("Não foi possível carregar o cadastro de usuários.") from exc
    return dados if isinstance(dados, dict) else {}


def _salvar_usuarios(usuarios: dict) -> None:
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(usuarios, f, indent=4, ensure_ascii=False)
    except OSError as exc:
        raise PersistenciaError("Não foi possível salvar o cadastro de usuários.") from exc


class UsuarioService:
    """@brief Serviço de autenticação local para separar dados por perfil."""

    @staticmethod
    def garantir_usuario_demo() -> None:
        """@brief Garante a existência do usuário de demonstração.

        @return None.
        """
        usuarios = _carregar_usuarios()
        if "demo" not in usuarios:
            usuarios["demo"] = {
                "senha_hash": _hash_senha("demo123"),
                "nome": "Usuário Demonstração",
            }
            _salvar_usuarios(usuarios)
            obter_diretorio_usuario("demo")

    @staticmethod
    def cadastrar(login: str, senha: str, nome: str | None = None) -> str:
        """@brief Cadastra um novo usuário local.

        @param login Login do usuário.
        @param senha Senha em texto puro.
        @param nome Nome exibido opcional.
        @return Login normalizado do usuário criado.
        """
        login_ok = _normalizar_login(login)
        senha_hash = _hash_senha(senha)
        nome_ok = (nome or login_ok).strip() or login_ok

        usuarios = _carregar_usuarios()
        if login_ok in usuarios:
            raise AutenticacaoError("Já existe um usuário cadastrado com esse login.")

        usuarios[login_ok] = {"senha_hash": senha_hash, "nome": nome_ok}
        _salvar_usuarios(usuarios)
        obter_diretorio_usuario(login_ok)
        return login_ok

    @staticmethod
    def autenticar(login: str, senha: str) -> str:
        """@brief Autentica um usuário local com senha hash.

        @param login Login do usuário.
        @param senha Senha em texto puro.
        @return Login autenticado.
        """
        UsuarioService.garantir_usuario_demo()
        login_ok = _normalizar_login(login)
        senha_hash = _hash_senha(senha)
        usuarios = _carregar_usuarios()
        usuario = usuarios.get(login_ok)
        if not usuario or usuario.get("senha_hash") != senha_hash:
            raise AutenticacaoError("Usuário ou senha inválidos.")
        obter_diretorio_usuario(login_ok)
        return login_ok

    @staticmethod
    def obter_nome(login: str) -> str:
        """@brief Retorna o nome cadastrado de um usuário.

        @param login Login do usuário.
        @return Nome exibido ou o próprio login quando não houver cadastro.
        """
        usuarios = _carregar_usuarios()
        return usuarios.get(login, {}).get("nome", login)
