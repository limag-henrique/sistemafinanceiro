import datetime

import streamlit as st

from src.exceptions import ValidacaoError

from src.services.portfolio_service import PortfolioService
from src.services.storage_service import salvar_dados, carregar_dados
from src.services.ui_helpers import exibir_erro_amigavel
from src.services.validadores import normalizar_data, ticker_valido, valor_positivo

st.title("Investimentos")
st.caption("Registre compras de ativos e operações cambiais com validação defensiva.")

try:
    st.session_state.investimentos = carregar_dados("investimentos")
except Exception as erro:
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

tipo_operacao = st.radio("Tipo de Operação", ["Ativo em Real", "Ativo em Dólar", "Saldo convertido em dólar"])

if tipo_operacao in ["Ativo em Real", "Ativo em Dólar"]:
    is_usd_asset = tipo_operacao == "Ativo em Dólar"
    st.subheader("Busca Inteligente de Ativos")
    
    termo_busca = st.text_input(
        "Pesquisar Ativo (Nome ou Ticker)",
        placeholder="Ex: Apple, PETR4, Tesouro, CDB, Poupança" if not is_usd_asset else "Ex: Apple, AMD, Bitcoin",
        key="termo_busca_investimento"
    )
    
    if termo_busca:
        from src.services.yfinance_client import buscar_ativos_por_nome
        from src.data.renda_fixa_br import buscar_renda_fixa_local
        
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
            
        ativo_selecionado = st.selectbox("Selecione um Ativo", opcoes, key="selectbox_ativo")
        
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
            st.success(f"Ativo de Renda Fixa selecionado: **{rf_data['nome']}** ({rf_data['indexador']})")
        else:
            # Selecionou um ativo da API Yahoo
            try:
                parte_apos_tag = ativo_selecionado.split("] ")[1]  # "SYMBOL - Name (Exchange)"
                nome_final = parte_apos_tag.split(" - ")[0].strip().upper()
            except (IndexError, ValueError):
                nome_final = ativo_selecionado.strip().upper()
            st.success(f"Ativo selecionado: {nome_final}")
        
        # Persistir seleção no session_state para evitar perda
        st.session_state.nome_final_investimento = nome_final
        st.session_state.is_renda_fixa_selecionada = is_renda_fixa_local
        st.session_state.rf_data_selecionada = rf_data
            
        if is_custom or nome_final:
            data_compra = st.date_input("Data da Compra / Aplicação", value=datetime.date.today(), format="DD/MM/YYYY")
            
            # --- Formulário adaptado para Renda Fixa ---
            if is_renda_fixa_local or (is_custom and not is_usd_asset):
                # Renda Fixa: pedir valor aplicado, banco, taxa, etc.
                st.markdown("---")
                st.markdown("### Dados do Investimento de Renda Fixa")
                
                col_rf1, col_rf2 = st.columns(2)
                with col_rf1:
                    valor_aplicado = st.number_input("Valor Aplicado (R$)", min_value=0.01, step=100.0, value=1000.0, format="%.2f")
                
                with col_rf2:
                    plataforma = st.text_input("Plataforma/Corretora", placeholder="Ex: XP, App do Banco").strip()
                
                # Tipo de rendimento
                taxa_fixa_adc = 0.10
                percentual_cdi = 0.0
                
                if rf_data and rf_data.get("solicita_percentual"):
                    if "CDI" in rf_data.get("indexador", ""):
                        percentual_cdi = st.number_input("Percentual do CDI (%)", min_value=0.0, step=1.0, value=100.0,
                                                          help="Ex: 110 para 110% do CDI")
                        st.info("O sistema usará a taxa CDI do Banco Central para calcular seu rendimento automaticamente.")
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
                
                # Taxa de administração e dias para resgate
                col_adm1, col_adm2 = st.columns(2)
                with col_adm1:
                    taxa_administracao = st.number_input("Taxa de Administração (% a.a.)", min_value=0.0, step=0.1, value=0.0)
                with col_adm2:
                    dias_resgate = st.number_input("Dias para Resgate (D+)", min_value=0, step=1, value=0,
                                                    help="Ex: D+0 para liquidez diária, D+30 para 30 dias")
                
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
                        st.success(f"{nome_validado} adicionado com sucesso!")
                        st.switch_page("pages/portfolio.py")
                    except Exception as erro:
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

                tipo_ativo = st.selectbox("Tipo de Ativo", tipos_disponiveis, index=idx_sugerido)
                plataforma = st.text_input("Plataforma/Corretora", placeholder="Ex: XP, Binance, B3").strip()
                
                # Taxa de administração e dias para resgate (para qualquer ativo)
                with st.expander("Taxa de Administração e Resgate (Opcional)"):
                    col_adm1, col_adm2 = st.columns(2)
                    with col_adm1:
                        taxa_administracao = st.number_input("Taxa de Administração (% a.a.)", min_value=0.0, step=0.1, value=0.0, key="taxa_adm_acao")
                    with col_adm2:
                        dias_resgate = st.number_input("Dias para Resgate (D+)", min_value=0, step=1, value=0, key="dias_resgate_acao")
                
                preco_buscado = 0.0
                if not is_custom and nome_final:
                    from src.services.yfinance_client import buscar_historico_datas
                    data_fim = data_compra + datetime.timedelta(days=5)
                    historico = buscar_historico_datas(nome_final, data_compra.strftime("%Y-%m-%d"), data_fim.strftime("%Y-%m-%d"))
                    if historico:
                        preco_buscado = historico[0]["fechamento"]
                        moeda = "US$" if is_usd_asset else "R$"
                        st.info(f"Preço histórico sugerido para o dia: {moeda} {preco_buscado:.2f}")
                        
                preco_compra = st.number_input("Preço de Compra (Unidade)", min_value=0.0, step=1.0, value=float(preco_buscado), format="%.2f")
                quantidade = st.number_input("Quantidade Adquirida", min_value=0.01, step=1.0, value=1.0, format="%.4f")
                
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
                            )
                        else:
                            taxa = 0.10
                            novo_inv = RendaFixa(nome=nome_final, quantidade=quantidade, preco_compra=preco_compra, data_compra=data_compra.strftime("%d/%m/%Y"), taxa_anual=taxa, plataforma=plataforma, is_custom=is_custom)
                            
                        st.session_state.investimentos.append(novo_inv)
                        salvar_dados("investimentos", st.session_state.investimentos)
                        st.session_state.pop("precos_atuais", None)
                        st.success(f"{nome_validado} adicionado com sucesso!")
                        st.switch_page("pages/portfolio.py")
                    except Exception as erro:
                        exibir_erro_amigavel(erro, "cadastro do investimento")

