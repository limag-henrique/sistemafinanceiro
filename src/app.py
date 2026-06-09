import streamlit as st
from pathlib import Path

from src.services.storage_service import carregar_dados, salvar_dados
from src.services.ui_helpers import exibir_erro_amigavel, mostrar_feedbacks_pendentes, feedback_sucesso
from src.services.usuario_service import UsuarioService

st.set_page_config(
    page_title="Sistema Financeiro",
    page_icon="src/assets/UFMG.png",
    layout="wide",
)

st.markdown(
    """
    <style>
        footer {visibility: hidden;}
        header [data-testid="stStatusWidget"] {display: none;}
        /* Ocultar o link de âncora (ícone de cópia) nos títulos */
        .stApp h1 a, .stApp h2 a, .stApp h3 a, .stApp h4 a, .stApp h5 a, .stApp h6 a {
            display: none !important;
        }
        /* Layout mais compacto: margens, paddings e botões menores */
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 1rem;
        }
        .stButton > button {
            padding: 0.2rem 0.5rem !important;
            height: auto !important;
            min-height: 2rem !important;
            line-height: 1.2 !important;
            font-size: 0.85rem !important;
        }
        div[data-testid="stForm"] {
            padding: 1rem;
        }
        /* Tema Verde Global */
        .stButton > button[kind="primary"] {
            background-color: #1B5E20 !important;
            border-color: #1B5E20 !important;
            color: white !important;
        }
        .stButton > button[kind="primary"]:hover {
            background-color: #2E7D32 !important;
            border-color: #2E7D32 !important;
        }
        div[data-testid="stToast"] {
            background-color: #1B5E20 !important;
            color: white !important;
            border-color: #2E7D32 !important;
        }
        div[data-testid="stToast"] * {
            color: white !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

BASE_DIR = Path(__file__).parent


def tela_login() -> None:
    """Exibe login/cadastro antes de carregar dados financeiros."""
    UsuarioService.garantir_usuario_demo()

    st.title("Sistema Financeiro")


    tab_login, tab_cadastro = st.tabs(["Entrar", "Criar usuário"])

    with tab_login:
        with st.form("form_login", enter_to_submit=True):
            usuario = st.text_input("Usuário", value="demo")
            senha = st.text_input("Senha", type="password", value="demo123")
            entrar = st.form_submit_button("Entrar", type="primary")
            if entrar:
                try:
                    login = UsuarioService.autenticar(usuario, senha)
                    st.session_state.usuario_atual = login
                    st.session_state.usuario_dados_carregados = None
                    st.rerun()
                except Exception as erro:
                    import traceback
                    traceback.print_exc()
                    exibir_erro_amigavel(erro, "login")
        st.success("Usuário de demonstração: **demo** / senha: **demo123**")

    with tab_cadastro:
        with st.form("form_cadastro", enter_to_submit=True):
            novo_nome = st.text_input("Nome")
            novo_usuario = st.text_input("Novo usuário")
            nova_senha = st.text_input("Nova senha", type="password")
            criar = st.form_submit_button("Criar usuário")
            if criar:
                try:
                    login = UsuarioService.cadastrar(novo_usuario, nova_senha, novo_nome)
                    st.session_state.usuario_atual = login
                    st.session_state.usuario_dados_carregados = None
                    feedback_sucesso("Usuário criado com sucesso!")
                    st.rerun()
                except Exception as erro:
                    import traceback
                    traceback.print_exc()
                    exibir_erro_amigavel(erro, "cadastro")


def _dados_iniciais_investimentos():
    from src.models.ativos import Acao

    return [
        {"nome": "USD", "tipo": "Moeda", "valor_investido": 1110.49 * 5, "preco_compra": 5.0, "quantidade": 1110.49, "data_compra": "17/07/2023", "operacao_usd": True, "taxas_brl": 0, "valor_liquido_brl": 1110.49 * 5, "dolares_obtidos": 1110.49, "plataforma": "Kraken/Revolut", "status": "Concluída", "is_custom": True},
        {"nome": "USD", "tipo": "Moeda", "valor_investido": 690.69 * 5, "preco_compra": 5.0, "quantidade": 690.69, "data_compra": "04/05/2023", "operacao_usd": True, "taxas_brl": 0, "valor_liquido_brl": 690.69 * 5, "dolares_obtidos": 690.69, "plataforma": "Kraken/Revolut", "status": "Concluída", "is_custom": True},
        {"nome": "USD", "tipo": "Moeda", "valor_investido": 619.52 * 5, "preco_compra": 5.0, "quantidade": 619.52, "data_compra": "09/05/2023", "operacao_usd": True, "taxas_brl": 0, "valor_liquido_brl": 619.52 * 5, "dolares_obtidos": 619.52, "plataforma": "Kraken/Revolut", "status": "Concluída", "is_custom": True},
        {"nome": "USD", "tipo": "Moeda", "valor_investido": 263.82 * 5, "preco_compra": 5.0, "quantidade": 263.82, "data_compra": "14/05/2023", "operacao_usd": True, "taxas_brl": 0, "valor_liquido_brl": 263.82 * 5, "dolares_obtidos": 263.82, "plataforma": "Kraken/Revolut", "status": "Concluída", "is_custom": True},
        {"nome": "REV", "tipo": "Ação", "valor_investido": 1069.00, "preco_compra": 1069.00, "quantidade": 1, "data_compra": "09/07/2023", "operacao_usd": True, "preco_venda": 1110.19, "data_venda": "09/07/2023", "status": "Vendido", "plataforma": "Kraken"},
        {"nome": "XRP-USD", "tipo": "Criptomoeda", "valor_investido": 874.34, "preco_compra": 874.34, "quantidade": 1, "data_compra": "17/07/2023", "operacao_usd": True, "preco_venda": 540.00, "data_venda": "17/07/2023", "status": "Vendido", "plataforma": "Revolut"},
        {"nome": "DOGE-USD", "tipo": "Criptomoeda", "valor_investido": 231.47, "preco_compra": 231.47, "quantidade": 1, "data_compra": "18/07/2023", "operacao_usd": True, "preco_venda": 239.90, "data_venda": "18/07/2023", "status": "Vendido", "plataforma": "Revolut"},
        {"nome": "XLM-USD", "tipo": "Criptomoeda", "valor_investido": 239.90, "preco_compra": 239.90, "quantidade": 1, "data_compra": "19/07/2023", "operacao_usd": True, "preco_venda": 247.18, "data_venda": "19/07/2023", "status": "Vendido", "plataforma": "Revolut"},
        {"nome": "LINK-USD", "tipo": "Criptomoeda", "valor_investido": 247.18, "preco_compra": 247.18, "quantidade": 1, "data_compra": "20/07/2023", "operacao_usd": True, "preco_venda": 253.42, "data_venda": "20/07/2023", "status": "Vendido", "plataforma": "Revolut"},
        {"nome": "DOGE-USD", "tipo": "Criptomoeda", "valor_investido": 253.42, "preco_compra": 253.42, "quantidade": 1, "data_compra": "09/08/2023", "operacao_usd": True, "preco_venda": 274.68, "data_venda": "09/08/2023", "status": "Vendido", "plataforma": "Revolut"},
        {"nome": "GOOGL", "tipo": "Ação", "valor_investido": 542.32, "preco_compra": 542.32, "quantidade": 1, "data_compra": "24/11/2023", "operacao_usd": True, "preco_venda": 688.89, "data_venda": "24/11/2023", "status": "Vendido", "plataforma": "Kraken"},
        {"nome": "SNDK", "tipo": "Ação", "valor_investido": 309.76, "preco_compra": 309.76, "quantidade": 1, "data_compra": "11/05/2023", "operacao_usd": True, "preco_venda": 290.14, "data_venda": "11/05/2023", "status": "Vendido", "plataforma": "Kraken"},
        {"nome": "NVDA", "tipo": "Ação", "valor_investido": 553.95, "preco_compra": 553.95, "quantidade": 1, "data_compra": "12/05/2023", "operacao_usd": True, "preco_venda": 521.54, "data_venda": "12/05/2023", "status": "Vendido", "plataforma": "Kraken"},
        Acao(ticker="AMD", nome="AMD", quantidade=10.21, preco_compra=100.0, data_compra="04/05/2023", plataforma="Kraken", operacao_usd=True),
        Acao(ticker="MU", nome="MU", quantidade=6.4, preco_compra=100.0, data_compra="11/05/2023", plataforma="Kraken", operacao_usd=True),
        Acao(ticker="SNDK", nome="SNDK", quantidade=5.21, preco_compra=100.0, data_compra="29/05/2023", plataforma="Kraken", operacao_usd=True),
    ]


def inicializar_dados_usuario() -> None:
    """Carrega dados do usuário autenticado e inicializa mocks quando necessário."""
    usuario = st.session_state.usuario_atual
    if st.session_state.get("usuario_dados_carregados") == usuario:
        return

    try:
        receitas = carregar_dados("receitas")
        if not receitas:
            if usuario == "demo":
                receitas = [
                    {"valor": 6322.18, "descricao": "Depósito (BRL)", "data": "17/07/2023", "categoria": "geral", "fixa": False},
                    {"valor": 3495.00, "descricao": "Depósito (BRL)", "data": "04/05/2023", "categoria": "geral", "fixa": False},
                    {"valor": 3080.00, "descricao": "Depósito (BRL)", "data": "09/05/2023", "categoria": "geral", "fixa": False},
                    {"valor": 1343.45, "descricao": "Depósito (BRL)", "data": "14/05/2023", "categoria": "geral", "fixa": False},
                ]
            else:
                receitas = []
            salvar_dados("receitas", receitas)
        st.session_state.receitas = receitas

        despesas = carregar_dados("despesas")
        if not despesas:
            if usuario == "demo":
                despesas = [
                    {"valor": 1446.00, "descricao": "Retirada (BRL)", "data": "06/11/2023", "categoria": "transferência"},
                ]
            else:
                despesas = []
            salvar_dados("despesas", despesas)
        st.session_state.despesas = despesas

        st.session_state.metas = carregar_dados("metas")

        investimentos = carregar_dados("investimentos")
        if not investimentos:
            if usuario == "demo":
                investimentos = _dados_iniciais_investimentos()
            else:
                investimentos = []
            salvar_dados("investimentos", investimentos)
        st.session_state.investimentos = investimentos

        st.session_state.pop("precos_atuais", None)
        st.session_state.pop("precos_atualizados_em", None)
        st.session_state.pop("precos_integracao_versao", None)
        st.session_state.usuario_dados_carregados = usuario
    except Exception as erro:
        import traceback
        traceback.print_exc()
        exibir_erro_amigavel(erro, "carga dos dados do usuário")


if "usuario_atual" not in st.session_state:
    tela_login()
    st.stop()

with st.sidebar:
    nome_usuario = UsuarioService.obter_nome(st.session_state.usuario_atual)
    st.success(f"Usuário: {nome_usuario}")
    if st.button("Sair"):
        usuario_anterior = st.session_state.usuario_atual
        for chave in [
            "usuario_atual",
            "usuario_dados_carregados",
            "receitas",
            "despesas",
            "metas",
            "investimentos",
            "precos_atuais",
            "precos_atualizados_em",
            "precos_integracao_versao",
            "retorno_esp",
            "risco_esp",
        ]:
            st.session_state.pop(chave, None)
        st.success(f"Sessão de {usuario_anterior} encerrada.")
        st.rerun()

inicializar_dados_usuario()

menu_page = st.Page(str(BASE_DIR / "pages" / "menu.py"), title="Principal")
receitas = st.Page(str(BASE_DIR / "pages" / "receitas.py"), title="Receitas")
despesas = st.Page(str(BASE_DIR / "pages" / "despesas.py"), title="Despesas")
metas = st.Page(str(BASE_DIR / "pages" / "metas.py"), title="Metas")
investimentos = st.Page(str(BASE_DIR / "pages" / "investimentos.py"), title="Gerenciar")
portfolio = st.Page(str(BASE_DIR / "pages" / "portfolio.py"), title="Relatório")

pg = st.navigation(
    {
        "": [menu_page],
        "Transações": [receitas, despesas, metas],
        "Investimentos": [investimentos, portfolio],
    }
)

mostrar_feedbacks_pendentes()
pg.run()
