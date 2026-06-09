"""@file src/pages/menu.py
Painel principal com métricas, gráficos e visão consolidada do fluxo de caixa.
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime
from src.services.validadores import normalizar_data

st.title("Principal")

# --- Função pra filtrar por mês ---
def filtrar_por_mes(lista, mes, ano):
    """Pega só os itens de um mês e ano específicos, aceitando DD/MM/AAAA ou AAAA-MM-DD."""
    resultado = []
    for item in lista:
        try:
            data_dt = datetime.strptime(normalizar_data(item.get("data", "")), "%Y-%m-%d")
            if data_dt.month == mes and data_dt.year == ano:
                resultado.append(item)
            elif item.get("repetir", False):
                repeticoes = int(item.get("repeticoes", 1))
                for i in range(1, repeticoes + 1):
                    mes_alvo = data_dt.month + i
                    ano_alvo = data_dt.year
                    while mes_alvo > 12:
                        mes_alvo -= 12
                        ano_alvo += 1
                    if mes_alvo == mes and ano_alvo == ano:
                        resultado.append(item)
                        break
        except (ValueError, TypeError, KeyError):
            continue
    return resultado

# Mês atual e anterior pra comparar
HOJE = datetime.now()
MES_ATUAL = HOJE.month
ANO_ATUAL = HOJE.year
MES_ANTERIOR = 12 if MES_ATUAL == 1 else MES_ATUAL - 1
ANO_ANTERIOR = ANO_ATUAL - 1 if MES_ATUAL == 1 else ANO_ATUAL

receitas_mes = filtrar_por_mes(st.session_state.receitas, MES_ATUAL, ANO_ATUAL)
despesas_mes = filtrar_por_mes(st.session_state.despesas, MES_ATUAL, ANO_ATUAL)
receitas_ant = filtrar_por_mes(st.session_state.receitas, MES_ANTERIOR, ANO_ANTERIOR)
despesas_ant = filtrar_por_mes(st.session_state.despesas, MES_ANTERIOR, ANO_ANTERIOR)

total_receitas = sum(r["valor"] for r in receitas_mes)
total_despesas = sum(d["valor"] for d in despesas_mes)
saldo = total_receitas - total_despesas
saldo_aporte = max(saldo * 0.20, 0)  # 20% do saldo positivo como sugestão conservadora de aporte

total_receitas_ant = sum(r["valor"] for r in receitas_ant)
total_despesas_ant = sum(d["valor"] for d in despesas_ant)

# LINHA 1 - Números principais
col1, col2, col3, col4 = st.columns(4)

delta_saldo = saldo - (total_receitas_ant - total_despesas_ant)
delta_rec = total_receitas - total_receitas_ant
delta_desp = total_despesas - total_despesas_ant

col1.metric(
    label="Saldo do Mês",
    value=f"R$ {saldo:,.2f}",
    delta=f"-R$ {abs(delta_saldo):,.2f}" if delta_saldo < 0 else f"R$ {delta_saldo:,.2f}"
)
col2.metric(
    label="Receitas",
    value=f"R$ {total_receitas:,.2f}",
    delta=f"-R$ {abs(delta_rec):,.2f}" if delta_rec < 0 else f"R$ {delta_rec:,.2f}"
)
col3.metric(
    label="Despesas",
    value=f"R$ {total_despesas:,.2f}",
    delta=f"-R$ {abs(delta_desp):,.2f}" if delta_desp < 0 else f"R$ {delta_desp:,.2f}",
    delta_color="normal"
)
col4.metric(
    label="Disponível p/ Aporte",
    value=f"R$ {saldo_aporte:,.2f}",
    help="Sugestão conservadora: 20% do saldo positivo"
)

# LINHA 2 - Gráficos
st.markdown("---")
col_graf1, col_graf2, col_graf3 = st.columns(3)

# Gráfico de barras: quanto entrou e quanto saiu
with col_graf1:
    st.subheader("Receitas vs Despesas")

    dados_barras = pd.DataFrame([
        {"Mês": f"{MES_ANTERIOR:02d}/{ANO_ANTERIOR}", "Tipo": "Receitas", "Valor": total_receitas_ant},
        {"Mês": f"{MES_ANTERIOR:02d}/{ANO_ANTERIOR}", "Tipo": "Despesas", "Valor": total_despesas_ant},
        {"Mês": f"{MES_ATUAL:02d}/{ANO_ATUAL}", "Tipo": "Receitas", "Valor": total_receitas},
        {"Mês": f"{MES_ATUAL:02d}/{ANO_ATUAL}", "Tipo": "Despesas", "Valor": total_despesas},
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
        cat = d.get("categoria", "Outros")
        gastos_por_cat[cat] = gastos_por_cat.get(cat, 0) + d["valor"]

    df_cat_despesas = pd.DataFrame([
        {"Categoria": cat, "Valor": val}
        for cat, val in gastos_por_cat.items()
    ])

    if not df_cat_despesas.empty:
        fig_rosca_desp = px.pie(
            df_cat_despesas,
            values="Valor",
            names="Categoria",
            hole=0.4,
            color_discrete_sequence=px.colors.qualitative.Set2
        )
        fig_rosca_desp.update_layout(
            margin=dict(t=10, b=10),
            height=350
        )
        st.plotly_chart(fig_rosca_desp, width="stretch")
    else:
        st.success("Nenhuma despesa para exibir.")

with col_graf3:
    st.subheader("Receitas por Categoria")
    
    receitas_por_cat = {}
    for r in receitas_mes:
        # Tenta pegar categoria, ou assume pela descricao
        cat = r.get("categoria", "Não categorizada")
        if cat == "Não categorizada" and "Depósito" in r.get("descricao", ""):
            cat = "Depósito"
            
        receitas_por_cat[cat] = receitas_por_cat.get(cat, 0) + r["valor"]

    df_cat_receitas = pd.DataFrame([
        {"Categoria": cat, "Valor": val}
        for cat, val in receitas_por_cat.items()
    ])

    if not df_cat_receitas.empty:
        fig_rosca_rec = px.pie(
            df_cat_receitas,
            values="Valor",
            names="Categoria",
            hole=0.4,
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        fig_rosca_rec.update_layout(
            margin=dict(t=10, b=10),
            height=350
        )
        st.plotly_chart(fig_rosca_rec, width="stretch")
    else:
        st.success("Nenhuma receita para exibir.")

# LINHA 3 - Evolução do Fluxo de Caixa
st.markdown("---")
st.subheader("Evolução do Fluxo de Caixa")

# Monta uma lista de todas as movimentações com sinal
movimentacoes = []
for r in st.session_state.receitas:
    movimentacoes.append({"data": r["data"], "valor": r["valor"], "tipo": "Receita", "descricao": r["descricao"]})
    if r.get("repetir", False):
        try:
            d_dt = datetime.strptime(normalizar_data(r.get("data", "")), "%Y-%m-%d")
            repeticoes = int(r.get("repeticoes", 1))
            for i in range(1, repeticoes + 1):
                m = d_dt.month + i
                y = d_dt.year
                while m > 12:
                    m -= 12
                    y += 1
                nova_data = f"{d_dt.day:02d}/{m:02d}/{y}"
                movimentacoes.append({"data": nova_data, "valor": r["valor"], "tipo": "Receita", "descricao": f"{r['descricao']} (Repetição {i}/{repeticoes})"})
        except (ValueError, TypeError, KeyError):
            pass

for d in st.session_state.despesas:
    movimentacoes.append({"data": d["data"], "valor": -d["valor"], "tipo": "Despesa", "descricao": d["descricao"]})
    if d.get("repetir", False):
        try:
            d_dt = datetime.strptime(normalizar_data(d.get("data", "")), "%Y-%m-%d")
            repeticoes = int(d.get("repeticoes", 1))
            for i in range(1, repeticoes + 1):
                m = d_dt.month + i
                y = d_dt.year
                while m > 12:
                    m -= 12
                    y += 1
                nova_data = f"{d_dt.day:02d}/{m:02d}/{y}"
                movimentacoes.append({"data": nova_data, "valor": -d["valor"], "tipo": "Despesa", "descricao": f"{d['descricao']} (Repetição {i}/{repeticoes})"})
        except (ValueError, TypeError, KeyError):
            pass

if movimentacoes:
    df_fluxo = pd.DataFrame(movimentacoes)
    # Tenta converter as datas de forma robusta
    try:
        df_fluxo["data_dt"] = pd.to_datetime(df_fluxo["data"], format="%d/%m/%Y")
    except ValueError:
        # Fallback if dates are in another format like YYYY-MM-DD
        df_fluxo["data_dt"] = pd.to_datetime(df_fluxo["data"], errors="coerce")
        
    df_fluxo = df_fluxo.dropna(subset=["data_dt"]).sort_values("data_dt")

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
        fig_fluxo.update_xaxes(tickformat="%d/%m/%Y", hoverformat="%d/%m/%Y")
        fig_fluxo.update_traces(
            fill="tozeroy",
            line=dict(width=2.5),
            hovertemplate="R$ %{y:,.2f}<extra></extra>"
        )
        st.plotly_chart(fig_fluxo, width="stretch")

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
        fig_diario.update_xaxes(tickformat="%d/%m/%Y", hoverformat="%d/%m/%Y")
        st.plotly_chart(fig_diario, width="stretch")
else:
    st.success("Nenhuma movimentação registrada pra gerar o gráfico.")

# LINHA 4 - Indicadores e Metas
st.markdown("---")
col_ind, col_metas = st.columns(2)

with col_ind:
    st.subheader("Indicadores")

    if total_receitas > 0:
        taxa_poupanca = (saldo / total_receitas) * 100
    else:
        taxa_poupanca = 0

    st.metric("Taxa de Poupança", f"{taxa_poupanca:.1f}%")

    if despesas_mes:
        maior = max(despesas_mes, key=lambda d: d["valor"])
        st.metric("Maior Despesa", f"R$ {maior['valor']:,.2f}", delta=maior["descricao"])

    if gastos_por_cat:
        cat_mais_cara = max(gastos_por_cat, key=gastos_por_cat.get)
        st.metric("Categoria Mais Cara", cat_mais_cara.capitalize(), delta=f"R$ {gastos_por_cat[cat_mais_cara]:,.2f}")

with col_metas:
    st.subheader("Metas (Cofrinhos)")
    
    if len(st.session_state.metas) == 0:
        st.success("Nenhuma meta ativa no momento.")
    else:
        for meta in st.session_state.metas:
            ativos_vinculados = meta.get("ativos_vinculados", [])
            if not ativos_vinculados and meta.get("ativo_vinculado"):
                ativos_vinculados = [meta.get("ativo_vinculado")]
                
            if ativos_vinculados:
                from src.services.portfolio_service import PortfolioService
                precos = st.session_state.get("precos_atuais", {})
                montante_atual = sum(PortfolioService.calcular_valor_ativo_vinculado(ativo, st.session_state.investimentos, precos) for ativo in ativos_vinculados)
            else:
                montante_atual = meta.get("montante_atual", meta.get("valor_atual", 0.0))
                
            progresso = montante_atual / meta["valor_alvo"] if meta["valor_alvo"] > 0 else 0
            falta = max(0.0, meta["valor_alvo"] - montante_atual)
            
            # Mini card HTML
            falta_text = f"Restam: R$ {falta:,.2f}" if falta > 0 else "Concluída!"
            color_progress = "#1B5E20"
            
            mini_card_html = f"""<div style="border: 1px solid var(--border-color, rgba(0,0,0,0.1)); border-radius: 8px; padding: 12px; margin-bottom: 12px; background-color: var(--secondary-background-color, rgba(0,0,0,0.02)); font-family: sans-serif;">
<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
<span style="font-weight: bold; color: var(--text-color, #333);">{meta['nome']}</span>
<span style="font-size: 12px; font-weight: bold; color: {color_progress};">{progresso*100:.0f}%</span>
</div>
<div style="display: flex; justify-content: space-between; font-size: 12px; color: var(--text-color, #666); margin-bottom: 8px; opacity: 0.85;">
<span>Acumulado: R$ {montante_atual:,.2f}</span>
<span style="font-weight: bold; color: #1B5E20;">{falta_text}</span>
</div>
<div style="width: 100%; background-color: var(--border-color, rgba(0,0,0,0.1)); height: 6px; border-radius: 3px; overflow: hidden;">
<div style="width: {min(progresso*100, 100.0)}%; background-color: {color_progress}; height: 100%; border-radius: 3px;"></div>
</div>
</div>"""
            st.markdown(mini_card_html, unsafe_allow_html=True)
