"""@file src/pages/investimentos.py
Interface Streamlit para cadastro e gestão de investimentos e aportes.
"""

import datetime

import streamlit as st

from src.exceptions import ValidacaoError

from src.services.portfolio_service import PortfolioService
from src.services.storage_service import salvar_dados, carregar_dados
from src.services.ui_helpers import exibir_erro_amigavel, feedback_sucesso, moeda_input
from src.services.validadores import normalizar_data, ticker_valido, valor_positivo

st.title("Gerenciamento de Investimentos")

try:
    st.session_state.investimentos = carregar_dados("investimentos")
except Exception as erro:
    import traceback
    traceback.print_exc()
    exibir_erro_amigavel(erro, "carga de investimentos")
    st.session_state.investimentos = st.session_state.get("investimentos", [])

# Session state para cache de busca (bugfix: manter seleção entre re-renders)
if "busca_termo_anterior" not in st.session_state:
    st.session_state.busca_termo_anterior = ""
if "busca_resultados_cache" not in st.session_state:
    st.session_state.busca_resultados_cache = []
if "renda_fixa_resultados_cache" not in st.session_state:
    st.session_state.renda_fixa_resultados_cache = []
if "nome_final_investimento" not in st.session_state:
    st.session_state.nome_final_investimento = ""
if "is_renda_fixa_selecionada" not in st.session_state:
    st.session_state.is_renda_fixa_selecionada = False
if "rf_data_selecionada" not in st.session_state:
    st.session_state.rf_data_selecionada = None

st.subheader("Adicionar novo investimento")
tipo_operacao = st.radio("Tipo de Operação", ["Ativo em Real", "Ativo em Dólar"])

