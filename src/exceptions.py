"""Exceções de domínio usadas pelo sistema financeiro.

Este módulo centraliza os erros esperados da aplicação. Assim, o core pode
lançar exceções específicas e a interface consegue convertê-las em mensagens
amigáveis para o usuário, sem expor traceback ou detalhes técnicos.
"""


class SistemaFinanceiroError(Exception):
    """Classe base para erros conhecidos do sistema financeiro."""


class ValidacaoError(SistemaFinanceiroError):
    """Erro lançado quando uma entrada do usuário viola uma regra de validação."""


class DominioError(SistemaFinanceiroError):
    """Erro lançado quando uma regra de negócio do domínio é violada."""


class PersistenciaError(SistemaFinanceiroError):
    """Erro lançado quando há falha ao carregar ou salvar arquivos locais."""


class APIExternaError(SistemaFinanceiroError):
    """Erro lançado quando uma integração externa não responde como esperado."""


class OtimizacaoError(SistemaFinanceiroError):
    """Erro lançado quando o motor matemático de otimização não consegue concluir."""


class AutenticacaoError(SistemaFinanceiroError):
    """Erro lançado em falhas de login, cadastro ou sessão de usuário."""
