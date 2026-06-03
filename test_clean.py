import os
import sys
# Set env var so obter_usuario_ativo uses it
os.environ["SISTEMA_FINANCEIRO_USUARIO"] = "testuser_clean"

from src.app import _dados_iniciais_investimentos
from src.services.usuario_service import UsuarioService
from src.services.storage_service import carregar_dados, salvar_dados, _caminho

def test():
    UsuarioService.cadastrar("testuser_clean", "123456", "Test User Clean")
    invs = carregar_dados("investimentos")
    print("Invs for testuser_clean:", invs)
    
if __name__ == "__main__":
    test()