if tipo_operacao in ["Ativo em Real", "Ativo em Dólar"]:
    is_usd_asset = tipo_operacao == "Ativo em Dólar"
    
    col_data, col_busca, col_selecao = st.columns([1, 1.5, 3.5])
    
    with col_data:
        data_compra = st.date_input("Data da Compra", value=None, format="DD/MM/YYYY", max_value=datetime.date.today())
        if data_compra and data_compra > datetime.date.today():
            st.error("A data não pode estar no futuro.")
            data_compra = None
        
    termo_busca = ""
    if data_compra:
        with col_busca:
            termo_busca = st.text_input(
                "Pesquisar Ativo (Nome ou Ticker)",
                placeholder="Ex: PETR4, Tesouro, CDB, LCI" if not is_usd_asset else "Ex: Apple, AMD, Bitcoin",
                key="termo_busca_investimento"
            )
            
        if termo_busca != st.session_state.get("busca_termo_anterior", "") or st.session_state.get("is_usd_asset_anterior", None) != is_usd_asset:
            st.session_state.busca_termo_anterior = termo_busca
            st.session_state.is_usd_asset_anterior = is_usd_asset
            selectbox_key_anterior = st.session_state.pop("selectbox_ativo_key_atual", None)
            if selectbox_key_anterior:
                st.session_state.pop(selectbox_key_anterior, None)
            st.session_state.pop("selectbox_ativo", None)
    
    if termo_busca:
        from src.services.yfinance_client import buscar_ativos_por_nome
        from src.services.renda_fixa_br import buscar_renda_fixa_local
        
        # Filtrar resultados conforme tipo de operação
        if is_usd_asset:
            # Ativo em Dólar: só internacionais e cripto
            resultados = buscar_ativos_por_nome(termo_busca, filtro="dolar")
            resultados_rf = []  # Renda fixa BR não aparece em dólar
        else:
            # Ativo em Real: renda fixa BR + B3 apenas
            resultados = buscar_ativos_por_nome(termo_busca, filtro="real")
            resultados_rf = buscar_renda_fixa_local(termo_busca)
        
        mapa_rf = {}
        opcoes = ["Não encontrei meu ativo / Outro / Renda Fixa"]
        
        # --- Agrupar resultados por categoria ---
        
        # 1. Renda Fixa Brasileira (apenas em Real)
        if resultados_rf:
            for rf in resultados_rf:
                label = f"[Renda Fixa BR] {rf['nome']} ({rf['indexador']})"
                opcoes.append(label)
                mapa_rf[label] = rf
        
        # 2. Separar ações/ETFs por categoria
        acoes_br = []
        cripto = []
        acoes_intl = []
        etfs = []
        fiis = []
        
        for r in resultados:
            cat = r.get("categoria", "")
            type_disp = r.get("typeDisp", "")
            symbol = r.get("symbol", "")
            longname = r.get("longname", "Desconhecido")
            exchDisp = r.get("exchDisp", "")
            
            if r.get("categoria") == "Criptomoeda" or type_disp == "Cryptocurrency":
                cripto.append(r)
            elif "FII" in longname.upper() or "FUNDO" in longname.upper() or type_disp == "ETF":
                if cat == "B3":
                    fiis.append(r)
                else:
                    etfs.append(r)
            elif cat == "B3":
                acoes_br.append(r)
            else:
                acoes_intl.append(r)
        
        # Adicionar cada grupo com sua tag
        for r in acoes_br:
            opcoes.append(f"[Ação BR] {r['symbol']} - {r.get('longname', 'Desconhecido')} ({r.get('exchDisp', '')})")
        
        for r in fiis:
            opcoes.append(f"[FII/ETF BR] {r['symbol']} - {r.get('longname', 'Desconhecido')} ({r.get('exchDisp', '')})")
        
        for r in cripto:
            opcoes.append(f"[Criptomoeda] {r['symbol']} - {r.get('longname', 'Desconhecido')} ({r.get('exchDisp', '')})")
        
        for r in acoes_intl:
            opcoes.append(f"[Ação Internacional] {r['symbol']} - {r.get('longname', 'Desconhecido')} ({r.get('exchDisp', '')})")
        
        for r in etfs:
            opcoes.append(f"[ETF Internacional] {r['symbol']} - {r.get('longname', 'Desconhecido')} ({r.get('exchDisp', '')})")
            
        idx_default = 1 if len(opcoes) > 1 else 0
        termo_key = "".join(c if c.isalnum() else "_" for c in termo_busca.strip().upper())
        modo_key = "usd" if is_usd_asset else "brl"
        selectbox_key = f"selectbox_ativo_{modo_key}_{termo_key}"
        st.session_state.selectbox_ativo_key_atual = selectbox_key
        with col_selecao:
            ativo_selecionado = st.selectbox("Selecione um Ativo", opcoes, key=selectbox_key, index=idx_default)
        
        nome_final = ""
        is_custom = False
        is_renda_fixa_local = False
        rf_data = None
        
        if ativo_selecionado == "Não encontrei meu ativo / Outro / Renda Fixa":
            is_custom = True
            nome_final = st.text_input("Nome/Identificador do Ativo", placeholder="Ex: CDB Banco XP").strip().upper()
        elif ativo_selecionado in mapa_rf:
            # Selecionou um ativo de Renda Fixa da base local
            is_renda_fixa_local = True
            rf_data = mapa_rf[ativo_selecionado]
            nome_final = rf_data["nome"].upper()
        else:
            # Selecionou um ativo da API Yahoo
            try:
                parte_apos_tag = ativo_selecionado.split("] ")[1]  # "SYMBOL - Name (Exchange)"
                nome_final = parte_apos_tag.split(" - ")[0].strip().upper()
            except (IndexError, ValueError):
                nome_final = ativo_selecionado.strip().upper()
        
        # Persistir seleção no session_state para evitar perda
        st.session_state.nome_final_investimento = nome_final
        st.session_state.is_renda_fixa_selecionada = is_renda_fixa_local
        st.session_state.rf_data_selecionada = rf_data
            
        if is_custom or nome_final:
            
            # --- Formulário adaptado para Renda Fixa ---
            if data_compra:
                if is_renda_fixa_local or (is_custom and not is_usd_asset):
                    st.markdown("---")
                    col_rf1, col_rf2, col_adm1, col_adm2 = st.columns(4)
                    with col_rf1:
                        valor_aplicado = moeda_input("Valor Aplicado (R$)", value=1000.0, min_value=0.01, key="valor_aplicado_rf")
                    with col_rf2:
                        plataforma = st.text_input("Plataforma/Corretora", placeholder="Ex: XP, App").strip()
                    with col_adm1:
                        taxa_administracao = st.number_input("Taxa de ADM (% a.a.)", min_value=0.0, step=0.1, value=0.0)
                    with col_adm2:
                        dias_resgate = st.number_input("Dias para Resgate (D+)", min_value=0, step=1, value=0)
                
                    # Tipo de rendimento
                    taxa_fixa_adc = 0.10
                    percentual_cdi = 0.0
                    
                    if rf_data and rf_data.get("solicita_percentual"):
                        if "CDI" in rf_data.get("indexador", ""):
                            percentual_cdi = st.number_input("Percentual do CDI (%)", min_value=0.0, step=1.0, value=100.0,
                                                              help="Ex: 110 para 110% do CDI")
                            st.success("O sistema usará a taxa CDI do Banco Central para calcular seu rendimento automaticamente.")
                        else:
                            taxa_fixa_adc = st.number_input("Taxa Fixa (% a.a.)", min_value=-100.0, step=0.1, 
                                                             value=rf_data.get("taxa_padrao", 0.10) * 100)
                            taxa_fixa_adc = taxa_fixa_adc / 100.0
                    elif is_custom:
                        modo_taxa = st.radio("Tipo de Rendimento", ["% do CDI", "Taxa Fixa (% a.a.)"])
                        if modo_taxa == "% do CDI":
                            percentual_cdi = st.number_input("Percentual do CDI (%)", min_value=0.0, step=1.0, value=100.0)
                        else:
                            taxa_fixa_adc = st.number_input("Rentabilidade Fixa (% a.a.)", min_value=-100.0, step=0.1, value=10.0)
                            taxa_fixa_adc = taxa_fixa_adc / 100.0
                    else:
                        taxa_fixa_adc = rf_data.get("taxa_padrao", 0.10) if rf_data else 0.10
                    
                    if st.button("Salvar Investimento", type="primary"):
                        try:
                            nome_validado = nome_final.strip().upper()
                            if not nome_validado:
                                raise ValidacaoError("Informe o nome do ativo.")
                            
                            valor_ok = valor_positivo(valor_aplicado, "valor aplicado")
                            data_ok = normalizar_data(data_compra)
                            
                            from src.models.ativos import RendaFixa
                            
                            novo_inv = RendaFixa(
                                nome=nome_validado,
                                quantidade=1,
                                preco_compra=valor_ok,
                                data_compra=data_compra.strftime("%d/%m/%Y"),
                                taxa_anual=taxa_fixa_adc,
                                plataforma=plataforma or "Não informada",
                                is_custom=is_custom,
                                percentual_cdi=percentual_cdi,
                                prazo_meses=0,
                                taxa_administracao=taxa_administracao,
                                dias_resgate=dias_resgate,
                                banco=""
                            )
                            
                            st.session_state.investimentos.append(novo_inv)
                            salvar_dados("investimentos", st.session_state.investimentos)
                            st.session_state.pop("precos_atuais", None)
                            feedback_sucesso(f"{nome_validado} adicionado com sucesso!")
                            st.switch_page("pages/portfolio.py")
                        except Exception as erro:
                            import traceback
                            traceback.print_exc()
                            exibir_erro_amigavel(erro, "cadastro do investimento")
                
                else:
                    # --- Formulário para Ações, FIIs, ETFs, Cripto, etc. ---
                    tipo_sugerido = "Ação"
                    if not is_custom and resultados:
                        for r in resultados:
                            if r['symbol'] == nome_final:
                                if r.get('typeDisp') == 'ETF': tipo_sugerido = "ETF"
                                elif r.get('typeDisp') == 'Cryptocurrency': tipo_sugerido = "Criptomoeda"
                                elif 'FII' in r.get('longname', '').upper() or 'FUNDO' in r.get('longname', '').upper(): tipo_sugerido = "FII"
                                
                    tipos_disponiveis = ["Ação", "FII", "ETF", "Renda Fixa", "BDR", "Criptomoeda", "Outro"]
                    idx_sugerido = tipos_disponiveis.index(tipo_sugerido) if tipo_sugerido in tipos_disponiveis else 0

                    preco_buscado = 0.0
                    historico_text = ""
                    if not is_custom and nome_final:
                        preco_historico = PortfolioService.obter_preco_historico(nome_final, data_compra)
                        if preco_historico is not None:
                            preco_buscado = preco_historico
                            moeda = "US$" if is_usd_asset else "R$"
                            historico_text = f"Preço sugerido para o dia: {moeda} {preco_buscado:.2f}"

                    taxa_administracao = 0.0
                    dias_resgate = 0
                    taxa_cambio = 0.0
                    
                    if is_usd_asset:
                        col_tipo, col_plat, col_vazia, col_sug = st.columns([1, 1, 1, 2])
                        with col_tipo:
                            tipo_ativo = st.selectbox("Tipo de Ativo", tipos_disponiveis, index=idx_sugerido)
                        with col_plat:
                            plataforma = st.text_input("Plataforma/Corretora", placeholder="Ex: XP, Binance, B3").strip()
                        with col_sug:
                            if historico_text:
                                st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
                                st.success(historico_text)

                        col_preco, col_qtd, col_cambio = st.columns(3)
                        with col_preco:
                            preco_key = f"preco_compra_{nome_final}_{data_compra.isoformat()}_{tipo_operacao}"
                            preco_compra = moeda_input("Preço de Compra (Unidade em Dólar)", value=float(preco_buscado), min_value=0.0, key=preco_key)
                        with col_qtd:
                            quantidade = st.number_input("Quantidade Adquirida", min_value=0.0001, step=0.0001, value=1.0, format="%.4f")
                        with col_cambio:
                            taxa_cambio = moeda_input("Taxa de Câmbio (R$ / US$)", value=5.30, min_value=0.0, key="taxa_cambio_compra", help="Cotação do dólar no momento da compra.")
                    else:
                        col_tipo, col_plat, col_vazia, col_sug = st.columns([1, 1, 1, 2])
                        with col_tipo:
                            tipo_ativo = st.selectbox("Tipo de Ativo", tipos_disponiveis, index=idx_sugerido)
                        with col_plat:
                            plataforma = st.text_input("Plataforma/Corretora", placeholder="Ex: XP, Binance, B3").strip()
                        with col_sug:
                            if historico_text:
                                st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
                                st.success(historico_text)

                        col_preco, col_qtd = st.columns(2)
                        with col_preco:
                            preco_key = f"preco_compra_{nome_final}_{data_compra.isoformat()}_{tipo_operacao}"
                            preco_compra = moeda_input("Preço de Compra (Unidade)", value=float(preco_buscado), min_value=0.0, key=preco_key)
                        with col_qtd:
                            quantidade = st.number_input("Quantidade Adquirida", min_value=0.0001, step=0.0001, value=1.0, format="%.4f")

                        with st.expander("Taxa de Administração e Resgate (Opcional)"):
                            col_adm1, col_adm2 = st.columns(2)
                            with col_adm1:
                                taxa_administracao = st.number_input("Taxa de Administração (% a.a.)", min_value=0.0, step=0.1, value=0.0, key="taxa_adm_acao")
                            with col_adm2:
                                dias_resgate = st.number_input("Dias para Resgate (D+)", min_value=0, step=1, value=0, key="dias_resgate_acao")
                    
                    if st.button("Salvar Transação", type="primary"):
                        try:
                            nome_validado = nome_final.strip().upper()
                            if not is_custom:
                                nome_validado = ticker_valido(nome_validado)
                            else:
                                if not nome_validado:
                                    raise ValidacaoError("Informe o nome do ativo.")

                            preco_ok = valor_positivo(preco_compra, "preço de compra")
                            qtd_ok = valor_positivo(quantidade, "quantidade")
                            data_ok = normalizar_data(data_compra)
                            
                            valor_pago_ok = None
                            if is_usd_asset:
                                taxa_ok = valor_positivo(taxa_cambio, "taxa de câmbio")
                                valor_pago_ok = taxa_ok * preco_ok * qtd_ok

                            from src.models.ativos import Acao, FII, RendaFixa

                            tipo_ativo_lower = tipo_ativo.lower()
                            if "ação" in tipo_ativo_lower or "acao" in tipo_ativo_lower or "bdr" in tipo_ativo_lower or "criptomoeda" in tipo_ativo_lower:
                                novo_inv = Acao(
                                    ticker=nome_validado,
                                    nome=nome_validado,
                                    quantidade=qtd_ok,
                                    preco_compra=preco_ok,
                                    data_compra=data_ok,
                                    plataforma=plataforma or "Não informada",
                                    operacao_usd=is_usd_asset,
                                    valor_pago=valor_pago_ok,
                                    is_custom=is_custom,
                                    tipo=tipo_ativo
                                )
                            elif "fii" in tipo_ativo_lower or "etf" in tipo_ativo_lower:
                                novo_inv = FII(
                                    ticker=nome_validado,
                                    nome=nome_validado,
                                    quantidade=qtd_ok,
                                    preco_compra=preco_ok,
                                    data_compra=data_ok,
                                    plataforma=plataforma or "Não informada",
                                    operacao_usd=is_usd_asset,
                                    valor_pago=valor_pago_ok,
                                    is_custom=is_custom,
                                    tipo=tipo_ativo
                                )
                            else:
                                taxa = 0.10
                                novo_inv = RendaFixa(nome=nome_final, quantidade=quantidade, preco_compra=preco_compra, data_compra=data_compra.strftime("%d/%m/%Y"), taxa_anual=taxa, plataforma=plataforma, is_custom=is_custom)

                            st.session_state.investimentos.append(novo_inv)
                            salvar_dados("investimentos", st.session_state.investimentos)
                            st.session_state.pop("precos_atuais", None)
                            feedback_sucesso(f"{nome_validado} adicionado com sucesso!")
                            st.switch_page("pages/portfolio.py")
                        except Exception as erro:
                            import traceback
                            traceback.print_exc()
                            exibir_erro_amigavel(erro, "cadastro do investimento")


