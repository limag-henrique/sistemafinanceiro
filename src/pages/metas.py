import streamlit as st
import pandas as pd

from src.exceptions import ValidacaoError

from src.models.meta import Meta
from src.services.storage_service import carregar_dados, salvar_dados
from src.services.ui_helpers import exibir_erro_amigavel
from src.services.transacao_service import TransacaoService
from src.services.portfolio_service import PortfolioService
from src.services.yfinance_client import buscar_precos_multiplos

st.title("Metas")


try:
    st.session_state.metas = carregar_dados("metas")
except Exception as erro:
    exibir_erro_amigavel(erro, "carga de metas")
    st.session_state.metas = st.session_state.get("metas", [])

if "meta_editando" not in st.session_state:
    st.session_state.meta_editando = None

try:
    if "investimentos" not in st.session_state:
        st.session_state.investimentos = carregar_dados("investimentos")
except Exception:
    st.session_state.investimentos = []

opcoes_investimentos = ["Nenhum"]
for inv in st.session_state.investimentos:
    inv_dict = PortfolioService.normalizar_investimento(inv)
    if inv_dict.get("status", "Ativo") != "Vendido" and inv_dict.get("tipo", "").lower() != "moeda" and inv_dict.get("nome", "") != "USD":
        nome_ativo = inv_dict.get("nome", "")
        if nome_ativo and nome_ativo not in opcoes_investimentos:
            opcoes_investimentos.append(nome_ativo)

def calcular_valor_ativo_vinculado(nome_ativo):
    precos = st.session_state.get("precos_atuais", {})
    for inv in st.session_state.investimentos:
        inv_dict = PortfolioService.normalizar_investimento(inv)
        if inv_dict.get("nome", "") == nome_ativo:
            qtd = float(inv_dict.get("quantidade", 0) or 0)
            tipo = inv_dict.get("tipo", "").lower()
            if "renda fixa" in tipo or (inv_dict.get("is_custom") and "renda" in tipo):
                from src.services.bacen_client import calcular_rendimento_renda_fixa
                import datetime
                data_compra_str = inv_dict.get("data_compra", datetime.date.today().strftime("%d/%m/%Y"))
                taxa = inv_dict.get("taxa_anual", 0.10)
                pct_cdi = inv_dict.get("percentual_cdi", 0.0)
                valor_base = inv_dict.get("valor_investido", 0)
                if pd.isna(valor_base): valor_base = 0
                return calcular_rendimento_renda_fixa(data_compra_str, taxa, valor_base, pct_cdi)
            else:
                is_usd = inv_dict.get("operacao_usd", False)
                
                if nome_ativo not in precos and not is_usd:
                    try:
                        novos = buscar_precos_multiplos([nome_ativo])
                        if novos: precos.update(novos)
                    except: pass
                if is_usd and "BRL=X" not in precos:
                    try:
                        novos = buscar_precos_multiplos([nome_ativo, "BRL=X"])
                        if novos: precos.update(novos)
                    except: pass
                    
                preco_ativo = precos.get(nome_ativo) or precos.get(f"{nome_ativo}.SA") or float(inv_dict.get("preco_compra", 0))
                
                if is_usd:
                    cotacao_dolar = precos.get("BRL=X") or precos.get("BRL=X.SA") or 5.0
                    if pd.isna(cotacao_dolar): cotacao_dolar = 5.0
                    return preco_ativo * qtd * cotacao_dolar
                else:
                    return preco_ativo * qtd
    return 0.0


def salvar_metas_atualizadas():
    salvar_dados("metas", st.session_state.metas)


def normalizar_meta_dict(dados):
    if hasattr(dados, "to_dict"):
        dados = dados.to_dict()
    if "montante_atual" in dados and "valor_atual" not in dados:
        dados["valor_atual"] = dados.get("montante_atual", 0.0)
    return dados


st.subheader("Adicionar Nova Meta")

ativo_vinculado_novo = st.selectbox("Vincular a um Investimento", opcoes_investimentos, key="novo_ativo_vinc")

