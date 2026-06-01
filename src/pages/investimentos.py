import streamlit as st
import datetime
from src.services.yfinance_client import buscar_historico_datas

st.title("Transações de Investimentos")
st.caption("Registre suas compras de ativos e operações cambiais")

if "investimentos" not in st.session_state:
    st.session_state.investimentos = []

tipo_operacao = st.radio("Tipo de Operação", ["Ativo (Ações, FIIs, Cripto, etc)", "Operação em Dólar (Câmbio/Exterior)", "Saldo Direto em Dólar"])

if tipo_operacao == "Ativo (Ações, FIIs, Cripto, etc)":
    st.subheader("Busca Inteligente de Ativos")
    
    col_busca, col_btn = st.columns([3, 1])
    termo_busca = col_busca.text_input("Pesquisar Ativo (Nome ou Ticker)", placeholder="Ex: Apple, PETR4, Tesouro")
    
    if "resultados_busca" not in st.session_state:
        st.session_state.resultados_busca = []
        
    if col_btn.button("Buscar no Mercado", use_container_width=True):
        if termo_busca:
            with st.spinner("Buscando..."):
                from src.services.yfinance_client import buscar_ativos_por_nome
                st.session_state.resultados_busca = buscar_ativos_por_nome(termo_busca)
                if not st.session_state.resultados_busca:
                    st.warning("Nenhum ativo encontrado com esse termo.")
                    
    opcoes = ["Não encontrei meu ativo / Outro / Renda Fixa"]
    for r in st.session_state.resultados_busca:
        opcoes.append(f"{r['symbol']} - {r['longname']} ({r['exchDisp']})")
        
    ativo_selecionado = st.selectbox("Selecione o Ativo", opcoes)
    
    nome_final = ""
    is_custom = False
    
    if ativo_selecionado == "Não encontrei meu ativo / Outro / Renda Fixa":
        is_custom = True
        st.info("Preencha os dados manualmente. Você pode configurar uma taxa de evolução baseada em índices do mercado.")
        nome_final = st.text_input("Nome/Identificador do Ativo", placeholder="Ex: CDB Banco XP, LCI CAIXA, Tesouro Selic").strip().upper()
    else:
        # Pega o symbol antes do traço
        nome_final = ativo_selecionado.split(" - ")[0].strip().upper()
        st.success(f"Ativo selecionado: {nome_final}")
        
    data_compra = st.date_input("Data da Compra", value=datetime.date.today())
    col_t, col_plat = st.columns(2)
    tipo_ativo = col_t.selectbox("Tipo de Ativo", ["Ação", "FII", "ETF", "Renda Fixa", "BDR", "Criptomoeda", "Outro"])
    plataforma = col_plat.text_input("Plataforma/Corretora", placeholder="Ex: XP, Binance, B3").strip()
    
    st.markdown("---")
    
    indice_referencia = None
    percentual_indice = None
    taxa_fixa_adc = None
    
    if is_custom:
        st.subheader("Taxa de Evolução Proposta")
        st.write("Defina os parâmetros de rentabilidade se o ativo segue algum referenciador.")
        c_ind1, c_ind2, c_ind3 = st.columns(3)
        indice_referencia = c_ind1.selectbox("Índice Base", ["Fixo (Sem índice)", "CDI", "Selic", "IPCA", "CDB", "LCI", "IBOV", "Outro"])
        if indice_referencia != "Fixo (Sem índice)":
            percentual_indice = c_ind2.number_input("Correlação (%)", min_value=0.0, step=1.0, value=100.0, help="Ex: 100 para 100% do CDI")
            taxa_fixa_adc = c_ind3.number_input("Taxa Adicional (+ % a.a.)", min_value=-50.0, step=0.1, value=0.0, help="Ex: 6 para IPCA + 6%")
        else:
            taxa_fixa_adc = c_ind2.number_input("Rentabilidade Fixa (% a.a.)", min_value=-100.0, step=0.1, value=10.0)
            percentual_indice = 0.0
            
    st.markdown("---")
    st.subheader("Busca de Preço / Valores")
    
    col_b, col_p = st.columns([1, 2])
    
    if "preco_buscado" not in st.session_state:
        st.session_state.preco_buscado = 0.0
        
    if col_b.button("Buscar Preço Automático (se aplicável)", disabled=is_custom):
        if not is_custom and nome_final:
            with st.spinner(f"Buscando histórico de {nome_final}..."):
                from src.services.yfinance_client import buscar_historico_datas
                data_fim = data_compra + datetime.timedelta(days=5)
                historico = buscar_historico_datas(nome_final, data_compra.strftime("%Y-%m-%d"), data_fim.strftime("%Y-%m-%d"))
                if historico:
                    st.session_state.preco_buscado = historico[0]["fechamento"]
                    st.success(f"Preço encontrado: R$ {st.session_state.preco_buscado}")
                else:
                    st.error("Não foi possível encontrar o histórico. Insira o valor manualmente.")
        else:
            st.warning("Busca de preço não suportada para ativos customizados.")
            
    preco_compra = col_p.number_input("Preço de Compra (Unidade)", min_value=0.0, step=1.0, value=float(st.session_state.preco_buscado))
    quantidade = st.number_input("Quantidade Adquirida", min_value=0.01, step=1.0, value=1.0)
    
    if st.button("Salvar Transação", type="primary"):
        if nome_final and preco_compra > 0:
            from src.models.ativos import Acao, FII, RendaFixa
            novo_inv = None
            
            tipo_ativo_lower = tipo_ativo.lower()
            if "ação" in tipo_ativo_lower or "acao" in tipo_ativo_lower or "bdr" in tipo_ativo_lower or "criptomoeda" in tipo_ativo_lower:
                novo_inv = Acao(ticker=nome_final, nome=nome_final, quantidade=quantidade, preco_compra=preco_compra, data_compra=data_compra.strftime("%d/%m/%Y"), plataforma=plataforma, operacao_usd=False)
            elif "fii" in tipo_ativo_lower or "etf" in tipo_ativo_lower:
                novo_inv = FII(ticker=nome_final, nome=nome_final, quantidade=quantidade, preco_compra=preco_compra, data_compra=data_compra.strftime("%d/%m/%Y"), plataforma=plataforma, operacao_usd=False)
            else:
                taxa = (taxa_fixa_adc / 100.0) if taxa_fixa_adc is not None else 0.10
                novo_inv = RendaFixa(nome=nome_final, quantidade=quantidade, preco_compra=preco_compra, data_compra=data_compra.strftime("%d/%m/%Y"), taxa_anual=taxa, plataforma=plataforma, is_custom=is_custom)
                
            st.session_state.investimentos.append(novo_inv)
            st.success(f"{nome_final} adicionado com sucesso!")
        else:
            st.error("Preencha o nome e o preço de compra (maior que zero).")

