import os
from src.app import inicializar_dados_usuario, carregar_dados
from src.services.usuario_service import UsuarioService
from src.services.storage_service import USERS_DATA_DIR
import streamlit as st

# Simulate streamlit environment
class DummySessionState(dict):
    def __getattr__(self, key):
        if key in self:
            return self[key]
        raise AttributeError(f"no attribute {key}")
    def __setattr__(self, key, value):
        self[key] = value
    def get(self, key, default=None):
        return super().get(key, default)

def run_test():
    # Setup test
    st.session_state = DummySessionState()
    
    # 1. Register a new user
    login = UsuarioService.cadastrar("testuser99", "password123", "Test User")
    
    # 2. Simulate login state
    st.session_state.usuario_atual = login
    st.session_state.usuario_dados_carregados = None
    
    # 3. Call inicializar
    try:
        inicializar_dados_usuario()
    except Exception as e:
        print("Error in inicializar:", e)
        
    print("Investimentos do testuser99:")
    print(st.session_state.get('investimentos', 'Nao encontrado'))
    
if __name__ == '__main__':
    run_test()
