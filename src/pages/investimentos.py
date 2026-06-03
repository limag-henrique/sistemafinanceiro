import datetime

import streamlit as st

from src.exceptions import ValidacaoError

from src.services.portfolio_service import PortfolioService
from src.services.storage_service import salvar_dados
from src.services.ui_helpers import exibir_erro_amigavel
from src.services.validadores import normalizar_data, ticker_valido, valor_positivo

st.title("Investimentos")
st.caption("Registre compras de ativos e operações cambiais com validação defensiva.")

if "investimentos" not in st.session_state:
    st.session_state.investimentos = []

# Session state para cache de busca (bugfix: manter seleção entre re-renders)
if "busca_termo_anterior" not in st.session_state:
    st.session_state.busca_termo_anterior = ""
if "busca_resultados_cache" not in st.session_state:
    st.session_state.busca_resultados_cache = []
if "renda_fixa_resultados_cache" not in st.session_state:
    st.session_state.renda_fixa_resultados_cache = []

tipo_operacao = st.radio("Tipo de Operação", ["Ativo em Real", "Ativo em Dólar", "Saldo convertido em dólar"])

if tipo_operacao in ["Ativo em Real", "Ativo em Dólar"]:
    is_usd_asset = tipo_operacao == "Ativo em Dólar"
    st.subheader("Busca Inteligente de Ativos")
    
    termo_busca = st.text_input("Pesquisar Ativo (Nome ou Ticker)", placeholder="Ex: Apple, PETR4, Tesouro")
    
    if termo_busca:
        from src.services.yfinance_client import buscar_ativos_por_nome
        from src.data.renda_fixa_br import buscar_renda_fixa_local
        
        resultados = buscar_ativos_por_nome(termo_busca)
        resultados_rf = buscar_renda_fixa_local(termo_busca)
        
        mapa_rf = {}
        opcoes = ["Não encontrei meu ativo / Outro / Renda Fixa"]
        
        for rf in resultados_rf:
            label = f"[Renda Fixa] {rf['nome']} ({rf['indexador']})"
            opcoes.append(label)
            mapa_rf[label] = rf
            
        for r in resultados:
            opcoes.append(f"[Bolsa] {r['symbol']} - {r.get('longname', 'Desconhecido')} ({r.get('exchDisp', '')})")
            
        ativo_selecionado = st.selectbox("Selecione o Ativo", opcoes)
        
        nome_final = ""
        is_custom = False
        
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
            # Extrair o symbol da string formatada: "[TAG] SYMBOL - Name (Exchange)"
            try:
                parte_apos_tag = ativo_selecionado.split("] ")[1]  # "SYMBOL - Name (Exchange)"
                nome_final = parte_apos_tag.split(" - ")[0].strip().upper()
            except (IndexError, ValueError):
                nome_final = ativo_selecionado.strip().upper()
            st.success(f"Ativo selecionado: {nome_final}")
            
        if is_custom or nome_final:
            data_compra = st.date_input("Data da Compra", value=datetime.date.today())
            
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
            
            taxa_fixa_adc = 10.0
            if is_custom:
                taxa_fixa_adc = st.number_input("Rentabilidade Fixa (% a.a.)", min_value=-100.0, step=0.1, value=10.0)
            
            preco_buscado = 0.0
            if not is_custom and nome_final:
                from src.services.yfinance_client import buscar_historico_datas
                data_fim = data_compra + datetime.timedelta(days=5)
                historico = buscar_historico_datas(nome_final, data_compra.strftime("%Y-%m-%d"), data_fim.strftime("%Y-%m-%d"))
                if historico:
                    preco_buscado = historico[0]["fechamento"]
                    st.info(f"Preço histórico sugerido para o dia: R$ {preco_buscado:.2f}")
                    
            preco_compra = st.number_input("Preço de Compra (Unidade)", min_value=0.0, step=1.0, value=float(preco_buscado))
            quantidade = st.number_input("Quantidade Adquirida", min_value=0.01, step=1.0, value=1.0)
            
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
                        taxa = (taxa_fixa_adc / 100.0) if is_custom else 0.10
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
    data_compra_usd = st.date_input("Data da Compra / Conversão", value=datetime.date.today())
    
    valor_pago_brl = st.number_input("Valor Bruto Pago em Real (R$)", min_value=0.0, step=100.0, value=1000.0)
    
    cotacao_buscada = 5.0
    from src.services.yfinance_client import buscar_historico_datas
    historico = buscar_historico_datas("BRL=X", data_compra_usd.strftime("%Y-%m-%d"), (data_compra_usd + datetime.timedelta(days=5)).strftime("%Y-%m-%d"))
    if historico:
        cotacao_buscada = historico[0]["fechamento"]
        st.info(f"Cotação automática encontrada para o dia da operação: R$ {cotacao_buscada:.4f}")
        
    cotacao_compra = st.number_input("Cotação Utilizada (R$)", min_value=0.1, step=0.01, value=float(cotacao_buscada), help="Modifique se houver spread ou IOF inclusos na sua cotação.")
    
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
            with st.form(f"form_edit_inv_{i}"):
                novo_nome = st.text_input("Nome", value=nome)
                novo_tipo = st.text_input("Tipo", value=tipo)
                nova_qtd = st.number_input("Quantidade", value=float(qtd), min_value=0.0, step=0.01)
                novo_preco = st.number_input("Preço de Compra", value=float(inv_dict.get("preco_compra", 0.0)), min_value=0.0, step=0.01)
                nova_data = st.text_input("Data de Compra (DD/MM/YYYY)", value=inv_dict.get("data_compra", ""))
                nova_plataforma = st.text_input("Plataforma", value=inv_dict.get("plataforma", ""))

                col1, col2 = st.columns(2)
                submit_edit = col1.form_submit_button("Salvar Alterações")
                submit_delete = col2.form_submit_button("Excluir Investimento")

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
                        })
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
