from src.services.usuario_service import UsuarioService


def test_usuario_demo_autentica():
    UsuarioService.garantir_usuario_demo()
    assert UsuarioService.autenticar("demo", "demo123") == "demo"