elif tipo_operacao == "Operação em Dólar (Câmbio/Exterior)":
    st.subheader("Cadastro de Aplicação em Dólar")
    st.write("Insira os dados da sua operação de câmbio ou compra de ativo estrangeiro.")
    
    col_n1, col_n2 = st.columns(2)
    nome_usd = col_n1.text_input("Ativo / Identificador (ex: USD para apenas moeda, AAPL para ações)", value="USD").strip().upper()
    plataforma = col_n2.text_input("Plataforma/Corretora (USD)", placeholder="Ex: Avenue, Nomad, Inter").strip()
    data_compra_usd = st.date_input("Data da Compra", value=datetime.date.today(), key="data_usd")
    
    col_u1, col_u2 = st.columns(2)
    valor_pago_brl = col_u1.number_input("Valor Bruto Pago em Real (R$)", min_value=0.0, step=100.0, value=1000.0)
    
    if "cotacao_buscada" not in st.session_state:
        st.session_state.cotacao_buscada = 5.00
        
    if col_u2.button("Buscar Cotação Automática (BRL=X)"):
        with st.spinner("Buscando cotação do dólar..."):
            data_fim = data_compra_usd + datetime.timedelta(days=5)
            historico = buscar_historico_datas("BRL=X", data_compra_usd.strftime("%Y-%m-%d"), data_fim.strftime("%Y-%m-%d"))
            if historico:
                st.session_state.cotacao_buscada = historico[0]["fechamento"]
                st.success(f"Cotação encontrada: R$ {st.session_state.cotacao_buscada}")
            else:
                st.error("Falha ao buscar cotação histórica.")
                
    cotacao_compra = col_u2.number_input("Cotação do Dólar na Hora da Compra (R$)", min_value=0.1, step=0.01, value=float(st.session_state.cotacao_buscada))
    
    st.markdown("---")
    st.subheader("Taxas")
    tem_taxas = st.checkbox("Adicionar Taxas da Operação", help="Taxas cobradas que reduzem seu montante efetivo (ex: IOF, Spread)")
    
    taxa_perc = 0.0
    taxa_fixa = 0.0
    if tem_taxas:
        col_t1, col_t2 = st.columns(2)
        taxa_perc = col_t1.number_input("Taxa Percentual (%)", min_value=0.0, step=0.1, value=1.1)
        taxa_fixa = col_t2.number_input("Taxa Fixa (R$)", min_value=0.0, step=1.0, value=0.0)
        
    valor_taxas_total_brl = (valor_pago_brl * (taxa_perc / 100)) + taxa_fixa
    valor_liquido_brl = valor_pago_brl - valor_taxas_total_brl
    dolares_obtidos = valor_liquido_brl / cotacao_compra if cotacao_compra > 0 else 0
    
    st.info(f"**Simulação de Entrada:**\n\n"
            f"- Valor Bruto: R$ {valor_pago_brl:,.2f}\n"
            f"- Total em Taxas: R$ {valor_taxas_total_brl:,.2f}\n"
            f"- Valor Líquido Utilizado: R$ {valor_liquido_brl:,.2f}\n"
            f"- Dólares Obtidos: US$ {dolares_obtidos:,.2f}")
            
    if st.button("Salvar Operação em Dólar", type="primary"):
        if valor_pago_brl > 0 and cotacao_compra > 0:
            novo_inv_usd = {
                "nome": nome_usd,
                "tipo": "Moeda/Estrangeiro",
                "valor_investido": valor_pago_brl, 
                "preco_compra": cotacao_compra,
                "quantidade": dolares_obtidos,
                "rendimento": 0.0,
                "data_compra": data_compra_usd.strftime("%d/%m/%Y"),
                "operacao_usd": True,
                "taxas_brl": valor_taxas_total_brl,
                "valor_liquido_brl": valor_liquido_brl,
                "dolares_obtidos": dolares_obtidos,
                "plataforma": plataforma if plataforma else "Não informada"
            }
            st.session_state.investimentos.append(novo_inv_usd)
            st.success("Operação em Dólar salva com sucesso!")
        else:
            st.error("Valores devem ser maiores que zero.")

