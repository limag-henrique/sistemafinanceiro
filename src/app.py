import streamlit as st
from pathlib import Path
from src.models.meta import Meta
from src.services.taxa_service import obter_taxa_selic_cdi

# Configura a pagina principal
st.set_page_config(
    page_title="Sistema Financeiro",
    page_icon="src/assets/UFMG.png",
    layout="wide"
)

# Esconde o rodape padrao do streamlit
st.markdown(
    """
    <style>
        footer {visibility: hidden;}
        header [data-testid="stStatusWidget"] {display: none;}
    </style>
    """,
    unsafe_allow_html=True
)

# Diretorio base do arquivo
BASE_DIR = Path(__file__).parent

# Dados iniciais de teste na session
if "receitas" not in st.session_state:
    st.session_state.receitas = [
        {"valor": 3500.00, "descricao": "Salário", "data": "01/05/2026", "fixa": True},
        {"valor": 800.00, "descricao": "Freelance", "data": "10/05/2026", "fixa": False},
        {"valor": 3500.00, "descricao": "Salário", "data": "01/04/2026", "fixa": True},
        {"valor": 200.00, "descricao": "Venda usados", "data": "15/04/2026", "fixa": False},
    ]

if "despesas" not in st.session_state:
    st.session_state.despesas = [
        {"valor": 1200.00, "descricao": "Aluguel", "data": "05/05/2026", "categoria": "essencial"},
        {"valor": 450.00, "descricao": "Supermercado", "data": "08/05/2026", "categoria": "essencial"},
        {"valor": 150.00, "descricao": "Cinema e jantar", "data": "12/05/2026", "categoria": "lazer"},
        {"valor": 200.00, "descricao": "Curso online", "data": "15/05/2026", "categoria": "educação"},
        {"valor": 80.00, "descricao": "Transporte", "data": "05/05/2026", "categoria": "essencial"},
        {"valor": 1200.00, "descricao": "Aluguel", "data": "05/04/2026", "categoria": "essencial"},
        {"valor": 500.00, "descricao": "Supermercado", "data": "10/04/2026", "categoria": "essencial"},
        {"valor": 300.00, "descricao": "Roupas", "data": "20/04/2026", "categoria": "lazer"},
    ]

if "metas" not in st.session_state:
    st.session_state.metas = [
        {"nome": "Reserva de Emergência", "valor_alvo": 10000.00, "montante_atual": 3500.00, "prazo_meses": 12},
        {"nome": "Viagem", "valor_alvo": 5000.00, "montante_atual": 1200.00, "prazo_meses": 8},
    ]

if "investimentos" not in st.session_state:
    from src.models.ativos import Acao, FII, RendaFixa
    st.session_state.investimentos = [
        RendaFixa(nome="Tesouro Selic 2029", quantidade=1, preco_compra=2000.00, data_compra="10/01/2026", taxa_anual=0.105),
        RendaFixa(nome="CDB Banco Inter", quantidade=1, preco_compra=1500.00, data_compra="15/02/2026", taxa_anual=0.11),
        FII(ticker="HGLG11", nome="Cgsh Logistica", quantidade=10, preco_compra=300.00, data_compra="05/03/2026", plataforma="Inter"),
        Acao(ticker="PETR4", nome="Petrobras", quantidade=30, preco_compra=40.00, data_compra="20/03/2026", plataforma="XP"),
        FII(ticker="IVVB11", nome="iShares S&P 500", quantidade=3, preco_compra=266.66, data_compra="01/04/2026", plataforma="XP")
    ]

# Configuração da navegação de paginas
visao_geral = st.Page(str(BASE_DIR / "pages" / "visao_geral.py"), title="Visão Geral")
receitas = st.Page(str(BASE_DIR / "pages" / "receitas.py"), title="Receitas")
despesas = st.Page(str(BASE_DIR / "pages" / "despesas.py"), title="Despesas")
metas = st.Page(str(BASE_DIR / "pages" / "metas.py"), title="Metas")
investimentos = st.Page(str(BASE_DIR / "pages" / "investimentos.py"), title="Investimentos")
portfolio = st.Page(str(BASE_DIR / "pages" / "portfolio.py"), title="Portfólio")

pg = st.navigation(
    {
        "Menu": [visao_geral],
        "Transações": [receitas, despesas, metas, investimentos],
        "Investimentos": [portfolio],
    }
)

pg.run()