with st.form("nova_meta_form", clear_on_submit=True, enter_to_submit=False):
    col1, col2 = st.columns(2)
    with col1:
        nome = st.text_input("Nome da Meta")
        valor_alvo = st.number_input("Valor Alvo (R$)", min_value=0.0, step=100.0, format="%.2f")
    with col2:
        prazo_meses = st.number_input("Prazo (Meses)", min_value=1, step=1)
        if ativo_vinculado_novo == "Nenhum":
            montante_atual = st.number_input("Montante Atual (R$)", min_value=0.0, step=100.0, format="%.2f")
        else:
            montante_atual = 0.0

    cadastrar = st.form_submit_button("Adicionar Meta")
    if cadastrar:
        try:
            if montante_atual > valor_alvo:
                raise ValidacaoError("O montante atual não pode ser maior que o valor alvo.")
            ativo_val = ativo_vinculado_novo if ativo_vinculado_novo != "Nenhum" else None
            nova = Meta(nome=nome, valor_alvo=valor_alvo, prazo_meses=prazo_meses, valor_atual=montante_atual, ativo_vinculado=ativo_val).to_dict()
            st.session_state.metas.append(nova)
            salvar_metas_atualizadas()
            st.success("Meta adicionada com sucesso!")
            st.rerun()
        except Exception as erro:
            exibir_erro_amigavel(erro, "cadastro da meta")

if st.session_state.meta_editando is not None:
    index_edit = st.session_state.meta_editando
    if index_edit < len(st.session_state.metas):
        meta = normalizar_meta_dict(st.session_state.metas[index_edit])
        st.write("---")
        st.subheader(f"Editar Meta: {meta['nome']}")

        idx_ativo = 0
        ativo_atual = meta.get("ativo_vinculado")
        if ativo_atual and ativo_atual in opcoes_investimentos:
            idx_ativo = opcoes_investimentos.index(ativo_atual)
        ativo_vinculado_edit = st.selectbox("Vincular a um Investimento", opcoes_investimentos, index=idx_ativo, key=f"edit_ativo_{index_edit}")

        with st.form("editar_meta_form", enter_to_submit=False):
            col1, col2 = st.columns(2)
            with col1:
                nome_edit = st.text_input("Nome da Meta", value=meta["nome"])
                valor_alvo_edit = st.number_input("Valor Alvo (R$)", value=float(meta["valor_alvo"]), min_value=0.0, step=100.0, format="%.2f")
            with col2:
                prazo_meses_edit = st.number_input("Prazo (Meses)", value=int(meta["prazo_meses"]), min_value=1, step=1)
                if ativo_vinculado_edit == "Nenhum":
                    montante_atual_edit = st.number_input("Montante Atual (R$)", value=float(meta.get("valor_atual", 0.0)), min_value=0.0, step=100.0, format="%.2f")
                else:
                    montante_atual_edit = 0.0
                
            col_salvar, col_cancelar = st.columns(2)
            salvar = col_salvar.form_submit_button("Salvar Alterações")
            cancelar = col_cancelar.form_submit_button("Cancelar Edição")

            if salvar:
                try:
                    if montante_atual_edit > valor_alvo_edit:
                        raise ValidacaoError("O montante atual não pode ser maior que o valor alvo.")
                    ativo_val_edit = ativo_vinculado_edit if ativo_vinculado_edit != "Nenhum" else None
                    st.session_state.metas[index_edit] = Meta(
                        nome=nome_edit,
                        valor_alvo=valor_alvo_edit,
                        prazo_meses=prazo_meses_edit,
                        valor_atual=montante_atual_edit,
                        ativo_vinculado=ativo_val_edit
                    ).to_dict()
                    salvar_metas_atualizadas()
                    st.session_state.meta_editando = None
                    st.success("Alterações salvas!")
                    st.rerun()
                except Exception as erro:
                    exibir_erro_amigavel(erro, "edição da meta")

            if cancelar:
                st.session_state.meta_editando = None
                st.rerun()
    else:
        st.session_state.meta_editando = None

st.write("---")
st.subheader("Lista de Metas")

if not st.session_state.metas:
    st.info("Nenhuma meta cadastrada.")