elif tipo_operacao == "Saldo convertido em dólar":
    st.subheader("Cadastro de Operação Cambial e Saldo em Dólar")

    col_n1, col_n2 = st.columns(2)
    nome_usd = col_n1.text_input("Ativo / Identificador", value="USD").strip().upper()
    plataforma = col_n2.text_input("Plataforma/Corretora (USD)", placeholder="Ex: Avenue, Nomad, Wise").strip()
    data_compra_usd = st.date_input("Data da Compra / Conversão", value=datetime.date.today(), format="DD/MM/YYYY")
    
    valor_pago_brl = st.number_input("Valor Bruto Pago em Real (R$)", min_value=0.0, step=100.0, value=1000.0, format="%.2f")
    
    cotacao_buscada = 5.0
    from src.services.yfinance_client import buscar_historico_datas
    historico = buscar_historico_datas("BRL=X", data_compra_usd.strftime("%Y-%m-%d"), (data_compra_usd + datetime.timedelta(days=5)).strftime("%Y-%m-%d"))
    if historico:
        cotacao_buscada = historico[0]["fechamento"]
        st.info(f"Cotação automática encontrada para o dia da operação: R$ {cotacao_buscada:.4f}")
        
    cotacao_compra = st.number_input("Cotação Utilizada (R$)", min_value=0.1, step=0.01, value=float(cotacao_buscada), help="Modifique se houver spread ou IOF inclusos na sua cotação.", format="%.4f")
    
    st.markdown("---")
    st.subheader("Taxas e Deduções Específicas")
    tem_taxas = st.checkbox("Informar taxas que reduziram o montante")

    taxa_perc = 0.0
    taxa_fixa = 0.0
    if tem_taxas:
        col_t1, col_t2 = st.columns(2)
        taxa_perc = col_t1.number_input("Impostos/Spread (%)", min_value=0.0, step=0.1, value=1.1)
        taxa_fixa = col_t2.number_input("Taxa Fixa (R$)", min_value=0.0, step=1.0, value=0.0)
        
    valor_taxas_total_brl = (valor_pago_brl * (taxa_perc / 100)) + taxa_fixa
    valor_liquido_brl = valor_pago_brl - valor_taxas_total_brl
    dolares_obtidos = valor_liquido_brl / cotacao_compra if cotacao_compra > 0 else 0

    st.info(
        f"**Simulação da Conversão:**\n\n"
        f"- Valor Bruto: R$ {valor_pago_brl:,.2f}\n"
        f"- Total em Taxas/Deduções: R$ {valor_taxas_total_brl:,.2f}\n"
        f"- Valor Líquido Efetivo: R$ {valor_liquido_brl:,.2f}\n"
        f"- Dólares Obtidos: US$ {dolares_obtidos:,.2f}"
    )

    if st.button("Salvar Operação Cambial", type="primary"):
        try:
            valor_pago_ok = valor_positivo(valor_pago_brl, "valor pago em real")
            cotacao_ok = valor_positivo(cotacao_compra, "cotação")
            if valor_liquido_brl <= 0:
                raise ValidacaoError("As taxas não podem ser maiores ou iguais ao valor bruto pago.")

            novo_inv_usd = {
                "nome": nome_usd or "USD",
                "tipo": "Moeda",
                "valor_investido": valor_pago_ok,
                "preco_compra": cotacao_ok,
                "quantidade": dolares_obtidos,
                "rendimento": 0.0,
                "data_compra": normalizar_data(data_compra_usd),
                "operacao_usd": True,
                "taxas_brl": valor_taxas_total_brl,
                "valor_liquido_brl": valor_liquido_brl,
                "dolares_obtidos": dolares_obtidos,
                "plataforma": plataforma if plataforma else "Não informada",
                "status": "Ativo",
                "is_custom": True,
            }
            st.session_state.investimentos.append(novo_inv_usd)
            salvar_dados("investimentos", st.session_state.investimentos)
            st.session_state.pop("precos_atuais", None)
            st.success("Operação salva com sucesso!")
            st.switch_page("pages/portfolio.py")
        except Exception as erro:
            exibir_erro_amigavel(erro, "cadastro da operação cambial")

