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

from src.services.storage_service import carregar_dados, salvar_dados

# Dados reais do usuário na session carregados do JSON
if "receitas" not in st.session_state:
    receitas_json = carregar_dados("receitas")
    if not receitas_json:
        # Fallback para o mockup se não existir JSON ainda
        st.session_state.receitas = [
            {"valor": 6322.18, "descricao": "Depósito (BRL)", "data": "17/07/2023", "fixa": False},
            {"valor": 3495.00, "descricao": "Depósito (BRL)", "data": "04/05/2023", "fixa": False},
            {"valor": 3080.00, "descricao": "Depósito (BRL)", "data": "09/05/2023", "fixa": False},
            {"valor": 1343.45, "descricao": "Depósito (BRL)", "data": "14/05/2023", "fixa": False},
        ]
        salvar_dados("receitas", st.session_state.receitas)
    else:
        st.session_state.receitas = receitas_json

if "despesas" not in st.session_state:
    despesas_json = carregar_dados("despesas")
    if not despesas_json:
        st.session_state.despesas = [
            {"valor": 1446.00, "descricao": "Retirada (BRL)", "data": "06/11/2023", "categoria": "transferência"},
        ]
        salvar_dados("despesas", st.session_state.despesas)
    else:
        st.session_state.despesas = despesas_json

if "metas" not in st.session_state:
    st.session_state.metas = carregar_dados("metas")

