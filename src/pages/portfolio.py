"""@file src/pages/portfolio.py
Dashboard de carteira com análise de rendimento, distribuição e projeções.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import datetime
import os

st.title("Portfólio de Investimentos")

try:
    from src.services.storage_service import carregar_dados
    st.session_state.investimentos = carregar_dados("investimentos")
except Exception as erro:
    import traceback
    traceback.print_exc()
    st.session_state.investimentos = []

investimentos = st.session_state.get("investimentos", [])

if not investimentos:
    st.success("Nenhum investimento registrado no momento.")
else:
    from src.services.portfolio_service import PortfolioService
    from src.services.ui_helpers import exibir_erro_amigavel, moeda_input
    from src.services.validadores import normalizar_data

    investimentos_dicts = [PortfolioService.normalizar_investimento(inv) for inv in investimentos]
    df_inv = pd.DataFrame(investimentos_dicts)

    if "plataforma" not in df_inv.columns:
        df_inv["plataforma"] = "Não informada"
    else:
        df_inv["plataforma"] = df_inv["plataforma"].fillna("Não informada")
        df_inv["plataforma"] = df_inv["plataforma"].replace("", "Não informada")

    precos_sessao = st.session_state.get("precos_atuais", {})
    tickers_yf_pendentes, tickers_kraken_pendentes = PortfolioService.extrair_tickers_pendentes(
        investimentos_dicts, precos_sessao
    )

    if "precos_atuais" not in st.session_state or tickers_yf_pendentes or tickers_kraken_pendentes:
        with st.spinner("Buscando cotações atualizadas..."):
            st.session_state.precos_atuais = PortfolioService.buscar_precos_pendentes(
                investimentos_dicts, precos_sessao
            )

    if st.button("Atualizar Cotações Agora"):
        with st.spinner("Atualizando..."):
            st.session_state.precos_atuais = PortfolioService.buscar_precos_pendentes(
                investimentos_dicts, {}, forcar=True
            )
        st.rerun()

    precos = st.session_state.get("precos_atuais", {})

    from src.services.ir_service import calcular_apuracao_mensal
    from src.services.bacen_client import calcular_rendimento_renda_fixa


    def calcular_valores(row):
        nome = row["nome"]
        is_usd = row.get("operacao_usd", False)
        tipo = row.get("tipo", "").lower()
        status = row.get("status", "Ativo")
        
        cotacao_dolar_atual = PortfolioService.cotacao_dolar(precos)
            
        valor_inv_original = row.get("valor_investido", 0)
        if pd.isna(valor_inv_original): valor_inv_original = 0
        
        qtd = row.get("quantidade", 0)
        if pd.isna(qtd): qtd = 0
        
        preco_venda = row.get("preco_venda", 0)
        proventos_recebidos = 0.0
        valor_venda_bruto_brl = 0.0
        valor_venda_liquido_brl = 0.0
        
        # Base é sempre o valor investido original
        if is_usd:
            valor_base = row.get("valor_pago", valor_inv_original)
            if pd.isna(valor_base) or valor_base == 0:
                valor_base = valor_inv_original
        else:
            valor_base = valor_inv_original if valor_inv_original > 0 else row.get("preco_compra", 0) * qtd

        if status == "Vendido":
            # Para ativos já vendidos
            preco_venda_unitario = float(row.get("preco_venda") or row.get("preco_compra", 0))
            taxas_venda = float(row.get("taxas_venda") or 0)
            
            if is_usd:
                valor_venda_total_usd = (preco_venda_unitario * qtd) - taxas_venda
                lucro_usd = valor_venda_total_usd - (float(row.get("preco_compra", 0)) * qtd)
                valor_venda_bruto_brl = preco_venda_unitario * qtd * cotacao_dolar_atual
                valor_venda_total_brl = valor_venda_total_usd * cotacao_dolar_atual
                valor_venda_liquido_brl = valor_venda_total_brl
                valor_atual = valor_venda_total_brl
                lucro_brl = valor_atual - valor_base
                
                rendimento = PortfolioService.calcular_rendimento_percentual(lucro_brl, valor_base)
            else:
                valor_venda_bruto_brl = preco_venda_unitario * qtd
                valor_venda_total_brl = valor_venda_bruto_brl - taxas_venda
                valor_venda_liquido_brl = valor_venda_total_brl
                valor_atual = valor_venda_total_brl
                lucro_brl = valor_atual - valor_base
                lucro_usd = 0
                
                rendimento = PortfolioService.calcular_rendimento_percentual(lucro_brl, valor_base)
            
        else:
            # Ativos Ativos na Carteira
            if is_usd:
                # Ações/ativos em dólar: valor atual em BRL e base original em BRL
                preco_ativo = PortfolioService.obter_preco_cotacao(row, precos)
                if preco_ativo is None:
                    preco_ativo = row.get("preco_compra", 0)
                preco_compra_unit = row.get("preco_compra", 0)
                lucro_usd = (preco_ativo - preco_compra_unit) * qtd
                # Valor atual = preço atual em USD × quantidade × câmbio ATUAL
                valor_atual = preco_ativo * qtd * cotacao_dolar_atual
                # Lucro em BRL = diferença entre valor atual e custo original (inclui ganho cambial)
                lucro_brl = valor_atual - valor_base
                    
                rendimento = PortfolioService.calcular_rendimento_percentual(lucro_brl, valor_base)
            else:
                # Ativo Nacional / Cripto BRL
                if "renda fixa" in tipo or (row.get("is_custom") and "renda" in tipo):
                    import datetime
                    taxa = row.get("taxa_anual", 0.10)
                    pct_cdi = row.get("percentual_cdi", 0.0)

                    aportes = row.get("aportes", [])
                    if aportes and len(aportes) > 0:
                        # Calcula rendimento individual por aporte
                        valor_atual = 0.0
                        for aporte in aportes:
                            aporte_data = aporte.get("data", row.get("data_compra", datetime.date.today().strftime("%d/%m/%Y")))
                            aporte_valor = float(aporte.get("valor", 0))
                            if aporte_valor > 0:
                                valor_atual += calcular_rendimento_renda_fixa(aporte_data, taxa, aporte_valor, pct_cdi)
                    else:
                        data_compra_str = row.get("data_compra", datetime.date.today().strftime("%d/%m/%Y"))
                        valor_atual = calcular_rendimento_renda_fixa(data_compra_str, taxa, valor_base, pct_cdi)
                    preco_ativo = valor_atual / qtd if qtd > 0 else 0
                else:
                    preco_ativo = PortfolioService.obter_preco_cotacao(row, precos)
                    if preco_ativo is None:
                        preco_ativo = row.get("preco_compra", 0)
                    valor_atual = qtd * preco_ativo
                    proventos_recebidos = PortfolioService.calcular_proventos_recebidos(row)
                    
                lucro_brl = PortfolioService.calcular_lucro_prejuizo(valor_atual, valor_base)
                rendimento = PortfolioService.calcular_rendimento_percentual(lucro_brl, valor_base)
                lucro_usd = 0.0

        ir_status = "Apuracao mensal na venda" if status == "Vendido" else "Apuracao somente na venda"
        ir_devido = 0.0

        return pd.Series([
            valor_atual,
            lucro_brl,
            rendimento,
            lucro_usd,
            ir_status,
            ir_devido,
            valor_base,
            proventos_recebidos,
            valor_venda_bruto_brl,
            valor_venda_liquido_brl,
        ])

    res = df_inv.apply(calcular_valores, axis=1)
    df_inv[[
        "valor_atual",
        "lucro_prejuizo",
        "rendimento",
        "lucro_usd",
        "ir_status",
        "ir_devido",
        "valor_investido_brl",
        "proventos_recebidos",
        "valor_venda_bruto_brl",
        "valor_venda_liquido_brl",
    ]] = res

    apuracao_ir = calcular_apuracao_mensal(df_inv.to_dict(orient="records"))
    for indice, detalhe_ir in apuracao_ir["detalhes_por_indice"].items():
        df_inv.at[indice, "ir_status"] = detalhe_ir["status"]
        df_inv.at[indice, "ir_devido"] = detalhe_ir["valor_devido"]
        df_inv.at[indice, "ir_aliquota"] = detalhe_ir["aliquota"]
        df_inv.at[indice, "ir_mes"] = detalhe_ir["mes"]
        df_inv.at[indice, "ir_vencimento"] = detalhe_ir["vencimento"]
        df_inv.at[indice, "ir_categoria"] = detalhe_ir["categoria"]

    # Garante que status exista
    if "status" not in df_inv.columns:
        df_inv["status"] = "Ativo"
    df_inv["status"] = df_inv["status"].fillna("Ativo")

    # Posição e Métricas Gerais (apenas ativos não vendidos)
    df_investimentos = df_inv[df_inv["status"] != "Vendido"].copy()
    
    total_investido = df_investimentos["valor_investido_brl"].sum()
    total_atual_inv = df_investimentos["valor_atual"].sum()
    if total_investido > 0:
        rendimentos_ponderados = (df_investimentos["rendimento"] / 100) * df_investimentos["valor_investido_brl"]
        rendimento_medio = (rendimentos_ponderados.sum() / total_investido) * 100
    else:
        rendimento_medio = 0
    lucro_total = df_investimentos["lucro_prejuizo"].sum()
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Investido", f"R$ {total_investido:,.2f}")
    col2.metric("Posição Atual (Investimentos)", f"R$ {total_atual_inv:,.2f}")
    col3.metric("Rendimento Médio", f"{rendimento_medio:.2f}%")
    col4.metric(
        "Lucro / Prejuízo",
        f"R$ {lucro_total:,.2f}",
        delta=f"{(lucro_total / total_investido * 100):.1f}%" if total_investido > 0 else "0%"
    )

    # Rendimento por Ativo
    st.markdown("---")
    st.subheader("Rendimento por Ativo")

    col_rend1, col_rend2 = st.columns(2)
    cotacao_dolar_relatorio = PortfolioService.cotacao_dolar(precos)

    with col_rend1:
        # Barras horizontais comparando rendimento de cada ativo
        df_rend = df_investimentos.sort_values("rendimento")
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
        st.plotly_chart(fig_rend, width="stretch")

    with col_rend2:
        # Tabela: Valor Pago vs Valor Atual
        st.markdown("**Posição Atualizada por Ativo**")
        df_tabela_resumo = df_investimentos[["nome", "valor_investido_brl", "valor_atual", "rendimento", "lucro_prejuizo"]].copy()
        df_tabela_resumo.columns = ["Ativo", "Valor Pago (R$)", "Valor Atual (R$)", "Rendimento (%)", "Lucro (R$)"]
        
        st.dataframe(
            df_tabela_resumo.style.format({
                "Valor Pago (R$)": "{:,.2f}",
                "Valor Atual (R$)": "{:,.2f}",
                "Rendimento (%)": "{:+.2f}%",
                "Lucro (R$)": "{:+,.2f}"
            }),
            width="stretch",
            height=350,
            hide_index=True
        )
        cotacao_formatada = f"{cotacao_dolar_relatorio:.2f}".replace(".", ",")
        st.caption(f"\\*Valor do câmbio usado para calcular o Lucro: R${cotacao_formatada}")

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
    if "taxas_brl" not in df_exibicao.columns:
        df_exibicao["taxas_brl"] = 0
    df_exibicao["taxas_brl"] = df_exibicao["taxas_brl"].fillna(0)
    df_exibicao["ir_devido"] = df_exibicao["ir_devido"].fillna(0)
    df_exibicao["Retorno Real"] = df_exibicao.apply(
        lambda x: x["lucro_prejuizo"] - x["taxas_brl"] - (x["ir_devido"] if x["status"] == "Vendido" else 0), axis=1
    )

    df_exibicao["lucro_usd_fmt"] = df_exibicao.apply(lambda x: f"US$ {x['lucro_usd']:+.2f}" if x.get("operacao_usd") else "-", axis=1)

    df_tabela = df_exibicao[["nome", "tipo", "Ação", "quantidade", "Data Compra", "Data Venda", "valor_investido_brl", "Retorno Calculado", "Retorno Real", "lucro_usd_fmt", "ir_status"]].copy()
    
    df_tabela.columns = ["Ativo", "Tipo", "Operação", "Quantidade", "Data Compra", "Data Venda", "Valor Investido (R$)", "Retorno Bruto (R$)", "Retorno Real (R$)", "Retorno (US$)", "Status IR"]

    st.dataframe(
        df_tabela,
        width="stretch",
        hide_index=True
    )

    st.markdown("---")
    st.subheader("Apuração de Imposto de Renda")

    meses_ir = apuracao_ir.get("meses", [])
    if not meses_ir:
        st.info("Nenhuma venda registrada para apuração de IR.")
    else:
        def valor_total_impostos(mes):
            imposto_bolsa = (
                mes["valor_darf_6015"] if mes["valor_darf_6015"] > 0 else mes["imposto_bolsa"]
            )
            imposto_cripto = (
                mes["valor_darf_4600"] if mes["valor_darf_4600"] > 0 else mes["imposto_cripto"]
            )
            imposto_exterior = (
                mes["valor_darf_8523"] if mes["valor_darf_8523"] > 0 else mes["imposto_exterior"]
            )
            return imposto_bolsa + imposto_cripto + imposto_exterior

        def status_imposto(mes):
            tipos = []
            if mes["valor_darf_6015"] > 0:
                tipos.append("Bolsa (DARF 6015)")
            elif mes["imposto_bolsa"] > 0 or mes["saldo_menor_10_bolsa"] > 0:
                tipos.append("Bolsa acumulado (< R$ 10)")

            if mes["valor_darf_4600"] > 0:
                tipos.append("Cripto (DARF 4600)")
            elif mes["imposto_cripto"] > 0:
                tipos.append("Cripto calculado (< R$ 10)")

            if mes["valor_darf_8523"] > 0:
                tipos.append("Exterior")
            elif mes["imposto_exterior"] > 0:
                tipos.append("Exterior calculado (< R$ 10)")

            return " + ".join(tipos) if tipos else "Sem imposto a pagar"

        df_ir = pd.DataFrame([
            {
                "MÊS": mes["mes_rotulo"],
                "VALOR TOTAL DE IMPOSTOS (R$)": valor_total_impostos(mes),
                "STATUS": status_imposto(mes),
            }
            for mes in meses_ir
        ])

        st.dataframe(
            df_ir.style.format({
                "VALOR TOTAL DE IMPOSTOS (R$)": "{:,.2f}",
            }),
            width="stretch",
            hide_index=True
        )

        with st.expander("Detalhamento das vendas usadas na apuração", expanded=False):
            detalhes_ir = []
            for mes in meses_ir:
                for detalhe in mes["detalhes"]:
                    detalhes_ir.append({
                        "Mês": mes["mes_rotulo"],
                        "Ativo": detalhe["nome"],
                        "Categoria": detalhe["categoria"],
                        "Data Venda": detalhe["data_venda"],
                        "Venda Bruta (R$)": detalhe["venda_bruta"],
                        "Lucro/Prejuízo (R$)": detalhe["lucro"],
                        "IRRF (R$)": detalhe["irrf_retido"],
                    })
            if detalhes_ir:
                df_detalhes_ir = pd.DataFrame(detalhes_ir)
                st.dataframe(
                    df_detalhes_ir.style.format({
                        "Venda Bruta (R$)": "{:,.2f}",
                        "Lucro/Prejuízo (R$)": "{:+,.2f}",
                        "IRRF (R$)": "{:,.2f}",
                    }),
                    width="stretch",
                    hide_index=True
                )

        st.caption(
            "A apuração usa as vendas cadastradas, taxas e IRRF informado na nota. "
            "O sistema calcula os dados para DARF, mas a emissão/pagamento oficial deve ser feita nos canais da Receita Federal."
        )


    # Distribuição da Carteira e Plataformas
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
        st.plotly_chart(fig_plat_bar, width="stretch")

    # Inteligência e Predição
    st.markdown("---")
    st.subheader("Inteligência e Predição (Otimização de Carteira)")
    st.markdown("Análise avançada: otimização de risco-retorno, correlação de ativos e projeções.")
    
    from src.services.markowitz import otimizar_portfolio
    from src.services.inteligencia import calcular_matriz_correlacao, sugerir_ativos_descorrelacionados, gerar_projecao_crescimento

    tab_opt, tab_corr, tab_pred, tab_ia = st.tabs(["Otimização (Markowitz)", "Análise de Correlação", "Predição de Crescimento", "Análise via IA (Mistral)"])

    ativos_otimizaveis = list(dict.fromkeys([
        inv["nome"] for inv in investimentos_dicts 
        if inv["tipo"].lower() in ["ação", "acao", "fii", "etf", "bdr", "criptomoeda"]
        and inv.get("status", "Ativo") != "Vendido"
    ]))

    with tab_opt:
        st.markdown("Encontre a distribuição ideal para maximizar seu retorno ajustado ao risco.")
        if len(ativos_otimizaveis) < 2:
            st.warning("É necessário ter ao menos 2 ativos de Renda Variável (Ações, FIIs, ETFs) para rodar a otimização.")
        else:
            with st.expander("Clique para otimizar seus ativos de renda variável", expanded=False):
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
                                    st.plotly_chart(fig_mark, width="stretch")
                                    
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
                                    st.session_state["pesos_otimizados"] = pesos

                                with st.expander("Ver matrizes e fronteira eficiente"):
                                    matriz_cov = resultado_markowitz.get("matriz_covariancia")
                                    matriz_corr = resultado_markowitz.get("matriz_correlacao")
                                    fronteira = resultado_markowitz.get("fronteira_eficiente", [])
                                    if matriz_cov is not None:
                                        st.markdown("**Matriz de Covariância Anualizada**")
                                        st.dataframe(matriz_cov.round(4), width='stretch')
                                    if matriz_corr is not None:
                                        st.markdown("**Matriz de Correlação**")
                                        st.dataframe(matriz_corr.round(4), width='stretch')
                                    if fronteira:
                                        df_fronteira = pd.DataFrame(fronteira)
                                        fig_front = px.line(
                                            df_fronteira,
                                            x="risco",
                                            y="retorno",
                                            markers=True,
                                            title="Fronteira Eficiente"
                                        )
                                        st.plotly_chart(fig_front, width="stretch")

                                st.markdown("---")
                                st.markdown("### Alertas de Rebalanceamento")
                                df_rv = df_investimentos[df_investimentos["nome"].isin(ativos_otimizaveis)]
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
                                    st.success("Não há saldo em renda variável para rebalancear.")
                                    
                                    st.success(
                                        "O **Índice de Sharpe** mede a relação risco/retorno. "
                                        "Quanto maior, melhor é o retorno para cada unidade de risco assumida."
                                    )
                        except Exception as e:
                            import traceback
                            traceback.print_exc()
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
                        st.plotly_chart(fig_corr, width="stretch")
                        
                        st.markdown("### Sugestões de Diversificação")
                        st.markdown("Ativos descorrelacionados com sua carteira atual para garantir estabilidade:")
                        sugestoes = sugerir_ativos_descorrelacionados(ativos_otimizaveis)
                        
                        if sugestoes:
                            df_sug = pd.DataFrame(sugestoes)
                            df_sug.columns = ["Ativo de Diversificação", "Correlação Média", "Justificativa"]
                            
                            st.dataframe(df_sug, width='stretch', hide_index=True)
                            st.success("Ativos com correlação próxima de 0 ou negativa são excelentes para proteger a carteira contra volatilidades.")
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
        with col_form2:
            aporte_anual = moeda_input("Aporte Anual Estimado (R$)", min_value=0.0, key="aporte_anual_estimado")
        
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
            
            st.plotly_chart(fig_proj, width="stretch")
            
            st.markdown(
                f"**Resumo:** O modelo estima um retorno anual de **{retorno_base*100:.2f}%** "
                f"com risco/volatilidade de **{risco_base*100:.2f}%**.\n"
                f"O aporte anual considerado foi de **R$ {aporte_anual:,.2f}**."
            )

    with tab_ia:
        st.markdown("Obtenha uma análise completa da sua carteira gerada por Inteligência Artificial (Mistral AI).")
        st.success("Para que a análise funcione, você deve informar uma Chave de API (API Key) do Mistral. [Crie a sua aqui](https://console.mistral.ai/).")
        
        api_key = st.text_input("Chave de API (Mistral API Key)", type="password", help="Sua chave não é salva, é usada apenas para esta requisição.")
        
        if st.button("Gerar Análise com IA", type="primary"):
            if not api_key:
                st.warning("Por favor, insira a Chave de API para continuar.")
            else:
                with st.spinner("A IA está analisando sua carteira. Isso pode levar alguns segundos..."):
                    portfolio_dados = df_investimentos.to_dict(orient="records")
                    from src.services.inteligencia import analisar_ativos_com_mistral
                    resposta = analisar_ativos_com_mistral(portfolio_dados, api_key, st.session_state.get("pesos_otimizados"))
                    
                    st.markdown("---")
                    st.markdown("### Análise da Carteira (Mistral AI)")
                    st.write(resposta)
