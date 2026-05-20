import streamlit as st
import plotly.express as px
import pandas as pd

st.title("Visão Geral")
st.caption("Resumo financeiro do mês atual")

# --- Função pra filtrar por mês ---
def filtrar_por_mes(lista, mes, ano):
    """Pega só os itens de um mês e ano específicos."""
    resultado = []
    for item in lista:
        partes = item["data"].split("/")
        if int(partes[1]) == mes and int(partes[2]) == ano:
            resultado.append(item)
    return resultado


# Mês atual e anterior pra comparar
MES_ATUAL = 5
ANO_ATUAL = 2026
MES_ANTERIOR = 4

receitas_mes = filtrar_por_mes(st.session_state.receitas, MES_ATUAL, ANO_ATUAL)
despesas_mes = filtrar_por_mes(st.session_state.despesas, MES_ATUAL, ANO_ATUAL)
receitas_ant = filtrar_por_mes(st.session_state.receitas, MES_ANTERIOR, ANO_ATUAL)
despesas_ant = filtrar_por_mes(st.session_state.despesas, MES_ANTERIOR, ANO_ATUAL)

total_receitas = sum(r["valor"] for r in receitas_mes)
total_despesas = sum(d["valor"] for d in despesas_mes)
saldo = total_receitas - total_despesas
saldo_aporte = max(saldo * 0.8, 0)  # 80% do saldo, guarda 20% de reserva

total_receitas_ant = sum(r["valor"] for r in receitas_ant)
total_despesas_ant = sum(d["valor"] for d in despesas_ant)

# LINHA 1 - Números principais
st.markdown("---")
col1, col2, col3, col4 = st.columns(4)

col1.metric(
    label="Saldo do Mês",
    value=f"R$ {saldo:,.2f}",
    delta=f"R$ {saldo - (total_receitas_ant - total_despesas_ant):,.2f}"
)
col2.metric(
    label="Receitas",
    value=f"R$ {total_receitas:,.2f}",
    delta=f"R$ {total_receitas - total_receitas_ant:,.2f}"
)
col3.metric(
    label="Despesas",
    value=f"R$ {total_despesas:,.2f}",
    delta=f"R$ {total_despesas - total_despesas_ant:,.2f}",
    delta_color="inverse"
)
col4.metric(
    label="Disponível p/ Aporte",
    value=f"R$ {saldo_aporte:,.2f}",
    help="Saldo menos 20% de reserva de segurança"
)

# LINHA 2 - Gráficos
st.markdown("---")
col_graf1, col_graf2 = st.columns(2)

# Gráfico de barras: quanto entrou e quanto saiu
with col_graf1:
    st.subheader("Receitas vs Despesas")

    dados_barras = pd.DataFrame([
        {"Mês": "Abril", "Tipo": "Receitas", "Valor": total_receitas_ant},
        {"Mês": "Abril", "Tipo": "Despesas", "Valor": total_despesas_ant},
        {"Mês": "Maio", "Tipo": "Receitas", "Valor": total_receitas},
        {"Mês": "Maio", "Tipo": "Despesas", "Valor": total_despesas},
    ])

    fig_barras = px.bar(
        dados_barras,
        x="Mês",
        y="Valor",
        color="Tipo",
        barmode="group",
        color_discrete_map={"Receitas": "#2ecc71", "Despesas": "#e74c3c"}
    )
    fig_barras.update_layout(
        yaxis_title="R$",
        legend_title_text="",
        margin=dict(t=10, b=10),
        height=350
    )
    st.plotly_chart(fig_barras, width="stretch")

# Gráfico de rosca: onde o dinheiro foi gasto
with col_graf2:
    st.subheader("Despesas por Categoria")

    gastos_por_cat = {}
    for d in despesas_mes:
        cat = d["categoria"]
        gastos_por_cat[cat] = gastos_por_cat.get(cat, 0) + d["valor"]

    df_cat = pd.DataFrame([
        {"Categoria": cat, "Valor": val}
        for cat, val in gastos_por_cat.items()
    ])

    fig_rosca = px.pie(
        df_cat,
        values="Valor",
        names="Categoria",
        hole=0.4,
        color_discrete_sequence=px.colors.qualitative.Set2
    )
    fig_rosca.update_layout(
        margin=dict(t=10, b=10),
        height=350
    )
    st.plotly_chart(fig_rosca, width="stretch")

# LINHA 3 - Evolução do Fluxo de Caixa
st.markdown("---")
st.subheader("Evolução do Fluxo de Caixa")