else:
    for i, m_raw in enumerate(st.session_state.metas):
        m = normalizar_meta_dict(m_raw)
        
        ativo_vinculado = m.get("ativo_vinculado")
        if ativo_vinculado:
            montante_atual = calcular_valor_ativo_vinculado(ativo_vinculado)
        else:
            montante_atual = float(m.get("valor_atual", 0.0))
            
        progresso = montante_atual / m["valor_alvo"] if m["valor_alvo"] > 0 else 0
        falta = max(0.0, m["valor_alvo"] - montante_atual)

        # Instanciar a meta para calcular aporte e realizar operação
        try:
            meta_obj = Meta.from_dict(m)
            aporte_sugerido = meta_obj.calcular_aporte_mensal()
        except Exception:
            aporte_sugerido = 0.0
            meta_obj = None

        with st.container(border=True):
            # Linha 1: Título/Prazo e Ações
            col_header, col_actions = st.columns([5, 4])
            with col_header:
                st.markdown(f"<h3 style='margin:0; padding:0; font-family:sans-serif;'>{m['nome']}</h3>", unsafe_allow_html=True)
                st.markdown(f"<span style='color: gray; font-size: 14px; font-family:sans-serif;'>Prazo: <b>{m['prazo_meses']}</b> meses</span>", unsafe_allow_html=True)
            
            with col_actions:
                col_ap, col_ed, col_de = st.columns([2, 1, 1])
                with col_ap:
                    if ativo_vinculado:
                        btn_aporte = st.button("Ativo Vinculado", key=f"aporte_meta_{i}", use_container_width=True, disabled=True)
                    else:
                        btn_aporte = st.button(f"Aporte\nR$ {aporte_sugerido:,.2f}", key=f"aporte_meta_{i}", use_container_width=True)
                with col_ed:
                    btn_edit = st.button("Editar", key=f"edit_meta_{i}", use_container_width=True)
                with col_de:
                    btn_del = st.button("Excluir", key=f"del_meta_{i}", use_container_width=True)
            
            # Linha 2: Métricas e Progresso
            bg_falta = "rgba(245, 124, 0, 0.08)" if falta > 0 else "rgba(46, 125, 50, 0.08)"
            border_falta = "#f57c00" if falta > 0 else "#2e7d32"
            text_falta_title = "#f57c00" if falta > 0 else "#2e7d32"
            text_falta_val = "#e65100" if falta > 0 else "#1b5e20"
            label_falta = "Falta Conseguir" if falta > 0 else "Status"
            val_falta_str = f"R$ {falta:,.2f}" if falta > 0 else "Meta Concluída!"
            percent_restante_str = f"{(1 - progresso)*100:.0f}% restante" if falta > 0 else "Concluída!"
            
            # Cor do progresso (laranja se < 50%, verde se >= 50%)
            bar_color = "linear-gradient(90deg, #ffb74d 0%, #f57c00 100%)" if progresso < 0.5 else "linear-gradient(90deg, #66bb6a 0%, #43a047 100%)"
            
            metrics_html = f"""<div style="display: flex; flex-wrap: wrap; gap: 15px; margin-top: 15px; margin-bottom: 15px; font-family: sans-serif;">
<div style="flex: 1; min-width: 150px; background: rgba(46, 125, 50, 0.08); padding: 12px; border-radius: 8px; border-left: 4px solid #2e7d32; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
<div style="font-size: 11px; color: #2e7d32; font-weight: bold; text-transform: uppercase; letter-spacing: 0.5px;">Já Acumulado</div>
<div style="font-size: 18px; font-weight: bold; color: var(--text-color, #111); margin-top: 4px;">R$ {montante_atual:,.2f}</div>
<div style="font-size: 12px; color: #2e7d32; margin-top: 2px; font-weight: 600;">{progresso*100:.1f}% da meta</div>
</div>
<div style="flex: 1; min-width: 150px; background: {bg_falta}; padding: 12px; border-radius: 8px; border-left: 4px solid {border_falta}; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
<div style="font-size: 11px; color: {text_falta_title}; font-weight: bold; text-transform: uppercase; letter-spacing: 0.5px;">{label_falta}</div>
<div style="font-size: 18px; font-weight: bold; color: {text_falta_val}; margin-top: 4px;">{val_falta_str}</div>
<div style="font-size: 12px; color: {text_falta_title}; margin-top: 2px; font-weight: 600;">{percent_restante_str}</div>
</div>
<div style="flex: 1; min-width: 150px; background: rgba(21, 101, 192, 0.08); padding: 12px; border-radius: 8px; border-left: 4px solid #1565c0; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
<div style="font-size: 11px; color: #1565c0; font-weight: bold; text-transform: uppercase; letter-spacing: 0.5px;">Objetivo Alvo</div>
<div style="font-size: 18px; font-weight: bold; color: var(--text-color, #111); margin-top: 4px;">R$ {m['valor_alvo']:,.2f}</div>
<div style="font-size: 12px; color: #1565c0; margin-top: 2px; font-weight: 600;">Valor final</div>
</div>
</div>
<div style="margin: 15px 0 15px 0; font-family: sans-serif;">
<div style="width: 100%; background-color: var(--secondary-background-color, #e0e0e0); height: 10px; border-radius: 5px; overflow: hidden; box-shadow: inset 0 1px 3px rgba(0,0,0,0.1);">
<div style="width: {min(progresso*100, 100.0)}%; background: {bar_color}; height: 100%; border-radius: 5px; box-shadow: 0 1px 2px rgba(0,0,0,0.15); transition: width 0.5s ease;"></div>
</div>
</div>"""
            st.markdown(metrics_html, unsafe_allow_html=True)

            # Recomendação de Ativos
            prazo = m["prazo_meses"]
            if prazo < 12:
                sugestao = "Renda Fixa (baixo risco), como Tesouro Selic ou CDB com liquidez diária."
            elif prazo <= 36:
                sugestao = "Carteira híbrida, combinando renda fixa e FIIs."
            else:
                sugestao = "Carteira diversificada com ações, ETFs, FIIs e Tesouro IPCA."
            st.info(f"**Recomendação de Ativos:** {sugestao}")

        # Ações dos botões
        if btn_aporte:
            try:
                if meta_obj is None:
                    raise ValueError("Não foi possível carregar a meta.")
                gerenciador = TransacaoService.gerar_fluxo_caixa()
                aporte_feito = gerenciador.investir_em_meta(meta_obj)

                # Adicionar como despesa no fluxo de caixa (salvando localmente)
                new_despesa = gerenciador._transacoes[-1]
                st.session_state.despesas = TransacaoService.adicionar(
                    "despesas",
                    descricao=new_despesa.descricao(),
                    valor=new_despesa.valor(),
                    data=new_despesa.data(),
                    categoria=new_despesa.categoria()
                )

                # Atualizar valor da meta
                m["valor_atual"] = meta_obj.valor_atual
                st.session_state.metas[i] = m
                salvar_metas_atualizadas()

                st.success(f"Aporte de R$ {aporte_feito:,.2f} realizado com sucesso!")
                st.rerun()
            except Exception as erro:
                exibir_erro_amigavel(erro, "aporte na meta")

        if btn_edit:
            st.session_state.meta_editando = i
            st.rerun()

        if btn_del:
            try:
                st.session_state.metas.pop(i)
                salvar_metas_atualizadas()
                if st.session_state.meta_editando == i:
                    st.session_state.meta_editando = None
                st.success("Meta excluída.")
                st.rerun()
            except Exception as erro:
                exibir_erro_amigavel(erro, "exclusão da meta")

