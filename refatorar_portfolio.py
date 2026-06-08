import sys

with open('src/pages/portfolio.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Profit calculation
old_calc = """        # Base é sempre o valor investido original
        valor_base = valor_inv_original"""
new_calc = """        # Base é sempre o valor investido original
        if is_usd:
            valor_base = row.get("valor_pago", valor_inv_original)
            if pd.isna(valor_base) or valor_base == 0:
                valor_base = valor_inv_original
        else:
            valor_base = row.get("preco_compra", 0) * qtd"""
content = content.replace(old_calc, new_calc)

# 2. Swap order of "Lista" and "Distribuição"
dist_str = """    # Distribuição da Carteira e Plataformas
    st.markdown("---")
    st.subheader("Distribuição do Capital e Ativos")



    # 2. Distribuição da Carteira e Gráfico de Ativos por Plataforma Lado a Lado
    col_dist1, col_dist2 = st.columns(2)
    
    with col_dist1:
        # Gráfico de rosca por tipo de ativo
        df_tipo = df_investimentos.groupby("tipo")["valor_atual"].sum().reset_index()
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
        st.plotly_chart(fig_tipo, width="stretch")

    with col_dist2:
        # Gráfico de barras: Tipos de Ativos por Plataforma
        df_plat_bar = df_investimentos.groupby(["plataforma", "tipo"])["valor_atual"].sum().reset_index()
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
        st.plotly_chart(fig_plat_bar, width="stretch")"""

lista_str = """    # Lista de Ativos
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
    if "taxas_brl" not in df_exibicao.columns:
        df_exibicao["taxas_brl"] = 0
    df_exibicao["taxas_brl"] = df_exibicao["taxas_brl"].fillna(0)
    df_exibicao["ir_devido"] = df_exibicao["ir_devido"].fillna(0)
    df_exibicao["Retorno Real"] = df_exibicao["lucro_prejuizo"] - df_exibicao["ir_devido"] - df_exibicao["taxas_brl"]

    df_tabela = df_exibicao[["nome", "tipo", "Ação", "quantidade", "Data Compra", "Data Venda", "valor_investido_brl", "Retorno Calculado", "Retorno Real", "lucro_usd", "ir_status"]].copy()
    
    df_tabela.columns = ["Ativo", "Tipo", "Operação", "Quantidade", "Data Compra", "Data Venda", "Valor Investido (R$)", "Retorno Bruto (R$)", "Retorno Real (R$)", "Retorno (US$)", "Status IR"]

    st.dataframe(
        df_tabela,
        width="stretch",
        hide_index=True
    )"""

new_lista_str = """    # Lista de Ativos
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
    if "taxas_brl" not in df_exibicao.columns:
        df_exibicao["taxas_brl"] = 0
    df_exibicao["taxas_brl"] = df_exibicao["taxas_brl"].fillna(0)
    df_exibicao["ir_devido"] = df_exibicao["ir_devido"].fillna(0)
    df_exibicao["Retorno Real"] = df_exibicao["lucro_prejuizo"] - df_exibicao["ir_devido"] - df_exibicao["taxas_brl"]

    df_tabela = df_exibicao[["nome", "tipo", "Ação", "quantidade", "Data Compra", "Data Venda", "valor_investido_brl", "Retorno Calculado", "Retorno Real", "lucro_usd", "ir_status"]].copy()
    
    df_tabela.columns = ["Ativo", "Tipo", "Operação", "Quantidade", "Data Compra", "Data Venda", "Valor Investido (R$)", "Retorno Bruto (R$)", "Retorno Real (R$)", "Retorno (US$)", "Status IR"]

    event = st.dataframe(
        df_tabela,
        width="stretch",
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row"
    )
    if event.selection.rows:
        st.session_state["expander_aberto_inv"] = df_tabela.iloc[event.selection.rows[0]]["Ativo"]
        st.switch_page("pages/investimentos.py")
"""

# Reconstruct order
content = content.replace(dist_str, "[[[DIST_PLACEHOLDER]]]")
content = content.replace(lista_str, "[[[LISTA_PLACEHOLDER]]]")

content = content.replace("[[[DIST_PLACEHOLDER]]]", new_lista_str)
content = content.replace("[[[LISTA_PLACEHOLDER]]]", dist_str)


with open('src/pages/portfolio.py', 'w', encoding='utf-8') as f:
    f.write(content)