st.markdown("---")
st.subheader("Gerenciar Investimentos")

if not st.session_state.investimentos:
    st.success("Nenhum investimento cadastrado.")
else:
    for i, inv in enumerate(st.session_state.investimentos):
        inv_dict = PortfolioService.normalizar_investimento(inv)
        nome = inv_dict.get("nome", "Desconhecido")
        tipo = inv_dict.get("tipo", "Outro")
        qtd = float(inv_dict.get("quantidade", 0) or 0)
        aportes_list = inv_dict.get("aportes", [])
        num_aportes = len(aportes_list)
        label_aportes = f" | {num_aportes} aporte(s)" if num_aportes > 0 else ""

        is_expanded = st.session_state.get("expander_aberto_inv") == nome
        with st.expander(f"{nome} - {tipo} (Qtd: {qtd:.4f}{label_aportes})", expanded=is_expanded):

            # ─── Subseção: Histórico de Aportes ───
            if aportes_list:
                st.markdown("#### Histórico de Aportes")
                import pandas as pd
                dados_aportes = []
                for idx_a, aporte in enumerate(aportes_list):
                    dados_aportes.append({
                        "#": idx_a + 1,
                        "Data": aporte.get("data", "-"),
                        "Valor (R$)": float(aporte.get("valor", 0)),
                        "Preço Unitário": float(aporte.get("preco_unitario", 0)),
                        "Quantidade": float(aporte.get("quantidade", 0)),
                    })
                df_aportes = pd.DataFrame(dados_aportes)
                st.dataframe(
                    df_aportes.style.format({
                        "Valor (R$)": "R$ {:,.2f}",
                        "Preço Unitário": "R$ {:,.2f}",
                        "Quantidade": "{:,.4f}",
                    }),
                    width="stretch",
                    hide_index=True,
                    height=min(35 * (len(dados_aportes) + 1) + 10, 300)
                )
                
                preco_medio = PortfolioService.calcular_preco_medio_aportes(aportes_list)
                valor_total_ap = PortfolioService.calcular_valor_total_aportes(aportes_list)
                col_res1, col_res2, col_res3 = st.columns(3)
                col_res1.metric("Total Aportado", f"R$ {valor_total_ap:,.2f}")
                col_res2.metric("Preço Médio", f"R$ {preco_medio:,.2f}")
                col_res3.metric("Quantidade Total", f"{qtd:,.4f}")
                st.markdown("---")

            # ─── Botões de Ação ───
            col_b1, col_b2, col_b3 = st.columns(3)
            with col_b1:
                if st.button("Fazer novo aporte", key=f"btn_ap_{i}", use_container_width=True):
                    st.session_state[f"acao_inv_{i}"] = "aporte"
                    st.rerun()
            with col_b2:
                if st.button("Editar Investimento", key=f"btn_ed_{i}", use_container_width=True):
                    st.session_state[f"acao_inv_{i}"] = "editar"
                    st.rerun()
            with col_b3:
                if st.button("Vender", key=f"btn_vd_{i}", use_container_width=True):
                    st.session_state[f"acao_inv_{i}"] = "vender"
                    st.rerun()

            acao_atual = st.session_state.get(f"acao_inv_{i}", None)

            # ─── Subseção: Fazer Novo Aporte ───
            if acao_atual == "aporte":
                st.markdown("#### Fazer Novo Aporte")
                is_renda_fixa = "renda fixa" in tipo.lower()
                is_usd = inv_dict.get("operacao_usd", False)

                with st.form(f"form_aporte_{i}", enter_to_submit=False):
                    col_ap1, col_ap2 = st.columns(2)
                    aporte_data = col_ap1.date_input(
                        "Data do Aporte",
                        value=datetime.date.today(),
                        format="DD/MM/YYYY",
                        key=f"aporte_data_{i}"
                    )
                    aporte_data_key = f"last_aporte_data_{i}"
                    if st.session_state.get(aporte_data_key) != aporte_data:
                        st.session_state[aporte_data_key] = aporte_data
                        st.session_state.pop(f"aporte_preco_{i}", None)

                    if is_renda_fixa:
                        with col_ap2:
                            aporte_valor = moeda_input(
                                "Valor do Aporte (R$)",
                                value=100.0, min_value=0.01,
                                key=f"aporte_valor_{i}"
                            )
                        aporte_qtd = 1.0
                        aporte_preco = aporte_valor
                    else:
                        aporte_qtd = col_ap2.number_input(
                            "Quantidade",
                            min_value=0.0001, step=0.0001, value=1.0,
                            format="%.4f", key=f"aporte_qtd_{i}"
                        )
                        # Buscar preco historico da data do aporte, sem cair para cotacao atual.
                        preco_sugerido = PortfolioService.obter_preco_historico_investimento(inv_dict, aporte_data)
                        if preco_sugerido is None:
                            preco_sugerido = float(inv_dict.get("preco_compra", 0.0))

                        col_ap3, col_ap4 = st.columns(2)
                        with col_ap3:
                            aporte_preco = moeda_input(
                                "Preço Unitário" + (" (US$)" if is_usd else " (R$)"),
                                value=float(preco_sugerido), min_value=0.0,
                                key=f"aporte_preco_{i}"
                            )
                        if is_usd:
                            with col_ap4:
                                aporte_cambio = moeda_input(
                                    "Taxa de Câmbio (R$/US$)",
                                    value=5.30, min_value=0.01,
                                    key=f"aporte_cambio_{i}"
                                )
                        else:
                            aporte_cambio = 1.0
                        aporte_valor = aporte_qtd * aporte_preco

                    modificar_anteriores = st.checkbox(
                        "Desejo modificar valores dos aportes anteriores",
                        key=f"mod_anteriores_{i}"
                    )

                    # Edição inline de aportes existentes
                    aportes_editados = []
                    if modificar_anteriores and aportes_list:
                        st.markdown("**Editar Aportes Anteriores:**")
                        for idx_a, aporte in enumerate(aportes_list):
                            st.markdown(f"*Aporte #{idx_a + 1}*")
                            col_ed1, col_ed2, col_ed3 = st.columns(3)
                            ed_data = col_ed1.text_input(
                                f"Data", value=aporte.get("data", ""),
                                key=f"ed_data_{i}_{idx_a}"
                            )
                            with col_ed2:
                                ed_valor = moeda_input(
                                    f"Valor (R$)", value=float(aporte.get("valor", 0)),
                                    min_value=0.0, key=f"ed_valor_{i}_{idx_a}"
                                )
                            ed_qtd = col_ed3.number_input(
                                f"Quantidade", value=float(aporte.get("quantidade", 0)),
                                min_value=0.0001, step=0.0001, format="%.4f",
                                key=f"ed_qtd_{i}_{idx_a}"
                            )
                            aportes_editados.append({
                                "valor": ed_valor,
                                "data": ed_data,
                                "preco_unitario": round(ed_valor / ed_qtd, 2) if ed_qtd > 0 else 0,
                                "quantidade": ed_qtd,
                                "valor_pago": aporte.get("valor_pago"),
                            })

                    submit_aporte = st.form_submit_button("Registrar Aporte", type="primary")

                    if submit_aporte:
                        try:
                            inv_obj = st.session_state.investimentos[i]

                            # Se modificou aportes anteriores, aplicar edições
                            if modificar_anteriores and aportes_editados:
                                if hasattr(inv_obj, "aportes"):
                                    inv_obj.aportes = aportes_editados
                                elif isinstance(inv_obj, dict):
                                    inv_obj["aportes"] = aportes_editados
                                # Recalcular totais dos aportes editados
                                qtd_total = sum(a["quantidade"] for a in aportes_editados)
                                valor_total = sum(a["valor"] for a in aportes_editados)
                                if hasattr(inv_obj, "quantidade"):
                                    inv_obj.quantidade = qtd_total
                                    inv_obj.preco_compra = round(valor_total / qtd_total, 2) if qtd_total > 0 else 0
                                    if is_usd and hasattr(inv_obj, "valor_pago"):
                                        inv_obj.valor_pago = sum(
                                            a.get("valor_pago") if a.get("valor_pago") is not None else a["valor"]
                                            for a in aportes_editados
                                        )
                                elif isinstance(inv_obj, dict):
                                    inv_obj["quantidade"] = qtd_total
                                    inv_obj["preco_compra"] = round(valor_total / qtd_total, 2) if qtd_total > 0 else 0
                                    if is_usd:
                                        inv_obj["valor_pago"] = sum(
                                            a.get("valor_pago") if a.get("valor_pago") is not None else a["valor"]
                                            for a in aportes_editados
                                        )
                                        inv_obj["valor_investido"] = inv_obj["valor_pago"]
                                    else:
                                        inv_obj["valor_investido"] = valor_total

                            # Adicionar o novo aporte
                            if hasattr(inv_obj, "adicionar_aporte"):
                                if is_renda_fixa:
                                    inv_obj.adicionar_aporte(
                                        valor=aporte_valor,
                                        data=aporte_data.strftime("%d/%m/%Y"),
                                        preco_unitario=aporte_preco,
                                        quantidade=1
                                    )
                                else:
                                    valor_pago_ap = aporte_qtd * aporte_preco * aporte_cambio if is_usd else None
                                    inv_obj.adicionar_aporte(
                                        valor=aporte_valor,
                                        data=aporte_data.strftime("%d/%m/%Y"),
                                        preco_unitario=aporte_preco,
                                        quantidade=aporte_qtd,
                                        valor_pago_aporte=valor_pago_ap
                                    )
                            else:
                                # Investimento é dict (legado/custom) — manipulação manual
                                if not inv_obj.get("aportes"):
                                    inv_obj["aportes"] = [{
                                        "valor": float(inv_obj.get("preco_compra", 0)) * float(inv_obj.get("quantidade", 0)),
                                        "data": inv_obj.get("data_compra", ""),
                                        "preco_unitario": float(inv_obj.get("preco_compra", 0)),
                                        "quantidade": float(inv_obj.get("quantidade", 0)),
                                        "valor_pago": inv_obj.get("valor_pago") if is_usd else None,
                                    }]
                                novo_ap = {
                                    "valor": round(aporte_valor, 2),
                                    "data": aporte_data.strftime("%d/%m/%Y") if hasattr(aporte_data, "strftime") else str(aporte_data),
                                    "preco_unitario": aporte_preco,
                                    "quantidade": aporte_qtd if not is_renda_fixa else 1,
                                    "valor_pago": aporte_qtd * aporte_preco * aporte_cambio if is_usd else None,
                                }
                                inv_obj["aportes"].append(novo_ap)
                                qtd_total = sum(a["quantidade"] for a in inv_obj["aportes"])
                                valor_total = sum(a["valor"] for a in inv_obj["aportes"])
                                inv_obj["quantidade"] = qtd_total
                                inv_obj["preco_compra"] = round(valor_total / qtd_total, 2) if qtd_total > 0 else 0
                                if is_usd:
                                    inv_obj["valor_pago"] = sum(
                                        a.get("valor_pago") if a.get("valor_pago") is not None else a["valor"]
                                        for a in inv_obj["aportes"]
                                    )
                                    inv_obj["valor_investido"] = inv_obj["valor_pago"]
                                else:
                                    inv_obj["valor_investido"] = valor_total

                            st.session_state.investimentos[i] = inv_obj
                            salvar_dados("investimentos", st.session_state.investimentos)
                            st.session_state.pop("precos_atuais", None)
                            feedback_sucesso(f"Aporte de R$ {aporte_valor:,.2f} registrado com sucesso!")
                            st.rerun()
                        except Exception as erro:
                            import traceback
                            traceback.print_exc()
                            exibir_erro_amigavel(erro, "registro do aporte")

            # ─── Subseção: Editar Investimento ───
            if acao_atual == "editar":
                st.markdown("#### Editar Investimento")
                st.markdown("**Dados Principais**")
                col_nome, col_tipo = st.columns(2)
                novo_nome = col_nome.text_input("Nome", value=nome, key=f"edit_nome_{i}")
                novo_tipo = col_tipo.text_input("Tipo", value=tipo, key=f"edit_tipo_{i}")
            
                is_usd = inv_dict.get("operacao_usd", False)
                
                try:
                    if "-" in inv_dict.get("data_compra", ""):
                        _dt_compra = datetime.datetime.strptime(inv_dict.get("data_compra", ""), "%Y-%m-%d").date()
                    else:
                        _dt_compra = datetime.datetime.strptime(inv_dict.get("data_compra", ""), "%d/%m/%Y").date()
                except (ValueError, TypeError):
                    _dt_compra = datetime.date.today()

                if f"last_date_{i}" not in st.session_state:
                    st.session_state[f"last_date_{i}"] = _dt_compra

                col_data, col_plat = st.columns(2)
                nova_data = col_data.date_input("Data de Compra", value=_dt_compra, format="DD/MM/YYYY", key=f"edit_data_{i}")
                nova_plataforma = col_plat.text_input("Plataforma", value=inv_dict.get("plataforma", ""), key=f"edit_plat_{i}")
                
                @st.cache_data(ttl=3600, show_spinner=False)
                def fetch_historical_price(ticker, data_ref):
                    return PortfolioService.obter_preco_historico(ticker, data_ref)
                
                if nova_data != st.session_state[f"last_date_{i}"]:
                    st.session_state[f"last_date_{i}"] = nova_data
                    if novo_tipo not in ["Renda Fixa", "Outro"]:
                        ticker_busca = inv_dict.get("ticker", novo_nome)
                        novo_preco_sug = fetch_historical_price(ticker_busca, nova_data.strftime("%Y-%m-%d"))
                        if novo_preco_sug is not None:
                            novo_preco_sug = float(novo_preco_sug)
                            st.session_state[f"edit_preco_{i}"] = novo_preco_sug

                if nova_data != _dt_compra and novo_tipo not in ["Renda Fixa", "Outro"]:
                    ticker_busca = inv_dict.get("ticker", novo_nome)
                    preco_sugerido = fetch_historical_price(ticker_busca, nova_data.strftime("%Y-%m-%d"))
                    if preco_sugerido is not None:
                        preco_sugerido = float(preco_sugerido)
                        moeda = "US$" if is_usd else "R$"
                        historico_text = f"Preço sugerido para o dia: {moeda} {preco_sugerido:.2f}"
                        st.success(historico_text)

                if is_usd:
                    taxa_antiga = 5.0
                    if float(inv_dict.get("quantidade", 1) or 1) * float(inv_dict.get("preco_compra", 1) or 1) > 0:
                        taxa_antiga = float(inv_dict.get("valor_investido", 0)) / (float(inv_dict.get("quantidade", 1)) * float(inv_dict.get("preco_compra", 1)))
                    col_qtd, col_preco, col_taxa = st.columns(3)
                    nova_qtd = col_qtd.number_input("Quantidade", value=float(qtd), min_value=0.0001, step=0.0001, format="%.4f", key=f"edit_qtd_{i}")
                    
                    val_preco_inicial = float(inv_dict.get("preco_compra", 0.0))
                    if f"edit_preco_{i}" not in st.session_state:
                        st.session_state[f"edit_preco_{i}"] = val_preco_inicial

                    with col_preco:
                        novo_preco = moeda_input("Preço de Compra", value=float(st.session_state[f"edit_preco_{i}"]), min_value=0.0, key=f"edit_preco_{i}")
                    with col_taxa:
                        nova_taxa = moeda_input("Taxa Câmbio (R$/US$)", value=float(taxa_antiga), min_value=0.0, key=f"edit_taxa_{i}")
                else:
                    col_qtd, col_preco = st.columns(2)
                    nova_qtd = col_qtd.number_input("Quantidade", value=float(qtd), min_value=0.0001, step=0.0001, format="%.4f", key=f"edit_qtd_{i}")
                    
                    val_preco_inicial = float(inv_dict.get("preco_compra", 0.0))
                    if f"edit_preco_{i}" not in st.session_state:
                        st.session_state[f"edit_preco_{i}"] = val_preco_inicial
                        
                    with col_preco:
                        novo_preco = moeda_input("Preço de Compra", value=float(st.session_state[f"edit_preco_{i}"]), min_value=0.0, key=f"edit_preco_{i}")
                    nova_taxa = 1.0

                st.markdown("---")
                status_atual = inv_dict.get("status", "Ativo")
                reverter_venda = False
                if status_atual == "Vendido":
                    reverter_venda = st.checkbox("Reverter Venda (Voltar para Ativo)", value=False, key=f"edit_rev_{i}")

                col_btn1, col_btn2 = st.columns(2)
                submit_edit = col_btn1.button("Salvar Alterações", type="primary", key=f"submit_edit_{i}")
                submit_delete = col_btn2.button("Excluir Investimento", key=f"submit_del_{i}")

                if submit_edit:
                    try:
                        quantidade_ok = valor_positivo(nova_qtd, "quantidade")
                        preco_ok = valor_positivo(novo_preco, "preço de compra")
                        data_ok = normalizar_data(nova_data, "data de compra")
                        novo_nome_ok = novo_nome.strip().upper() or nome
                        is_custom_inv = inv_dict.get("is_custom", False)
                        if not is_custom_inv and novo_tipo in ["Ação", "FII", "ETF", "BDR", "Criptomoeda"]:
                            novo_nome_ok = ticker_valido(novo_nome_ok)
                            
                        valor_investido = PortfolioService.calcular_valor_investido(quantidade_ok, preco_ok)
                        if is_usd:
                            taxa_ok = valor_positivo(nova_taxa, "taxa de câmbio")
                            valor_investido = valor_investido * taxa_ok

                        inv_atualizado = dict(inv_dict)
                        inv_atualizado.update({
                            "nome": novo_nome_ok,
                            "ticker": novo_nome_ok if novo_tipo in ["Ação", "FII", "ETF", "BDR", "Criptomoeda"] else inv_dict.get("ticker", novo_nome_ok),
                            "tipo": novo_tipo,
                            "quantidade": quantidade_ok,
                            "preco_compra": preco_ok,
                            "valor_investido": valor_investido,
                            "valor_pago": valor_investido if is_usd else None,
                            "data_compra": data_ok,
                            "plataforma": nova_plataforma or "Não informada",
                        })
                    
                        if reverter_venda:
                            inv_atualizado["status"] = "Ativo"
                            inv_atualizado.pop("data_venda", None)
                            inv_atualizado.pop("preco_venda", None)
                            inv_atualizado.pop("taxas_venda", None)

                        st.session_state.investimentos[i] = inv_atualizado
                        salvar_dados("investimentos", st.session_state.investimentos)
                        st.session_state.pop("precos_atuais", None)
                        
                        st.session_state.pop(f"last_date_{i}", None)
                        st.session_state.pop(f"edit_preco_{i}", None)
                        
                        feedback_sucesso("Investimento atualizado!")
                        st.rerun()
                    except Exception as erro:
                        import traceback
                        traceback.print_exc()
                        exibir_erro_amigavel(erro, "edição do investimento")

                if submit_delete:
                    try:
                        st.session_state.investimentos.pop(i)
                        salvar_dados("investimentos", st.session_state.investimentos)
                        st.session_state.pop("precos_atuais", None)
                        
                        st.session_state.pop(f"last_date_{i}", None)
                        st.session_state.pop(f"edit_preco_{i}", None)
                    
                        if "metas" not in st.session_state:
                            st.session_state.metas = carregar_dados("metas") or []
                        
                        if "metas" in st.session_state:
                            metas_modificadas = False
                            for meta in st.session_state.metas:
                                m_dict = meta if isinstance(meta, dict) else meta.to_dict()
                                if m_dict.get("ativo_vinculado") == nome:
                                    if isinstance(meta, dict):
                                        meta["valor_atual"] = 0.0
                                        meta["ativo_vinculado"] = None
                                    else:
                                        meta.valor_atual = 0.0
                                        meta.ativo_vinculado = None
                                    metas_modificadas = True
                        
                            if metas_modificadas:
                                salvar_dados("metas", st.session_state.metas)

                        feedback_sucesso("Investimento removido!")
                        st.rerun()
                    except Exception as erro:
                        import traceback
                        traceback.print_exc()
                        exibir_erro_amigavel(erro, "exclusão do investimento")

            # ─── Subseção: Vender Investimento ───
            elif acao_atual == "vender":
                st.markdown("#### Vender Investimento")
                with st.form(f"form_venda_inv_{i}", enter_to_submit=False):
                    st.markdown(f"**Vender {nome}**")
                    
                    precos_atuais = PortfolioService.buscar_precos_pendentes(
                        [inv_dict], st.session_state.get("precos_atuais", {})
                    )
                    st.session_state.precos_atuais = precos_atuais
                    preco_atual_sugerido = PortfolioService.obter_preco_cotacao(inv_dict, precos_atuais)
                    if preco_atual_sugerido is None:
                        preco_atual_sugerido = 0.0
                    
                    preco_venda_default = float(inv_dict.get("preco_venda", preco_atual_sugerido if preco_atual_sugerido > 0 else inv_dict.get("preco_compra", 0)))
                
                    tipo_venda = st.radio("Tipo de Venda", ["Venda Total", "Venda Parcial"], horizontal=True)

                    col_venda1, col_venda2, col_venda3, col_venda4 = st.columns(4)
                    try:
                        dt_v_str = inv_dict.get("data_venda", datetime.date.today().strftime("%d/%m/%Y"))
                        if "-" in dt_v_str:
                            _dt_venda = datetime.datetime.strptime(dt_v_str, "%Y-%m-%d").date()
                        else:
                            _dt_venda = datetime.datetime.strptime(dt_v_str, "%d/%m/%Y").date()
                    except (ValueError, TypeError):
                        _dt_venda = datetime.date.today()
                    nova_data_venda = col_venda1.date_input("Data de Venda", value=_dt_venda, format="DD/MM/YYYY", key=f"edit_venda_{i}")
                    with col_venda2:
                        novo_preco_venda = moeda_input(
                            "Preço de Venda (Unitário)",
                            value=preco_venda_default,
                            min_value=0.0,
                            key=f"preco_venda_{i}",
                            help="Deixe o valor sugerido para usar o fechamento atual."
                        )
                    with col_venda3:
                        novas_taxas_venda = moeda_input(
                            "Taxas de Venda (Total)",
                            value=float(inv_dict.get("taxas_venda", 0.0)),
                            min_value=0.0,
                            key=f"taxas_venda_{i}"
                        )
                    with col_venda4:
                        irrf_retido = moeda_input(
                            "IRRF Retido",
                            value=float(inv_dict.get("irrf_retido", 0.0)),
                            min_value=0.0,
                            key=f"irrf_retido_{i}",
                            help="Valor de IRRF informado na nota de corretagem."
                        )

                    try:
                        data_compra_ir = normalizar_data(inv_dict.get("data_compra"), "data de compra")
                        data_venda_ir = normalizar_data(nova_data_venda, "data de venda")
                        day_trade_default = data_compra_ir == data_venda_ir
                    except Exception:
                        day_trade_default = False
                    day_trade_operacao = st.checkbox(
                        "Operação day trade",
                        value=bool(inv_dict.get("day_trade", day_trade_default)),
                        key=f"day_trade_{i}"
                    )

                    if tipo_venda == "Venda Parcial":
                        qtd_vendida = st.number_input("Quantidade Vendida", min_value=0.0001, max_value=float(qtd), value=float(qtd)/2, step=0.0001, format="%.4f")
                    else:
                        qtd_vendida = float(qtd)

                    submit_venda = st.form_submit_button("Confirmar Venda", type="primary")
                    
                    if submit_venda:
                        try:
                            if tipo_venda == "Venda Total" or qtd_vendida >= float(qtd):
                                inv_atualizado = dict(inv_dict)
                                inv_atualizado.update({
                                    "status": "Vendido",
                                    "data_venda": normalizar_data(nova_data_venda, "data de venda"),
                                    "preco_venda": novo_preco_venda,
                                    "taxas_venda": novas_taxas_venda,
                                    "irrf_retido": irrf_retido,
                                    "day_trade": day_trade_operacao
                                })
                                st.session_state.investimentos[i] = inv_atualizado
                            else:
                                # Venda Parcial: Dividir o investimento
                                prop_vendida = qtd_vendida / float(qtd) if float(qtd) > 0 else 1.0
                                inv_vendido = dict(inv_dict)
                                inv_vendido.update({
                                    "status": "Vendido",
                                    "quantidade": qtd_vendida,
                                    "valor_investido": qtd_vendida * float(inv_dict.get("preco_compra", 0)),
                                    "data_venda": normalizar_data(nova_data_venda, "data de venda"),
                                    "preco_venda": novo_preco_venda,
                                    "taxas_venda": novas_taxas_venda,
                                    "irrf_retido": irrf_retido,
                                    "day_trade": day_trade_operacao
                                })
                                if inv_vendido.get("valor_pago") is not None:
                                    inv_vendido["valor_pago"] = float(inv_vendido["valor_pago"]) * prop_vendida
                                if "aportes" in inv_vendido:
                                    del inv_vendido["aportes"] # Limpar os aportes do item vendido para não duplicar no histórico
                                
                                inv_restante = st.session_state.investimentos[i]
                                nova_qtd = float(qtd) - qtd_vendida
                                prop = nova_qtd / float(qtd) if float(qtd) > 0 else 1.0
                                
                                novo_valor_investido = nova_qtd * float(inv_dict.get("preco_compra", 0))
                                
                                if hasattr(inv_restante, "quantidade"):
                                    inv_restante.quantidade = nova_qtd
                                    if hasattr(inv_restante, "valor_investido"):
                                        inv_restante.valor_investido = novo_valor_investido
                                    if hasattr(inv_restante, "valor_pago") and getattr(inv_restante, "valor_pago", None) is not None:
                                        inv_restante.valor_pago = float(inv_restante.valor_pago) * prop
                                    if hasattr(inv_restante, "aportes") and inv_restante.aportes:
                                        for ap in inv_restante.aportes:
                                            ap["quantidade"] = float(ap.get("quantidade", 0)) * prop
                                            ap["valor"] = float(ap.get("valor", 0)) * prop
                                            if ap.get("valor_pago") is not None:
                                                ap["valor_pago"] = float(ap["valor_pago"]) * prop
                                else:
                                    inv_restante["quantidade"] = nova_qtd
                                    inv_restante["valor_investido"] = novo_valor_investido
                                    if inv_restante.get("valor_pago") is not None:
                                        inv_restante["valor_pago"] = float(inv_restante["valor_pago"]) * prop
                                    if inv_restante.get("aportes"):
                                        for ap in inv_restante["aportes"]:
                                            ap["quantidade"] = float(ap.get("quantidade", 0)) * prop
                                            ap["valor"] = float(ap.get("valor", 0)) * prop
                                            if ap.get("valor_pago") is not None:
                                                ap["valor_pago"] = float(ap["valor_pago"]) * prop
                                
                                st.session_state.investimentos[i] = inv_restante
                                st.session_state.investimentos.append(inv_vendido)

                            salvar_dados("investimentos", st.session_state.investimentos)
                            st.session_state.pop("precos_atuais", None)
                            feedback_sucesso("Venda registrada com sucesso!")
                            st.rerun()
                        except Exception as erro:
                            import traceback
                            traceback.print_exc()
                            exibir_erro_amigavel(erro, "venda do investimento")