st.write("---")
st.subheader("Previsão de Conclusão")

try:
    fluxo = TransacaoService.gerar_fluxo_caixa()
    saldo_aporte = fluxo.saldo_disponivel_aporte()
except Exception:
    saldo_aporte = 0.0

total_restante = sum(
    max(0.0, normalizar_meta_dict(m)["valor_alvo"] - normalizar_meta_dict(m).get("valor_atual", 0.0))
    for m in st.session_state.metas
)

if st.session_state.metas and total_restante <= 0:
    st.success("Parabéns! Você já atingiu todas as metas atuais!")
elif not st.session_state.metas:
    st.info("Nenhuma meta cadastrada no momento.")
elif saldo_aporte > 0:
    meses_necessarios = total_restante / saldo_aporte
    if meses_necessarios < 12:
        tempo_str = f"**{meses_necessarios:.1f} meses**"
    else:
        anos = int(meses_necessarios // 12)
        meses = int(meses_necessarios % 12)
        tempo_str = f"**{anos} anos e {meses} meses**" if meses > 0 else f"**{anos} anos**"
    st.info(f"Se continuar assim (aportando R$ {saldo_aporte:,.2f} por mês), chegará lá em {tempo_str}.")
else:
    st.warning("Atualmente seu saldo para aporte está zerado ou negativo. Revise suas despesas para conseguir atingir suas metas!")