# Monta uma lista de todas as movimentações com sinal
movimentacoes = []
for r in st.session_state.receitas:
    movimentacoes.append({"data": r["data"], "valor": r["valor"], "tipo": "Receita", "descricao": r["descricao"]})
for d in st.session_state.despesas:
    movimentacoes.append({"data": d["data"], "valor": -d["valor"], "tipo": "Despesa", "descricao": d["descricao"]})

if movimentacoes:
    df_fluxo = pd.DataFrame(movimentacoes)
    # Converte as datas pra datetime pra poder ordenar
    df_fluxo["data_dt"] = pd.to_datetime(df_fluxo["data"], format="%d/%m/%Y")
    df_fluxo = df_fluxo.sort_values("data_dt")

    # Calcula o saldo acumulado
    df_fluxo["saldo_acumulado"] = df_fluxo["valor"].cumsum()

    col_fluxo1, col_fluxo2 = st.columns(2)

    with col_fluxo1:
        # Gráfico de linha com área - evolução do saldo
        fig_fluxo = px.area(
            df_fluxo,
            x="data_dt",
            y="saldo_acumulado",
            title="Saldo Acumulado ao Longo do Tempo",
            labels={"data_dt": "Data", "saldo_acumulado": "Saldo (R$)"},
            color_discrete_sequence=["#3498db"]
        )
        fig_fluxo.update_layout(
            xaxis_title="",
            yaxis_title="R$",
            margin=dict(t=40, b=10),
            height=350,
            hovermode="x unified"
        )
        fig_fluxo.update_traces(
            fill="tozeroy",
            line=dict(width=2.5),
            hovertemplate="R$ %{y:,.2f}<extra></extra>"
        )
        st.plotly_chart(fig_fluxo, use_container_width=True)

    with col_fluxo2:
        # Gráfico de barras - movimentações diárias
        df_diario = df_fluxo.copy()
        df_diario["cor"] = df_diario["valor"].apply(lambda v: "Entrada" if v > 0 else "Saída")
        df_diario["valor_abs"] = df_diario["valor"].abs()

        fig_diario = px.bar(
            df_diario,
            x="data_dt",
            y="valor_abs",
            color="cor",
            title="Movimentações por Dia",
            labels={"data_dt": "Data", "valor_abs": "Valor (R$)", "cor": ""},
            color_discrete_map={"Entrada": "#2ecc71", "Saída": "#e74c3c"}
        )
        fig_diario.update_layout(
            xaxis_title="",
            yaxis_title="R$",
            margin=dict(t=40, b=10),
            height=350,
            hovermode="x unified"
        )
        st.plotly_chart(fig_diario, use_container_width=True)
else:
    st.info("Nenhuma movimentação registrada pra gerar o gráfico.")

# LINHA 4 - Indicadores e Metas
st.markdown("---")
col_ind, col_metas = st.columns(2)

with col_ind:
    st.subheader("Indicadores")

    # Quanto do que ganhou conseguiu guardar
    if total_receitas > 0:
        taxa_poupanca = (saldo / total_receitas) * 100
    else:
        taxa_poupanca = 0

    st.metric("Taxa de Poupança", f"{taxa_poupanca:.1f}%")

    # Maior gasto do mês
    if despesas_mes:
        maior = max(despesas_mes, key=lambda d: d["valor"])
        st.metric("Maior Despesa", f"R$ {maior['valor']:,.2f}", delta=maior["descricao"])

    # Categoria que mais pesou
    if gastos_por_cat:
        cat_mais_cara = max(gastos_por_cat, key=gastos_por_cat.get)
        st.metric("Categoria Mais Cara", cat_mais_cara.capitalize(), delta=f"R$ {gastos_por_cat[cat_mais_cara]:,.2f}")

with col_metas:
    st.subheader("Metas (Cofrinhos)")

    for meta in st.session_state.metas:
        progresso = meta["montante_atual"] / meta["valor_alvo"]
        st.text(f"{meta['nome']}")
        st.progress(min(progresso, 1.0), text=f"R$ {meta['montante_atual']:,.2f} / R$ {meta['valor_alvo']:,.2f} ({progresso*100:.0f}%)")

# LINHA 5 - Sugestão de Investimentos
st.markdown("---")
st.subheader("Você deve investir em")
st.info("Seção em construção")

col_sug1, col_sug2, col_sug3 = st.columns(3)

with col_sug1:
    st.metric("Renda Fixa", "--")
    st.caption("Tesouro Selic, CDB, LCI/LCA")

with col_sug2:
    st.metric("Fundos Imobiliários", "--")
    st.caption("FIIs com dividendos mensais")

with col_sug3:
    st.metric("Ações", "--")
    st.caption("Ações da B3 e ETFs")
