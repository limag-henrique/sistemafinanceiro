import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

st.title("Portfólio de Investimentos")
st.caption("Acompanhe seus ativos e a distribuição da sua carteira")

investimentos = st.session_state.get("investimentos", [])

if not investimentos:
    st.info("Nenhum investimento registrado no momento.")
else:
    investimentos_dicts = [inv.to_dict() if hasattr(inv, 'to_dict') else inv for inv in investimentos]
    df_inv = pd.DataFrame(investimentos_dicts)

    if "plataforma" not in df_inv.columns:
        df_inv["plataforma"] = "Não informada"
    else:
        df_inv["plataforma"] = df_inv["plataforma"].fillna("Não informada")
        df_inv["plataforma"] = df_inv["plataforma"].replace("", "Não informada")

    if "precos_atuais" not in st.session_state:
        with st.spinner("Buscando cotações atualizadas..."):
            from src.services.yfinance_client import buscar_precos_multiplos
            tickers = []
            for inv in investimentos:
                if inv.get("is_custom"):
                    continue
                if inv.get("operacao_usd"):
                    tickers.append("BRL=X")
                    if inv["nome"] != "USD":
                        tickers.append(inv["nome"])
                else:
                    tickers.append(inv["nome"])
            st.session_state.precos_atuais = buscar_precos_multiplos(list(set(tickers)))

    if st.button("Atualizar Cotações Agora", icon="🔄"):
        from src.services.yfinance_client import buscar_precos_multiplos
        tickers = []
        for inv in investimentos:
            if inv.get("is_custom"):
                continue
            if inv.get("operacao_usd"):
                tickers.append("BRL=X")
                if inv["nome"] != "USD":
                    tickers.append(inv["nome"])
            else:
                tickers.append(inv["nome"])
        with st.spinner("Atualizando..."):
            st.session_state.precos_atuais = buscar_precos_multiplos(list(set(tickers)))
        st.rerun()

    precos = st.session_state.precos_atuais

    def calcular_valores(row):
        nome = row["nome"]
        is_usd = row.get("operacao_usd", False)
        
        # Pega a cotação sem .SA e com .SA como fallback
        cotacao_dolar = precos.get("BRL=X") or precos.get("BRL=X.SA") or 5.0
        if pd.isna(cotacao_dolar):
            cotacao_dolar = 5.0
            
        if is_usd:
            # Se a operação é em USD, a 'quantidade' salva é na verdade o saldo em dólares,
            # não a quantidade de cotas. Portanto, calculamos com base apenas na cotação cambial.
            qtd = row.get("quantidade", 0)
            if pd.isna(qtd):
                qtd = 0
            valor_atual = qtd * cotacao_dolar
                
            valor_inv = row.get("valor_investido", 0)
            if pd.isna(valor_inv):
                valor_inv = 0
                
            lucro_brl = valor_atual - valor_inv
            rendimento = (lucro_brl / valor_inv) * 100 if valor_inv > 0 else 0
            
            # Lucro em USD (valor atual em USD menos investimento original em USD)
            preco_compra = row.get("preco_compra", 5.0)
            if pd.isna(preco_compra) or preco_compra == 0:
                preco_compra = 5.0
                
            inv_original_usd = valor_inv / preco_compra
            valor_atual_usd = valor_atual / cotacao_dolar
            lucro_usd = valor_atual_usd - inv_original_usd
            
            return pd.Series([valor_atual, lucro_brl, rendimento, lucro_usd])
            
        else:
            # Ativo Nacional / Cripto
            valor_inv = row.get("valor_investido", 0)
            if pd.isna(valor_inv):
                valor_inv = 0
                
            if "quantidade" in row and pd.notna(row["quantidade"]) and "preco_compra" in row and pd.notna(row["preco_compra"]):
                if row.get("is_custom"):
                    preco_ativo = row["preco_compra"]
                else:
                    preco_ativo = precos.get(nome) or precos.get(f"{nome}.SA")
                    if pd.isna(preco_ativo) or preco_ativo is None:
                        preco_ativo = row["preco_compra"]
                    
                valor_atual = row["quantidade"] * preco_ativo
                lucro_brl = valor_atual - valor_inv
                rendimento = (lucro_brl / valor_inv) * 100 if valor_inv > 0 else 0
            else:
                # Mock data antigo que não possui 'quantidade' ou 'preco_compra'
                rend = row.get("rendimento", 0)
                if pd.isna(rend):
                    rend = 0
                valor_atual = valor_inv * (1 + rend / 100)
                lucro_brl = valor_atual - valor_inv
                rendimento = rend
                
            return pd.Series([valor_atual, lucro_brl, rendimento, 0.0])

    res = df_inv.apply(calcular_valores, axis=1)
    df_inv[["valor_atual", "lucro_prejuizo", "rendimento", "lucro_usd"]] = res

    # Posição e Métricas Gerais
    total_investido = df_inv["valor_investido"].sum()
    total_atual = df_inv["valor_atual"].sum()
    rendimento_medio = ((total_atual / total_investido) - 1) * 100 if total_investido > 0 else 0
    lucro_total = total_atual - total_investido

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Investido", f"R$ {total_investido:,.2f}")
    col2.metric("Posição Atual", f"R$ {total_atual:,.2f}")
    col3.metric("Rendimento Médio", f"{rendimento_medio:.2f}%")
    col4.metric(
        "Lucro / Prejuízo",
        f"R$ {lucro_total:,.2f}",
        delta=f"{(lucro_total / total_investido * 100):.1f}%" if total_investido > 0 else "0%"
    )

    # Distribuição da Carteira
    st.markdown("---")
    st.subheader("Distribuição da Carteira")

    # Gráfico de rosca por tipo de ativo
    df_tipo = df_inv.groupby("tipo")["valor_investido"].sum().reset_index()
    fig_tipo = px.pie(
        df_tipo,
        values="valor_investido",
        names="tipo",
        hole=0.45,
        title="Por Tipo de Ativo",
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
        df_plat = df_inv.groupby("plataforma")["valor_investido"].sum().reset_index()
        fig_plat = px.pie(
            df_plat,
            values="valor_investido",
            names="plataforma",
            hole=0.45,
            title="Distribuição do Capital",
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
        df_plat_bar = df_inv.groupby(["plataforma", "tipo"])["valor_investido"].sum().reset_index()
        fig_plat_bar = px.bar(
            df_plat_bar,
            x="plataforma",
            y="valor_investido",
            color="tipo",
            title="Tipos de Ativos por Plataforma",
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
        # Gráfico de barras: valor investido vs valor atual
        df_comp = pd.DataFrame({
            "Ativo": list(df_inv["nome"]) * 2,
            "Tipo": ["Investido"] * len(df_inv) + ["Atual"] * len(df_inv),
            "Valor": list(df_inv["valor_investido"]) + list(df_inv["valor_atual"])
        })

        fig_comp = px.bar(
            df_comp,
            x="Ativo",
            y="Valor",
            color="Tipo",
            barmode="group",
            title="Investido vs Posição Atual",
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

    df_exibicao = df_inv[["nome", "tipo", "plataforma", "valor_investido", "valor_atual", "lucro_prejuizo", "rendimento", "lucro_usd", "data_compra"]].copy()
    
    # Formatação especial para exibição
    df_exibicao["lucro_usd"] = df_exibicao["lucro_usd"].apply(lambda x: f"US$ {x:,.2f}" if x != 0 else "-")
    
    df_exibicao.columns = ["Ativo", "Tipo", "Plataforma", "Investido (R$)", "Atual (R$)", "Lucro/Prejuízo (R$)", "Rendimento (%)", "Lucro USD", "Data da Compra"]

    st.dataframe(
        df_exibicao,
        use_container_width=True,
        hide_index=True
    )

    # Inteligência e Predição
    st.markdown("---")
    st.subheader("Inteligência e Predição (Otimização de Carteira)")
    st.markdown("Análise avançada: otimização de risco-retorno, correlação de ativos e projeções estatísticas.")
    
    from src.services.markowitz import otimizar_portfolio
    from src.services.inteligencia import calcular_matriz_correlacao, sugerir_ativos_descorrelacionados, gerar_projecao_crescimento

    tab_opt, tab_corr, tab_pred = st.tabs(["Otimização (Markowitz)", "Análise de Correlação", "Predição de Crescimento"])

    ativos_otimizaveis = [
        inv["nome"] for inv in investimentos 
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
                                        st.warning("⚠️ **Alerta de Rebalanceamento:** Sua carteira de renda variável está fora das proporções ideais:")
                                        for alerta in alertas:
                                            st.write(alerta)
                                    else:
                                        st.success("✅ Sua carteira de renda variável está bem balanceada de acordo com a otimização!")
                                else:
                                    st.info("Não há saldo em renda variável para rebalancear.")
                                    
                                    st.info(
                                        "O **Índice de Sharpe** mede a relação risco/retorno. "
                                        "Quanto maior, melhor é o retorno para cada unidade de risco assumida."
                                    )
                                    # Salva no session state para usar na predição
                                    st.session_state["retorno_esp"] = resultado_markowitz["retorno_esperado"]
                                    st.session_state["risco_esp"] = resultado_markowitz["risco_esperado"]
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
                            df_sug.columns = ["Ativo de Diversificação", "Correlação Média"]
                            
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
        aporte_anual = col_form2.number_input("Aporte Anual Estimado (R$)", min_value=0.0, value=0.0, step=1000.0)
        
        if st.button("Projetar Crescimento", type="primary"):
            df_proj = gerar_projecao_crescimento(total_atual, retorno_base, risco_base, anos_projecao, aporte_anual)
            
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
