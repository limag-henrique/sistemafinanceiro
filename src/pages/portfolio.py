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
    df_inv = pd.DataFrame(investimentos)

    # Calcula o valor atual estimado de cada ativo
    df_inv["valor_atual"] = df_inv.apply(
        lambda row: round(row["valor_investido"] * (1 + row["rendimento"] / 100), 2), axis=1
    )
    df_inv["lucro_prejuizo"] = df_inv["valor_atual"] - df_inv["valor_investido"]

    # Posição e Métricas Gerais
    total_investido = df_inv["valor_investido"].sum()
    total_atual = df_inv["valor_atual"].sum()
    rendimento_medio = df_inv["rendimento"].mean()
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

    col_graf1, col_graf2 = st.columns(2)

    with col_graf1:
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

    with col_graf2:
        # Treemap mostra o peso visual de cada ativo na carteira
        fig_treemap = px.treemap(
            df_inv,
            path=["tipo", "nome"],
            values="valor_investido",
            title="Mapa da Carteira (proporção por ativo)",
            color="rendimento",
            color_continuous_scale=["#e74c3c", "#f39c12", "#2ecc71"],
            color_continuous_midpoint=0
        )
        fig_treemap.update_layout(
            margin=dict(t=40, b=10),
            height=380,
            coloraxis_colorbar=dict(title="Rend. (%)")
        )
        fig_treemap.update_traces(
            hovertemplate="<b>%{label}</b><br>Investido: R$ %{value:,.2f}<br>Rendimento: %{color:.2f}%<extra></extra>"
        )
        st.plotly_chart(fig_treemap, use_container_width=True)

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
    st.subheader("Lista de Ativos")

    df_exibicao = df_inv[["nome", "tipo", "valor_investido", "valor_atual", "lucro_prejuizo", "rendimento", "data_compra"]].copy()
    df_exibicao.columns = ["Ativo", "Tipo", "Investido (R$)", "Atual (R$)", "Lucro/Prejuízo (R$)", "Rendimento (%)", "Data da Compra"]

    st.dataframe(
        df_exibicao,
        use_container_width=True,
        hide_index=True
    )

    # Inteligência: Otimização de Markowitz
    st.markdown("---")
    st.subheader("🤖 Inteligência: Otimização de Carteira (Markowitz)")
    st.markdown("Encontre a distribuição ideal para maximizar seu retorno ajustado ao risco.")
    
    from src.services.markowitz import otimizar_portfolio

    with st.expander("Clique para otimizar seus ativos de renda variável"):
        # Filtra os ativos para focar em renda variável
        ativos_otimizaveis = [
            inv["nome"] for inv in investimentos 
            if inv["tipo"].lower() in ["ação", "acao", "fii", "etf", "bdr"]
        ]
        
        if len(ativos_otimizaveis) < 2:
            st.warning("É necessário ter ao menos 2 ativos de Renda Variável (Ações, FIIs, ETFs) para rodar a otimização.")
        else:
            st.write(f"**Ativos que serão avaliados:** {', '.join(ativos_otimizaveis)}")
            
            if st.button("Gerar Alocação Inteligente", type="primary"):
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
                                
                                st.info(
                                    "O **Índice de Sharpe** mede a relação risco/retorno. "
                                    "Quanto maior, melhor é o retorno para cada unidade de risco assumida."
                                )
                    except Exception as e:
                        st.error(f"Erro durante a otimização: {str(e)}")
