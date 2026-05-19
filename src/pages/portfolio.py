import streamlit as st
import pandas as pd
import plotly.express as px

st.title("Portfólio de Investimentos")
st.caption("Acompanhe seus ativos e a distribuição da sua carteira")

investimentos = st.session_state.get("investimentos", [])

if not investimentos:
    st.info("Nenhum investimento registrado no momento.")
else:
    df_inv = pd.DataFrame(investimentos)

    # Posição e Métricas Gerais
    total_investido = sum(i["valor_investido"] for i in investimentos)
    rendimento_medio = sum(i["rendimento"] for i in investimentos) / len(investimentos)
    
    col1, col2, col3 = st.columns(3)
    col1.metric("Posição Total", f"R$ {total_investido:,.2f}")
    col2.metric("Rendimento Médio", f"{rendimento_medio:.2f}%")
    col3.metric("Ativos na Carteira", f"{len(investimentos)}")

    st.markdown("---")

    # Gráficos de Distribuição
    st.subheader("Distribuição da Carteira")

    col_graf1, col_graf2 = st.columns(2)

    with col_graf1:
        # Agrupa por tipo
        df_tipo = df_inv.groupby("tipo")["valor_investido"].sum().reset_index()
        fig_tipo = px.pie(
            df_tipo, 
            values="valor_investido", 
            names="tipo", 
            hole=0.4,
            title="Por Tipo de Ativo",
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        fig_tipo.update_layout(margin=dict(t=30, b=10))
        st.plotly_chart(fig_tipo, use_container_width=True)

    with col_graf2:
        # Gráfico de barras com valor investido por ativo
        fig_ativo = px.bar(
            df_inv, 
            x="nome", 
            y="valor_investido", 
            color="tipo",
            title="Valor por Ativo",
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        fig_ativo.update_layout(
            xaxis_title="",
            yaxis_title="R$",
            margin=dict(t=30, b=10)
        )
        st.plotly_chart(fig_ativo, use_container_width=True)

    st.markdown("---")

    # Lista de Ativos
    st.subheader("Lista de Ativos")

    df_exibicao = df_inv.copy()
    df_exibicao.columns = ["Ativo", "Tipo", "Valor Investido (R$)", "Rendimento (%)", "Data da Compra"]

    st.dataframe(
        df_exibicao,
        use_container_width=True,
        hide_index=True
    )