st.markdown("---")
st.subheader("Gerenciar Investimentos")

if not st.session_state.investimentos:
    st.info("Nenhum investimento cadastrado.")
else:
    for i, inv in enumerate(st.session_state.investimentos):
        inv_dict = PortfolioService.normalizar_investimento(inv)
        nome = inv_dict.get("nome", "Desconhecido")
        tipo = inv_dict.get("tipo", "Outro")
        qtd = float(inv_dict.get("quantidade", 0) or 0)

        with st.expander(f"{nome} - {tipo} (Qtd: {qtd:.2f})"):
            with st.form(f"form_edit_inv_{i}", enter_to_submit=False):
                st.markdown("**Dados Principais**")
                col_nome, col_tipo = st.columns(2)
                novo_nome = col_nome.text_input("Nome", value=nome)
                novo_tipo = col_tipo.text_input("Tipo", value=tipo)
                
                col_qtd, col_preco = st.columns(2)
                nova_qtd = col_qtd.number_input("Quantidade", value=float(qtd), min_value=0.0, step=0.01)
                novo_preco = col_preco.number_input("Preço de Compra", value=float(inv_dict.get("preco_compra", 0.0)), min_value=0.0, step=0.01)
                
                col_data, col_plat = st.columns(2)
                nova_data = col_data.text_input("Data de Compra (DD/MM/YYYY)", value=inv_dict.get("data_compra", ""))
                nova_plataforma = col_plat.text_input("Plataforma", value=inv_dict.get("plataforma", ""))

                st.markdown("---")
                st.markdown("**Status e Venda**")
                status_atual = inv_dict.get("status", "Ativo")
                novo_status = st.selectbox("Status", ["Ativo", "Vendido"], index=0 if status_atual == "Ativo" else 1)
                
                # Para sugerir o preço atual se estiver vendendo
                preco_atual_sugerido = 0.0
                if "precos_atuais" in st.session_state and novo_nome in st.session_state.precos_atuais:
                    preco_atual_sugerido = st.session_state.precos_atuais[novo_nome]
                    
                if preco_atual_sugerido is None:
                    preco_atual_sugerido = 0.0
                    
                preco_venda_default = float(inv_dict.get("preco_venda", preco_atual_sugerido if preco_atual_sugerido > 0 else inv_dict.get("preco_compra", 0)))
                
                col_venda1, col_venda2, col_venda3 = st.columns(3)
                nova_data_venda = col_venda1.text_input("Data de Venda (DD/MM/YYYY)", value=inv_dict.get("data_venda", datetime.date.today().strftime("%d/%m/%Y")))
                novo_preco_venda = col_venda2.number_input("Preço de Venda (Unitário)", value=preco_venda_default, min_value=0.0, step=0.01, help="Deixe o valor sugerido para usar o fechamento atual.")
                novas_taxas_venda = col_venda3.number_input("Taxas de Venda (Total)", value=float(inv_dict.get("taxas_venda", 0.0)), min_value=0.0, step=1.0)

                st.markdown("---")
                col_btn1, col_btn2 = st.columns(2)
                submit_edit = col_btn1.form_submit_button("Salvar Alterações", type="primary")
                submit_delete = col_btn2.form_submit_button("Excluir Investimento")

                if submit_edit:
                    try:
                        quantidade_ok = valor_positivo(nova_qtd, "quantidade")
                        preco_ok = valor_positivo(novo_preco, "preço de compra")
                        data_ok = normalizar_data(nova_data, "data de compra")
                        novo_nome_ok = novo_nome.strip().upper() or nome
                        valor_investido = PortfolioService.calcular_valor_investido(quantidade_ok, preco_ok)

                        inv_atualizado = dict(inv_dict)
                        inv_atualizado.update({
                            "nome": novo_nome_ok,
                            "ticker": novo_nome_ok if novo_tipo in ["Ação", "FII", "ETF", "BDR", "Criptomoeda"] else inv_dict.get("ticker", novo_nome_ok),
                            "tipo": novo_tipo,
                            "quantidade": quantidade_ok,
                            "preco_compra": preco_ok,
                            "valor_investido": valor_investido,
                            "data_compra": data_ok,
                            "plataforma": nova_plataforma or "Não informada",
                            "status": novo_status,
                        })
                        
                        if novo_status == "Vendido":
                            inv_atualizado.update({
                                "data_venda": normalizar_data(nova_data_venda, "data de venda"),
                                "preco_venda": novo_preco_venda,
                                "taxas_venda": novas_taxas_venda
                            })
                        else:
                            inv_atualizado.pop("data_venda", None)
                            inv_atualizado.pop("preco_venda", None)
                            inv_atualizado.pop("taxas_venda", None)

                        st.session_state.investimentos[i] = inv_atualizado
                        salvar_dados("investimentos", st.session_state.investimentos)
                        st.session_state.pop("precos_atuais", None)
                        st.success("Investimento atualizado!")
                        st.rerun()
                    except Exception as erro:
                        exibir_erro_amigavel(erro, "edição do investimento")

                if submit_delete:
                    try:
                        st.session_state.investimentos.pop(i)
                        salvar_dados("investimentos", st.session_state.investimentos)
                        st.session_state.pop("precos_atuais", None)
                        st.success("Investimento removido!")
                        st.rerun()
                    except Exception as erro:
                        exibir_erro_amigavel(erro, "exclusão do investimento")