else:
    st.subheader("Inserir Saldo Direto em Dólar")
    st.write("Insira um saldo em dólar que você já possui, sem precisar registrar a operação de câmbio em Reais.")
    
    col_s1, col_s2 = st.columns(2)
    quantidade_usd = col_s1.number_input("Saldo Atual em Dólar (US$)", min_value=0.01, step=10.0, value=100.0)
    plataforma = col_s2.text_input("Plataforma/Conta", placeholder="Ex: Nomad, Wise, Binance").strip()
    data_saldo = st.date_input("Data Base do Saldo", value=datetime.date.today(), key="data_saldo_usd")
    
    if "cotacao_saldo" not in st.session_state:
        st.session_state.cotacao_saldo = 5.00
        
    if st.button("Buscar Cotação do Dia (BRL=X)"):
        with st.spinner("Buscando cotação do dólar..."):
            data_fim = data_saldo + datetime.timedelta(days=5)
            historico = buscar_historico_datas("BRL=X", data_saldo.strftime("%Y-%m-%d"), data_fim.strftime("%Y-%m-%d"))
            if historico:
                st.session_state.cotacao_saldo = historico[0]["fechamento"]
                st.success(f"Cotação encontrada: R$ {st.session_state.cotacao_saldo}")
            else:
                st.error("Falha ao buscar cotação. Insira manualmente abaixo.")
                
    cotacao_base = st.number_input("Cotação Base (R$)", min_value=0.1, step=0.01, value=float(st.session_state.cotacao_saldo))
    
    st.info(f"O valor aproximado investido em Reais será de R$ {(quantidade_usd * cotacao_base):,.2f}")
    
    if st.button("Salvar Saldo em Dólar", type="primary"):
        novo_saldo_usd = {
            "nome": "USD",
            "tipo": "Moeda",
            "valor_investido": quantidade_usd * cotacao_base, 
            "preco_compra": cotacao_base,
            "quantidade": quantidade_usd,
            "rendimento": 0.0,
            "data_compra": data_saldo.strftime("%d/%m/%Y"),
            "operacao_usd": True,
            "taxas_brl": 0.0,
            "valor_liquido_brl": quantidade_usd * cotacao_base,
            "dolares_obtidos": quantidade_usd,
            "plataforma": plataforma if plataforma else "Não informada"
        }
        st.session_state.investimentos.append(novo_saldo_usd)
        st.success("Saldo em Dólar salvo com sucesso!")
