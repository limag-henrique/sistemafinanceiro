import pytest

from src.models.meta import Meta
from src.models.receita import Receita
from src.models.despesa import Despesa
from src.models.fluxo_caixa import GerenciadorFinanceiro
from src.services.cofrinho import Cofrinho
from src.services.transacao_service import TransacaoService
from src.services import storage_service


@pytest.fixture
def usuario_temporario(monkeypatch, tmp_path):
    base = tmp_path / "data"
    usuarios = base / "usuarios_dados"
    usuarios.mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(storage_service, "BASE_DIR", tmp_path)
    monkeypatch.setattr(storage_service, "DATA_DIR", base)
    monkeypatch.setattr(storage_service, "USERS_DATA_DIR", usuarios)
    monkeypatch.setenv("SISTEMA_FINANCEIRO_USUARIO", "teste_meta")

    usuario_dir = storage_service.obter_diretorio_usuario("teste_meta")
    for arquivo in usuario_dir.glob("*.json"):
        arquivo.unlink()

    return usuario_dir


def test_cofrinho_usa_mesma_formula_da_meta(usuario_temporario):
    meta = Meta("Reserva", 1200.0, 12, taxa_anual=0.10, valor_atual=0.0)

    assert Cofrinho.calcular_aporte_mensal(1200.0, 12, 0.10) == pytest.approx(meta.calcular_aporte_mensal(), rel=1e-6)


def test_fluxo_e2e_receita_despesa_e_aporte_atualizam_saldo(usuario_temporario):
    TransacaoService.salvar_objetos("receitas", [Receita("Salario", 1000.0, "01/06/2026", "trabalho")])
    TransacaoService.salvar_objetos("despesas", [Despesa("Mercado", 200.0, "02/06/2026", "alimentação")])

    fluxo = TransacaoService.gerar_fluxo_caixa()
    assert fluxo.calcular_balanco() == 800.0
    assert fluxo.saldo_disponivel_aporte() == 160.0

    meta = Meta("Reserva", 500.0, 12, taxa_anual=0.0, valor_atual=0.0)
    resultado = TransacaoService.aplicar_aporte_em_meta(meta)

    assert resultado["aporte"] == pytest.approx(41.67, rel=1e-2)
    assert resultado["meta"]["valor_atual"] == pytest.approx(41.67, rel=1e-2)
    assert storage_service.carregar_dados("metas")[-1]["valor_atual"] == pytest.approx(41.67, rel=1e-2)
