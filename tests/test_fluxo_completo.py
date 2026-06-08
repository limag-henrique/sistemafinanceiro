import pytest

from src.models.ativos import Acao
from src.models.despesa import Despesa
from src.models.meta import Meta
from src.models.receita import Receita
from src.services import storage_service
from src.services.transacao_service import TransacaoService


@pytest.fixture
def storage_isolado(monkeypatch, tmp_path):
    base = tmp_path / "data"
    usuarios = base / "usuarios_dados"
    usuarios.mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(storage_service, "BASE_DIR", tmp_path)
    monkeypatch.setattr(storage_service, "DATA_DIR", base)
    monkeypatch.setattr(storage_service, "USERS_DATA_DIR", usuarios)
    monkeypatch.setenv("SISTEMA_FINANCEIRO_USUARIO", "e2e_test")

    # Garante um diretório limpo para o usuário de teste.
    usuario_dir = storage_service.obter_diretorio_usuario("e2e_test")
    if usuario_dir.exists():
        for arquivo in usuario_dir.glob("*.json"):
            arquivo.unlink()

    return usuario_dir


def test_fluxo_completo_receitas_despesas_e_aporte_em_meta(storage_isolado):
    TransacaoService.salvar_objetos("receitas", [
        Receita("Salário", 1000.0, "01/06/2026", "trabalho"),
        Receita("Freelance", 250.0, "05/06/2026", "freelance"),
    ])
    TransacaoService.salvar_objetos("despesas", [
        Despesa("Mercado", 250.0, "02/06/2026", "alimentação"),
    ])

    fluxo = TransacaoService.gerar_fluxo_caixa()

    assert fluxo.calcular_total_receitas() == 1250.0
    assert fluxo.calcular_total_despesas() == 250.0
    assert fluxo.calcular_balanco() == 1000.0
    assert fluxo.saldo_disponivel_aporte() == 200.0

    meta = Meta("Reserva de Emergência", 300.0, 12, taxa_anual=0.0, valor_atual=0.0)
    resultado = TransacaoService.aplicar_aporte_em_meta(meta)

    assert resultado["aporte"] == 25.0
    assert resultado["meta"]["valor_atual"] == 25.0
    assert storage_service.carregar_dados("despesas")[-1]["descricao"] == "Aporte para Reserva de Emergência"
    assert storage_service.carregar_dados("metas")[-1]["valor_atual"] == 25.0


def test_investimento_e_aporte_conservam_fluxo_do_portfolio(storage_isolado):
    ativo = Acao("PETR4", "Petrobras", 1.0, 10.0, "01/06/2026")
    ativo.adicionar_aporte(10.0, "02/06/2026", 10.0, 1.0)

    assert ativo.get_tipo() == "Ação"
    assert ativo.quantidade == 2.0
    assert len(ativo.aportes) == 2
    assert ativo.to_dict()["tipo"] == "Ação"
