import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import datetime
import os

st.title("Portfólio de Investimentos")
st.caption("Acompanhe seus ativos e a distribuição da sua carteira")

try:
    from src.services.storage_service import carregar_dados
    st.session_state.investimentos = carregar_dados("investimentos")
except Exception:
    pass

investimentos = st.session_state.get("investimentos", [])

if not investimentos:
    st.info("Nenhum investimento registrado no momento.")
else:
    from src.services.portfolio_service import PortfolioService
    from src.services.ui_helpers import exibir_erro_amigavel
    from src.services.validadores import normalizar_data

    investimentos_dicts = [PortfolioService.normalizar_investimento(inv) for inv in investimentos]
    df_inv = pd.DataFrame(investimentos_dicts)

    if "plataforma" not in df_inv.columns:
        df_inv["plataforma"] = "Não informada"
    else:
        df_inv["plataforma"] = df_inv["plataforma"].fillna("Não informada")
        df_inv["plataforma"] = df_inv["plataforma"].replace("", "Não informada")

    if "precos_atuais" not in st.session_state:
        with st.spinner("Buscando cotações atualizadas..."):
            from src.services.yfinance_client import buscar_precos_multiplos
            from src.services.kraken_client import buscar_precos_kraken
            tickers_yfinance = []
            tickers_kraken = []
            for inv in investimentos_dicts:
                if inv.get("is_custom"):
                    continue
                
                nome = inv["nome"]
                is_crypto = inv.get("tipo", "").lower() == "criptomoeda" or "-USD" in nome
                
                if inv.get("operacao_usd"):
                    tickers_yfinance.append("BRL=X")
                    if nome != "USD":
                        if is_crypto:
                            tickers_kraken.append(nome)
                        else:
                            tickers_yfinance.append(nome)
                else:
                    if is_crypto:
                        tickers_kraken.append(nome)
                    else:
                        tickers_yfinance.append(nome)
                        
            precos = buscar_precos_multiplos(list(set(tickers_yfinance)))
            precos_kraken = buscar_precos_kraken(list(set(tickers_kraken)))
            precos.update(precos_kraken)
            st.session_state.precos_atuais = precos

    if st.button("Atualizar Cotações Agora"):
        from src.services.yfinance_client import buscar_precos_multiplos
        from src.services.kraken_client import buscar_precos_kraken
        tickers_yfinance = []
        tickers_kraken = []
        for inv in investimentos_dicts:
            if inv.get("is_custom"):
                continue
            
            nome = inv["nome"]
            is_crypto = inv.get("tipo", "").lower() == "criptomoeda" or "-USD" in nome
            
            if inv.get("operacao_usd"):
                tickers_yfinance.append("BRL=X")
                if nome != "USD":
                    if is_crypto:
                        tickers_kraken.append(nome)
                    else:
                        tickers_yfinance.append(nome)
            else:
                if is_crypto:
                    tickers_kraken.append(nome)
                else:
                    tickers_yfinance.append(nome)
                    
        with st.spinner("Atualizando..."):
            precos = buscar_precos_multiplos(list(set(tickers_yfinance)))
            precos_kraken = buscar_precos_kraken(list(set(tickers_kraken)))
            precos.update(precos_kraken)
            st.session_state.precos_atuais = precos
        st.rerun()

    precos = st.session_state.get("precos_atuais", {})

    from src.services.ir_service import calcular_imposto_renda
    from src.services.bacen_client import calcular_rendimento_renda_fixa

    # Calcular total de dólares investidos em ações USD ATIVAS (para subtrair do saldo convertido)
    total_dolares_em_acoes = 0.0
    # Também calcula saldo líquido real considerando vendas (compras - vendas)
    total_dolares_gastos_em_acoes = 0.0
    total_dolares_recebidos_vendas = 0.0
    for inv in investimentos_dicts:
        if (inv.get("operacao_usd") and inv.get("tipo", "").lower() != "moeda" 
                and inv.get("nome", "") != "USD"):
            qtd = float(inv.get("quantidade", 0) or 0)
            preco = float(inv.get("preco_compra", 0) or 0)
            custo_usd = qtd * preco
            total_dolares_gastos_em_acoes += custo_usd
            if inv.get("status", "Ativo") != "Vendido":
                total_dolares_em_acoes += custo_usd
            else:
                # Vendas devolvem USD ao saldo
                preco_venda = float(inv.get("preco_venda", 0) or 0)
                total_dolares_recebidos_vendas += preco_venda * qtd if preco_venda > 0 else 0

    # Calcula a cotação média ponderada original das conversões USD (entradas Moeda)
    _total_brl_conversoes = 0.0
    _total_usd_conversoes = 0.0
    for inv in investimentos_dicts:
        if (inv.get("operacao_usd") and 
                (inv.get("tipo", "").lower() == "moeda" or inv.get("nome", "") == "USD")):
            vi = float(inv.get("valor_investido", 0) or 0)
            qtd_usd = float(inv.get("quantidade", 0) or 0)
            _total_brl_conversoes += vi
            _total_usd_conversoes += qtd_usd
    # Taxa média original: quanto custou cada dólar em BRL na conversão
    _cotacao_fallback = precos.get("BRL=X") or precos.get("BRL=X.SA") or 5.0
    if pd.isna(_cotacao_fallback):
        _cotacao_fallback = 5.0
    cotacao_original_media = (_total_brl_conversoes / _total_usd_conversoes) if _total_usd_conversoes > 0 else _cotacao_fallback

    def calcular_valores(row):
        nome = row["nome"]
        is_usd = row.get("operacao_usd", False)
        tipo = row.get("tipo", "").lower()
        status = row.get("status", "Ativo")
        
        # Pega a cotação sem .SA e com .SA como fallback
        cotacao_dolar_atual = precos.get("BRL=X") or precos.get("BRL=X.SA") or 5.0
        if pd.isna(cotacao_dolar_atual):
            cotacao_dolar_atual = 5.0
            
        valor_inv_original = row.get("valor_investido", 0)
        if pd.isna(valor_inv_original): valor_inv_original = 0
        
        qtd = row.get("quantidade", 0)
        if pd.isna(qtd): qtd = 0
        
        preco_venda = row.get("preco_venda", 0)
        
        # Base é sempre o valor investido original
        valor_base = valor_inv_original

        if status == "Vendido":
            # Para ativos já vendidos
            if is_usd:
                valor_atual = qtd * cotacao_dolar_atual
                if row.get("preco_venda"):
                    lucro_usd = row.get("preco_venda") - row.get("preco_compra", 0)
                    lucro_brl = lucro_usd * cotacao_dolar_atual
                    valor_atual = valor_inv_original + lucro_brl
                else:
                    lucro_brl = 0
                    lucro_usd = 0
            else:
                valor_atual = row.get("valor_venda", valor_inv_original)
                lucro_brl = valor_atual - valor_base
                lucro_usd = 0
                
            rendimento = (lucro_brl / valor_base) * 100 if valor_base > 0 else 0
            
        else:
            # Ativos Ativos na Carteira
            if is_usd:
                # Saldo convertido em dólar (tipo Moeda)
                if tipo == "moeda" or nome == "USD":
                    # Saldo líquido = conversões - custos ativos - (custos vendidos - receitas vendas)
                    saldo_total_usd = _total_usd_conversoes - total_dolares_gastos_em_acoes + total_dolares_recebidos_vendas
                    if saldo_total_usd < 0:
                        saldo_total_usd = 0
                    # Distribui o saldo proporcionalmente a cada entrada de Moeda
                    proporcao = (qtd / _total_usd_conversoes) if _total_usd_conversoes > 0 else 0
                    saldo_liquido_usd = saldo_total_usd * proporcao
                    valor_atual = saldo_liquido_usd * cotacao_dolar_atual
                    # Recalcula a base proporcional ao saldo líquido
                    if qtd > 0:
                        valor_base_liquido = valor_base * (saldo_liquido_usd / qtd)
                    else:
                        valor_base_liquido = 0
                    lucro_brl = valor_atual - valor_base_liquido
                    lucro_usd = 0.0
                    # Sobrescreve valor_base para que o rendimento % seja correto
                    valor_base = valor_base_liquido
                else:
                    # Ações/ativos em dólar: valor atual em BRL e base original em BRL
                    preco_ativo = precos.get(nome) or row.get("preco_compra", 0)
                    preco_compra_unit = row.get("preco_compra", 0)
                    lucro_usd = (preco_ativo - preco_compra_unit) * qtd
                    # Valor atual = preço atual em USD × quantidade × câmbio ATUAL
                    valor_atual = preco_ativo * qtd * cotacao_dolar_atual
                    # Base = custo original em USD × cotação ORIGINAL da conversão (o que foi pago em BRL)
                    valor_base = preco_compra_unit * qtd * cotacao_original_media
                    # Lucro em BRL = diferença entre valor atual e custo original (inclui ganho cambial)
                    lucro_brl = valor_atual - valor_base
                    
                rendimento = (lucro_brl / valor_base) * 100 if valor_base > 0 else 0
            else:
                # Ativo Nacional / Cripto BRL
                if "renda fixa" in tipo or (row.get("is_custom") and "renda" in tipo):
                    import datetime
                    data_compra_str = row.get("data_compra", datetime.date.today().strftime("%d/%m/%Y"))
                    taxa = row.get("taxa_anual", 0.10)
                    pct_cdi = row.get("percentual_cdi", 0.0)
                    
                    valor_atual = calcular_rendimento_renda_fixa(data_compra_str, taxa, valor_base, pct_cdi)
                    preco_ativo = valor_atual / qtd if qtd > 0 else 0
                else:
                    preco_ativo = precos.get(nome) or precos.get(f"{nome}.SA") or row.get("preco_compra", 0)
                    valor_atual = qtd * preco_ativo
                    
                lucro_brl = valor_atual - valor_base
                rendimento = (lucro_brl / valor_base) * 100 if valor_base > 0 else 0
                lucro_usd = 0.0

        # Calcula o imposto de renda sobre o lucro
        ir_info = calcular_imposto_renda(row, lucro_brl)
        ir_status = f"{ir_info['status']} ({ir_info['aliquota']}%)" if ir_info['aliquota'] > 0 else ir_info['status']
        ir_devido = ir_info['valor_devido']

        return pd.Series([valor_atual, lucro_brl, rendimento, lucro_usd, ir_status, ir_devido])

    res = df_inv.apply(calcular_valores, axis=1)
    df_inv[["valor_atual", "lucro_prejuizo", "rendimento", "lucro_usd", "ir_status", "ir_devido"]] = res

    # Criar coluna com valor investido convertido para BRL (para ativos USD)
    cotacao_dolar_display = precos.get("BRL=X") or precos.get("BRL=X.SA") or 5.0
    if pd.isna(cotacao_dolar_display):
        cotacao_dolar_display = 5.0

    def _valor_investido_em_brl(row):
        """Retorna o valor investido em BRL. Para ações USD, converte usando a cotação original da conversão."""
        is_usd = row.get("operacao_usd", False)
        tipo = row.get("tipo", "").lower()
        nome = row.get("nome", "")
        vi = row.get("valor_investido", 0)
        if pd.isna(vi):
            vi = 0
        # Saldo em dólar (Moeda): já está em BRL (foi registrado como valor pago em BRL)
        if is_usd and tipo != "moeda" and nome != "USD":
            # Ações em dólar: valor_investido está em USD (qtd × preco_compra_usd)
            # Converte para BRL usando a cotação ORIGINAL da conversão
            return vi * cotacao_original_media
        return vi

    df_inv["valor_investido_brl"] = df_inv.apply(_valor_investido_em_brl, axis=1)

    # Posição e Métricas Gerais (exclui "Saldo convertido em dólar" / tipo Moeda dos investimentos)
    mascara_investimentos = ~((df_inv["tipo"].str.lower() == "moeda") | ((df_inv["nome"] == "USD") & (df_inv["operacao_usd"] == True)))
    df_investimentos = df_inv[mascara_investimentos]
    
    total_investido = df_investimentos["valor_investido_brl"].sum()
    total_atual_inv = df_investimentos["valor_atual"].sum()
    rendimento_medio = ((total_atual_inv / total_investido) - 1) * 100 if total_investido > 0 else 0
    lucro_total = total_atual_inv - total_investido
    
    # Totais gerais (incluindo saldo USD para posição geral)
    total_geral_atual = df_inv["valor_atual"].sum()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Investido", f"R$ {total_investido:,.2f}")
    col2.metric("Posição Atual (Investimentos)", f"R$ {total_atual_inv:,.2f}")
    col3.metric("Rendimento Médio", f"{rendimento_medio:.2f}%")
    col4.metric(
        "Lucro / Prejuízo",
        f"R$ {lucro_total:,.2f}",
        delta=f"{(lucro_total / total_investido * 100):.1f}%" if total_investido > 0 else "0%"
    )
    
    # Exibe saldo em dólar separado se existir
    df_saldo_usd = df_inv[~mascara_investimentos]
    if not df_saldo_usd.empty:
        saldo_usd_atual = df_saldo_usd["valor_atual"].sum()
        saldo_usd_lucro = df_saldo_usd["lucro_prejuizo"].sum()
        st.markdown("---")
        st.subheader("💵 Saldo em Dólar (não conta como investimento)")
        col_usd1, col_usd2, col_usd3 = st.columns(3)
        col_usd1.metric("Saldo Disponível em USD (convertido p/ R$)", f"R$ {saldo_usd_atual:,.2f}")
        col_usd2.metric("Variação Cambial", f"R$ {saldo_usd_lucro:,.2f}")
        col_usd3.metric("Patrimônio Total (Investimentos + Saldo USD)", f"R$ {total_geral_atual:,.2f}")

    # Distribuição da Carteira
    st.markdown("---")
    st.subheader("Distribuição da Carteira")

    # Gráfico de rosca por tipo de ativo
    df_tipo = df_inv.groupby("tipo")["valor_atual"].sum().reset_index()
    fig_tipo = px.pie(
        df_tipo,
        values="valor_atual",
        names="tipo",
        hole=0.45,
        title="Por Tipo de Ativo (Valor Atual em R$)",
        color_discrete_sequence=["#3498db", "#2ecc71", "#e74c3c", "#f39c12", "#9b59b6"]
    )
    fig_tipo.update_layout(margin=dict(t=40, b=10), height=380)
    fig_tipo.update_traces(
        textposition="inside",
        textinfo="percent+label",
        hovertemplate="%{label}: R$ %{value:,.2f}<extra></extra>"
    )
    st.plotly_chart(fig_tipo, use_container_width=True)

    # Distribuição por Plataforma
    st.markdown("---")
    st.subheader("Distribuição por Plataforma/Corretora")

    col_plat1, col_plat2 = st.columns(2)

    with col_plat1:
        df_plat = df_inv.groupby("plataforma")["valor_atual"].sum().reset_index()
        fig_plat = px.pie(
            df_plat,
            values="valor_atual",
            names="plataforma",
            hole=0.45,
            title="Distribuição do Capital (Valor Atual em R$)",
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        fig_plat.update_layout(margin=dict(t=40, b=10), height=380)
        fig_plat.update_traces(
            textposition="inside",
            textinfo="percent+label",
            hovertemplate="%{label}: R$ %{value:,.2f}<extra></extra>"
        )
        st.plotly_chart(fig_plat, use_container_width=True)

    with col_plat2:
        df_plat_bar = df_inv.groupby(["plataforma", "tipo"])["valor_atual"].sum().reset_index()
        fig_plat_bar = px.bar(
            df_plat_bar,
            x="plataforma",
            y="valor_atual",
            color="tipo",
            title="Tipos de Ativos por Plataforma (Valor Atual em R$)",
            barmode="stack",
            color_discrete_sequence=["#3498db", "#2ecc71", "#e74c3c", "#f39c12", "#9b59b6"]
        )
        fig_plat_bar.update_layout(
            xaxis_title="",
            yaxis_title="R$",
            margin=dict(t=40, b=10),
            height=380
        )
        st.plotly_chart(fig_plat_bar, use_container_width=True)

    # Rendimento por Ativo
    st.markdown("---")
    st.subheader("Rendimento por Ativo")

    col_rend1, col_rend2 = st.columns(2)

    with col_rend1:
        # Barras horizontais comparando rendimento de cada ativo
        df_rend = df_inv.sort_values("rendimento")
        cores = ["#e74c3c" if r < 0 else "#2ecc71" for r in df_rend["rendimento"]]

        fig_rend = go.Figure(go.Bar(
            x=df_rend["rendimento"],
            y=df_rend["nome"],
            orientation="h",
            marker_color=cores,
            text=[f"{r:+.2f}%" for r in df_rend["rendimento"]],
            textposition="outside",
            hovertemplate="<b>%{y}</b><br>Rendimento: %{x:.2f}%<extra></extra>"
        ))
        fig_rend.update_layout(
            title="Comparação de Rendimento",
            xaxis_title="Rendimento (%)",
            yaxis_title="",
            margin=dict(t=40, b=10, l=10),
            height=350
        )
        st.plotly_chart(fig_rend, use_container_width=True)

    with col_rend2:
        # Gráfico de barras: valor investido vs valor atual (tudo em BRL)
        df_comp = pd.DataFrame({
            "Ativo": list(df_inv["nome"]) * 2,
            "Tipo": ["Investido"] * len(df_inv) + ["Atual"] * len(df_inv),
            "Valor": list(df_inv["valor_investido_brl"]) + list(df_inv["valor_atual"])
        })

        fig_comp = px.bar(
            df_comp,
            x="Ativo",
            y="Valor",
            color="Tipo",
            barmode="group",
            title="Investido vs Posição Atual (R$)",
            color_discrete_map={"Investido": "#95a5a6", "Atual": "#3498db"}
        )
        fig_comp.update_layout(
            xaxis_title="",
            yaxis_title="R$",
            legend_title_text="",
            margin=dict(t=40, b=10),
            height=350
        )
        st.plotly_chart(fig_comp, use_container_width=True)

    # Lista de Ativos
    st.markdown("---")
    st.subheader("Lista de Ativos e Transações")

    df_exibicao = df_inv.copy()
    
    # Preparando as colunas solicitadas: Compra/Venda, Data Compra, Data Venda, Retorno Calculado, Retorno Real
    if "status" not in df_exibicao.columns:
        df_exibicao["status"] = "Ativo"
    df_exibicao["status"] = df_exibicao["status"].fillna("Ativo")
    df_exibicao["Ação"] = df_exibicao["status"].apply(lambda s: "Venda" if s == "Vendido" else "Compra/Hold")
    df_exibicao["Data Compra"] = df_exibicao.get("data_compra", "-")
    df_exibicao["Data Venda"] = df_exibicao.get("data_venda", "-")
    df_exibicao["Data Venda"] = df_exibicao["Data Venda"].fillna("-")
    
    # Retorno Calculado = Lucro/Prejuízo Bruto
    df_exibicao["Retorno Calculado"] = df_exibicao["lucro_prejuizo"]
    
    # Retorno Real = Lucro - IR Devido - Taxas
    df_exibicao["taxas_brl"] = df_exibicao.get("taxas_brl", 0).fillna(0)
    df_exibicao["ir_devido"] = df_exibicao["ir_devido"].fillna(0)
    df_exibicao["Retorno Real"] = df_exibicao["lucro_prejuizo"] - df_exibicao["ir_devido"] - df_exibicao["taxas_brl"]

    df_tabela = df_exibicao[["nome", "tipo", "Ação", "Data Compra", "Data Venda", "valor_investido_brl", "Retorno Calculado", "Retorno Real", "ir_status"]].copy()
    
    df_tabela.columns = ["Ativo", "Tipo", "Operação", "Data Compra", "Data Venda", "Valor Investido (R$)", "Retorno Bruto (R$)", "Retorno Real (R$)", "Status IR"]

    st.dataframe(
        df_tabela,
        use_container_width=True,
        hide_index=True
    )

    # Inteligência e Predição
    st.markdown("---")
    st.subheader("Inteligência e Predição (Otimização de Carteira)")
    st.markdown("Análise avançada: otimização de risco-retorno, correlação de ativos, projeções e inteligência artificial.")
    
    from src.services.markowitz import otimizar_portfolio
    from src.services.inteligencia import calcular_matriz_correlacao, sugerir_ativos_descorrelacionados, gerar_projecao_crescimento

    tab_opt, tab_corr, tab_pred, tab_ia = st.tabs(["Otimização (Markowitz)", "Análise de Correlação", "Predição de Crescimento", "Análise com IA (Mistral)"])

    ativos_otimizaveis = [
        inv["nome"] for inv in investimentos_dicts 
        if inv["tipo"].lower() in ["ação", "acao", "fii", "etf", "bdr", "criptomoeda"]
    ]

    with tab_opt:
        st.markdown("Encontre a distribuição ideal para maximizar seu retorno ajustado ao risco.")
        with st.expander("Clique para otimizar seus ativos de renda variável", expanded=False):
            if len(ativos_otimizaveis) < 2:
                st.warning("É necessário ter ao menos 2 ativos de Renda Variável (Ações, FIIs, ETFs) para rodar a otimização.")
            else:
                st.write(f"**Ativos que serão avaliados:** {', '.join(ativos_otimizaveis)}")
                
                if st.button("Gerar Alocação Ideal", type="primary"):
                    with st.spinner("Analisando histórico de preços e calculando matriz de covariância..."):
                        try:
                            resultado_markowitz = otimizar_portfolio(ativos_otimizaveis)
                            pesos = resultado_markowitz["pesos"]
                            
                            if not pesos:
                                st.warning("Não foi possível otimizar. Os ativos não possuem dados suficientes.")
                            else:
                                st.success("Otimização concluída com sucesso!")
                                
                                c1, c2 = st.columns(2)
                                
                                with c1:
                                    st.markdown("### Sugestão de Alocação")
                                    df_pesos = pd.DataFrame({
                                        "Ativo": pesos.keys(),
                                        "Alocação": pesos.values()
                                    })
                                    # Filtra alocações irrelevantes (< 1%) para limpar o gráfico
                                    df_pesos = df_pesos[df_pesos["Alocação"] > 0.01] 
                                    
                                    fig_mark = px.pie(
                                        df_pesos,
                                        values="Alocação",
                                        names="Ativo",
                                        hole=0.4,
                                        color_discrete_sequence=px.colors.sequential.Teal
                                    )
                                    fig_mark.update_traces(textinfo="percent+label")
                                    fig_mark.update_layout(margin=dict(t=10, b=10, l=10, r=10))
                                    st.plotly_chart(fig_mark, use_container_width=True)
                                    
                                with c2:
                                    st.markdown("### Expectativas da Carteira Otimizada")
                                    ret_esp = resultado_markowitz["retorno_esperado"] * 100
                                    rsc_esp = resultado_markowitz["risco_esperado"] * 100
                                    sr_esp = resultado_markowitz["sharpe_ratio"]
                                    
                                    st.metric("Retorno Esperado (Anualizado)", f"{ret_esp:.2f}%")
                                    st.metric("Risco / Volatilidade (Anualizada)", f"{rsc_esp:.2f}%")
                                    st.metric("Índice de Sharpe", f"{sr_esp:.2f}")

                                    st.session_state["retorno_esp"] = resultado_markowitz["retorno_esperado"]
                                    st.session_state["risco_esp"] = resultado_markowitz["risco_esperado"]

                                with st.expander("Ver matrizes e fronteira eficiente"):
                                    matriz_cov = resultado_markowitz.get("matriz_covariancia")
                                    matriz_corr = resultado_markowitz.get("matriz_correlacao")
                                    fronteira = resultado_markowitz.get("fronteira_eficiente", [])
                                    if matriz_cov is not None:
                                        st.markdown("**Matriz de Covariância Anualizada**")
                                        st.dataframe(matriz_cov.round(4), use_container_width=True)
                                    if matriz_corr is not None:
                                        st.markdown("**Matriz de Correlação**")
                                        st.dataframe(matriz_corr.round(4), use_container_width=True)
                                    if fronteira:
                                        df_fronteira = pd.DataFrame(fronteira)
                                        fig_front = px.line(
                                            df_fronteira,
                                            x="risco",
                                            y="retorno",
                                            markers=True,
                                            title="Fronteira Eficiente"
                                        )
                                        st.plotly_chart(fig_front, use_container_width=True)

                                st.markdown("---")
                                st.markdown("### Alertas de Rebalanceamento")
                                df_rv = df_inv[df_inv["nome"].isin(ativos_otimizaveis)]
                                total_rv = df_rv["valor_atual"].sum()
                                
                                if total_rv > 0:
                                    alertas = []
                                    for ativo, peso_ideal in pesos.items():
                                        if peso_ideal < 0.01: continue
                                        valor_atual_ativo = df_rv[df_rv["nome"] == ativo]["valor_atual"].sum()
                                        peso_atual = valor_atual_ativo / total_rv
                                        
                                        diferenca = peso_ideal - peso_atual
                                        if abs(diferenca) > 0.05:
                                            acao = "COMPRAR" if diferenca > 0 else "VENDER"
                                            alertas.append(f"**{ativo}**: Alvo {peso_ideal*100:.1f}% | Atual {peso_atual*100:.1f}%. Sugestão: **{acao}**.")
                                            
                                    if alertas:
                                        st.warning("**Alerta de Rebalanceamento:** Sua carteira de renda variável está fora das proporções ideais:")
                                        for alerta in alertas:
                                            st.write(alerta)
                                    else:
                                        st.success("Sua carteira de renda variável está bem balanceada de acordo com a otimização!")
                                else:
                                    st.info("Não há saldo em renda variável para rebalancear.")
                                    
                                    st.info(
                                        "O **Índice de Sharpe** mede a relação risco/retorno. "
                                        "Quanto maior, melhor é o retorno para cada unidade de risco assumida."
                                    )
                        except Exception as e:
                            st.error(f"Erro durante a otimização: {str(e)}")

    with tab_corr:
        st.markdown("Avalie a correlação entre seus ativos para evitar concentração de risco.")
        if len(ativos_otimizaveis) < 2:
            st.warning("É necessário ter ao menos 2 ativos de Renda Variável na carteira para analisar a correlação.")
        else:
            if st.button("Gerar Análise de Correlação", type="primary"):
                with st.spinner("Buscando dados históricos e calculando correlações..."):
                    matriz = calcular_matriz_correlacao(ativos_otimizaveis)
                    if matriz is not None:
                        # Plota o heatmap de correlação
                        fig_corr = px.imshow(
                            matriz,
                            text_auto=".2f",
                            aspect="auto",
                            color_continuous_scale="RdBu_r",
                            title="Matriz de Correlação (1 ano)"
                        )
                        st.plotly_chart(fig_corr, use_container_width=True)
                        
                        st.markdown("### Sugestões de Diversificação")
                        st.markdown("Ativos descorrelacionados com sua carteira atual para garantir estabilidade:")
                        sugestoes = sugerir_ativos_descorrelacionados(ativos_otimizaveis)
                        
                        if sugestoes:
                            df_sug = pd.DataFrame(sugestoes)
                            df_sug.columns = ["Ativo de Diversificação", "Correlação Média", "Justificativa"]
                            
                            st.dataframe(df_sug, use_container_width=True, hide_index=True)
                            st.info("Ativos com correlação próxima de 0 ou negativa são excelentes para proteger a carteira contra volatilidades.")
                        else:
                            st.warning("Não foi possível gerar sugestões neste momento.")
                    else:
                        st.error("Erro ao gerar matriz de correlação.")

    with tab_pred:
        st.markdown("Projeção de crescimento com base nas expectativas estatísticas.")
        
        # Precisamos do retorno esperado e do risco. Se não foi calculado, calculamos uma média simples.
        if "retorno_esp" not in st.session_state or "risco_esp" not in st.session_state:
            st.warning("Para uma projeção mais precisa baseada em sua carteira, rode primeiro a **Otimização de Markowitz** na primeira aba.")
            retorno_base = 0.10 # 10%
            risco_base = 0.15 # 15%
        else:
            retorno_base = st.session_state["retorno_esp"]
            risco_base = st.session_state["risco_esp"]
            
        col_form1, col_form2 = st.columns(2)
        anos_projecao = col_form1.slider("Anos de Projeção", min_value=1, max_value=30, value=5)
        aporte_anual = col_form2.number_input("Aporte Anual Estimado (R$)", min_value=0.0, value=0.0, step=1000.0, format="%.2f")
        
        if st.button("Projetar Crescimento", type="primary"):
            df_proj = gerar_projecao_crescimento(total_atual_inv, retorno_base, risco_base, anos_projecao, aporte_anual)
            
            # Plota as linhas de projeção
            fig_proj = go.Figure()
            
            fig_proj.add_trace(go.Scatter(
                x=df_proj["Ano"], y=df_proj["Cenário Otimista"],
                mode='lines', name='Otimista',
                line=dict(width=1, color='rgba(46, 204, 113, 0.5)'),
                fill=None
            ))
            
            fig_proj.add_trace(go.Scatter(
                x=df_proj["Ano"], y=df_proj["Cenário Pessimista"],
                mode='lines', name='Pessimista',
                line=dict(width=1, color='rgba(231, 76, 60, 0.5)'),
                fill='tonexty', fillcolor='rgba(200, 200, 200, 0.2)'
            ))
            
            fig_proj.add_trace(go.Scatter(
                x=df_proj["Ano"], y=df_proj["Cenário Esperado"],
                mode='lines+markers', name='Esperado',
                line=dict(width=3, color='#3498db')
            ))
            
            fig_proj.update_layout(
                title="Cone de Projeção Estatística do Patrimônio",
                xaxis_title="Anos",
                yaxis_title="Patrimônio Projetado (R$)",
                hovermode="x unified"
            )
            
            st.plotly_chart(fig_proj, use_container_width=True)
            
            st.markdown(
                f"**Resumo:** O modelo estima um retorno anual de **{retorno_base*100:.2f}%** "
                f"com risco/volatilidade de **{risco_base*100:.2f}%**.\n"
                f"O aporte anual considerado foi de **R$ {aporte_anual:,.2f}**."
            )

    with tab_ia:
        st.markdown("Utilize a inteligência artificial para analisar seus dados e obter insights personalizados.")
        openai_api_key = "aVV13EEvqe0n1VpDUpwX4XHFkXf9lPrO"
        if not openai_api_key:
            st.warning("Chave da Mistral AI não configurada.")
        else:
            prompt_user = st.text_area("O que você deseja perguntar à IA sobre o seu portfólio?", placeholder="Ex: Calcule o lucro real considerando inflação e impostos. Avalie minha exposição ao dólar.")
            if st.button("Analisar com IA", type="primary"):
                with st.spinner("Analisando seus investimentos..."):
                    import json
                    from openai import OpenAI
                    try:
                        client = OpenAI(
                            api_key=openai_api_key,
                            base_url="https://api.mistral.ai/v1"
                        )
                        
                        contexto_carteira = df_inv.to_dict(orient="records")
                        
                        prompt_system = (
                            "Você é um consultor financeiro altamente qualificado. "
                            "Analise a carteira de investimentos do usuário, em formato JSON, "
                            "e responda à pergunta dele. Baseie-se nos preços de compra, "
                            "venda, taxas e datas."
                        )
                        
                        response = client.chat.completions.create(
                            model="mistral-large-latest",
                            messages=[
                                {"role": "system", "content": prompt_system},
                                {"role": "user", "content": f"Minha carteira: {json.dumps(contexto_carteira)}\n\nMinha pergunta: {prompt_user}"}
                            ],
                            temperature=0.5
                        )
                        
                        resposta_ia = response.choices[0].message.content
                        st.markdown("### Resposta da Inteligência Artificial")
                        st.write(resposta_ia)
                    except Exception as e:
                        st.error(f"Erro ao comunicar com a Mistral AI: {e}")