if "investimentos" not in st.session_state:
    from src.models.ativos import Acao
    investimentos_json = carregar_dados("investimentos")
    if not investimentos_json:
        st.session_state.investimentos = [
            # Operações Dólar / Entradas USD
            {"nome": "USD", "tipo": "Moeda", "valor_investido": 1110.49 * 5, "preco_compra": 5.0, "quantidade": 1110.49, "data_compra": "17/07/2023", "operacao_usd": True, "taxas_brl": 0, "valor_liquido_brl": 1110.49 * 5, "dolares_obtidos": 1110.49, "plataforma": "Kraken/Revolut", "status": "Concluída", "is_custom": True},
            {"nome": "USD", "tipo": "Moeda", "valor_investido": 690.69 * 5, "preco_compra": 5.0, "quantidade": 690.69, "data_compra": "04/05/2023", "operacao_usd": True, "taxas_brl": 0, "valor_liquido_brl": 690.69 * 5, "dolares_obtidos": 690.69, "plataforma": "Kraken/Revolut", "status": "Concluída", "is_custom": True},
            {"nome": "USD", "tipo": "Moeda", "valor_investido": 619.52 * 5, "preco_compra": 5.0, "quantidade": 619.52, "data_compra": "09/05/2023", "operacao_usd": True, "taxas_brl": 0, "valor_liquido_brl": 619.52 * 5, "dolares_obtidos": 619.52, "plataforma": "Kraken/Revolut", "status": "Concluída", "is_custom": True},
            {"nome": "USD", "tipo": "Moeda", "valor_investido": 263.82 * 5, "preco_compra": 5.0, "quantidade": 263.82, "data_compra": "14/05/2023", "operacao_usd": True, "taxas_brl": 0, "valor_liquido_brl": 263.82 * 5, "dolares_obtidos": 263.82, "plataforma": "Kraken/Revolut", "status": "Concluída", "is_custom": True},
            
            # Histórico de Ativos (Fechados)
            {"nome": "REV", "tipo": "Ação", "valor_investido": 1069.00, "preco_compra": 1069.00, "quantidade": 1, "data_compra": "09/07/2023", "operacao_usd": True, "preco_venda": 1110.19, "data_venda": "09/07/2023", "status": "Vendido", "plataforma": "Kraken"},
            {"nome": "XRP-USD", "tipo": "Criptomoeda", "valor_investido": 874.34, "preco_compra": 874.34, "quantidade": 1, "data_compra": "17/07/2023", "operacao_usd": True, "preco_venda": 540.00, "data_venda": "17/07/2023", "status": "Vendido", "plataforma": "Revolut"},
            {"nome": "DOGE-USD", "tipo": "Criptomoeda", "valor_investido": 231.47, "preco_compra": 231.47, "quantidade": 1, "data_compra": "18/07/2023", "operacao_usd": True, "preco_venda": 239.90, "data_venda": "18/07/2023", "status": "Vendido", "plataforma": "Revolut"},
            {"nome": "XLM-USD", "tipo": "Criptomoeda", "valor_investido": 239.90, "preco_compra": 239.90, "quantidade": 1, "data_compra": "19/07/2023", "operacao_usd": True, "preco_venda": 247.18, "data_venda": "19/07/2023", "status": "Vendido", "plataforma": "Revolut"},
            {"nome": "LINK-USD", "tipo": "Criptomoeda", "valor_investido": 247.18, "preco_compra": 247.18, "quantidade": 1, "data_compra": "20/07/2023", "operacao_usd": True, "preco_venda": 253.42, "data_venda": "20/07/2023", "status": "Vendido", "plataforma": "Revolut"},
            {"nome": "DOGE-USD", "tipo": "Criptomoeda", "valor_investido": 253.42, "preco_compra": 253.42, "quantidade": 1, "data_compra": "09/08/2023", "operacao_usd": True, "preco_venda": 274.68, "data_venda": "09/08/2023", "status": "Vendido", "plataforma": "Revolut"},
            {"nome": "GOOGL", "tipo": "Ação", "valor_investido": 542.32, "preco_compra": 542.32, "quantidade": 1, "data_compra": "24/11/2023", "operacao_usd": True, "preco_venda": 688.89, "data_venda": "24/11/2023", "status": "Vendido", "plataforma": "Kraken"},
            {"nome": "SNDK", "tipo": "Ação", "valor_investido": 309.76, "preco_compra": 309.76, "quantidade": 1, "data_compra": "11/05/2023", "operacao_usd": True, "preco_venda": 290.14, "data_venda": "11/05/2023", "status": "Vendido", "plataforma": "Kraken"},
            {"nome": "NVDA", "tipo": "Ação", "valor_investido": 553.95, "preco_compra": 553.95, "quantidade": 1, "data_compra": "12/05/2023", "operacao_usd": True, "preco_venda": 521.54, "data_venda": "12/05/2023", "status": "Vendido", "plataforma": "Kraken"},
            
            # Ativos na Carteira (Em Aberto)
            Acao(ticker="AMD", nome="AMD", quantidade=10.21, preco_compra=100.0, data_compra="04/05/2023", plataforma="Kraken", operacao_usd=True), # 1021.69 total
            Acao(ticker="MU", nome="MU", quantidade=6.4, preco_compra=100.0, data_compra="11/05/2023", plataforma="Kraken", operacao_usd=True), # MUX/MU 640.76 total
            Acao(ticker="SNDK", nome="SNDK", quantidade=5.21, preco_compra=100.0, data_compra="29/05/2023", plataforma="Kraken", operacao_usd=True), # 521.54 total
        ]
        salvar_dados("investimentos", st.session_state.investimentos)
    else:
        st.session_state.investimentos = investimentos_json


# Configuração da navegação de paginas
menu_page = st.Page(str(BASE_DIR / "pages" / "menu.py"), title="Menu")
receitas = st.Page(str(BASE_DIR / "pages" / "receitas.py"), title="Receitas")
despesas = st.Page(str(BASE_DIR / "pages" / "despesas.py"), title="Despesas")
metas = st.Page(str(BASE_DIR / "pages" / "metas.py"), title="Metas")
investimentos = st.Page(str(BASE_DIR / "pages" / "investimentos.py"), title="Investimentos")
portfolio = st.Page(str(BASE_DIR / "pages" / "portfolio.py"), title="Portfólio")

pg = st.navigation(
    {
        "Principal": [menu_page],
        "Transações": [receitas, despesas, metas],
        "Investimentos": [investimentos, portfolio],
    }
)

pg.run()
