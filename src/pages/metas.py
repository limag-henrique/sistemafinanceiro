"""@file src/pages/metas.py
Interface Streamlit para criação, acompanhamento e gestão de metas financeiras.
"""

import streamlit as st
import pandas as pd

from src.exceptions import ValidacaoError

from src.models.meta import Meta
from src.services.storage_service import carregar_dados, salvar_dados
from src.services.ui_helpers import exibir_erro_amigavel, feedback_sucesso
from src.services.transacao_service import TransacaoService
from src.services.portfolio_service import PortfolioService
from src.services.yfinance_client import buscar_precos_multiplos

st.title("Metas")


try:
    st.session_state.metas = carregar_dados("metas")
except Exception as erro:
    import traceback
    traceback.print_exc()
    exibir_erro_amigavel(erro, "carga de metas")
    st.session_state.metas = st.session_state.get("metas", [])

if "meta_editando" not in st.session_state:
    st.session_state.meta_editando = None

try:
    if "investimentos" not in st.session_state:
        st.session_state.investimentos = carregar_dados("investimentos")
except Exception:
    import traceback
    traceback.print_exc()
    st.session_state.investimentos = []

opcoes_investimentos = []
for inv in st.session_state.investimentos:
    inv_dict = PortfolioService.normalizar_investimento(inv)
    if inv_dict.get("status", "Ativo") != "Vendido" and inv_dict.get("tipo", "").lower() != "moeda" and inv_dict.get("nome", "") != "USD":
        nome_ativo = inv_dict.get("nome", "")
        if nome_ativo and nome_ativo not in opcoes_investimentos:
            opcoes_investimentos.append(nome_ativo)

def calcular_valor_ativo_vinculado(nome_ativo):
    precos = st.session_state.get("precos_atuais", {})
    from src.services.portfolio_service import PortfolioService
    return PortfolioService.calcular_valor_ativo_vinculado(nome_ativo, st.session_state.investimentos, precos)


def salvar_metas_atualizadas():
    salvar_dados("metas", st.session_state.metas)


def normalizar_meta_dict(dados):
    if hasattr(dados, "to_dict"):
        dados = dados.to_dict()
    if "montante_atual" in dados and "valor_atual" not in dados:
        dados["valor_atual"] = dados.get("montante_atual", 0.0)
    return dados


st.subheader("Adicionar Nova Meta")

with st.form("nova_meta_form", clear_on_submit=True, enter_to_submit=False):
    col1, col2 = st.columns(2)
    with col1:
        nome = st.text_input("Nome da Meta")
        valor_alvo = st.number_input("Valor Alvo (R$)", min_value=0.0, step=100.0, format="%.2f")
    with col2:
        prazo_meses = st.number_input("Prazo (Meses)", min_value=1, step=1)
        montante_atual = st.number_input("Montante Atual (R$)", min_value=0.0, step=100.0, format="%.2f")

    ativos_vinculados_novos = st.multiselect("Vincular a Investimentos", opcoes_investimentos, key="novo_ativo_vinc", placeholder="Escolha uma opção")

    cadastrar = st.form_submit_button("Adicionar Meta")
    if cadastrar:
        if ativos_vinculados_novos:
            montante_atual = 0.0
        try:
            if montante_atual > valor_alvo:
                raise ValidacaoError("O montante atual não pode ser maior que o valor alvo.")
            nova = Meta(nome=nome, valor_alvo=valor_alvo, prazo_meses=prazo_meses, valor_atual=montante_atual, ativos_vinculados=ativos_vinculados_novos).to_dict()
            st.session_state.metas.append(nova)
            salvar_metas_atualizadas()
            feedback_sucesso("Meta adicionada com sucesso!")
            st.rerun()
        except Exception as erro:
            import traceback
            traceback.print_exc()
            exibir_erro_amigavel(erro, "cadastro da meta")

if st.session_state.meta_editando is not None:
    index_edit = st.session_state.meta_editando
    if index_edit < len(st.session_state.metas):
        meta = normalizar_meta_dict(st.session_state.metas[index_edit])
        st.write("---")
        st.subheader(f"Editar Meta: {meta['nome']}")

        ativos_atuais = meta.get("ativos_vinculados", [])
        if not ativos_atuais and meta.get("ativo_vinculado"):
            ativos_atuais = [meta.get("ativo_vinculado")]
            
        ativos_validos = [a for a in ativos_atuais if a in opcoes_investimentos]
        ativos_vinculados_edit = st.multiselect("Vincular a Investimentos", opcoes_investimentos, default=ativos_validos, key=f"edit_ativo_{index_edit}", placeholder="Escolha uma opção")

        with st.form("editar_meta_form", enter_to_submit=False):
            col1, col2 = st.columns(2)
            with col1:
                nome_edit = st.text_input("Nome da Meta", value=meta["nome"])
                valor_alvo_edit = st.number_input("Valor Alvo (R$)", value=float(meta["valor_alvo"]), min_value=0.0, step=100.0, format="%.2f")
            with col2:
                prazo_meses_edit = st.number_input("Prazo (Meses)", value=int(meta["prazo_meses"]), min_value=1, step=1)
                if not ativos_vinculados_edit:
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
                    st.session_state.metas[index_edit] = Meta(
                        nome=nome_edit,
                        valor_alvo=valor_alvo_edit,
                        prazo_meses=prazo_meses_edit,
                        valor_atual=montante_atual_edit,
                        ativos_vinculados=ativos_vinculados_edit
                    ).to_dict()
                    salvar_metas_atualizadas()
                    st.session_state.meta_editando = None
                    feedback_sucesso("Alterações salvas!")
                    st.rerun()
                except Exception as erro:
                    import traceback
                    traceback.print_exc()
                    exibir_erro_amigavel(erro, "edição da meta")

            if cancelar:
                st.session_state.meta_editando = None
                st.rerun()
    else:
        st.session_state.meta_editando = None

st.write("---")
st.subheader("Lista de Metas")

if not st.session_state.metas:
    st.success("Nenhuma meta cadastrada.")
else:
    for i, m_raw in enumerate(st.session_state.metas):
        m = normalizar_meta_dict(m_raw)
        
        ativos_vinculados = m.get("ativos_vinculados", [])
        if not ativos_vinculados and m.get("ativo_vinculado"):
            ativos_vinculados = [m.get("ativo_vinculado")]
            
        if ativos_vinculados:
            montante_atual = sum(calcular_valor_ativo_vinculado(ativo) for ativo in ativos_vinculados)
        else:
            montante_atual = float(m.get("valor_atual", 0.0))
            
        progresso = montante_atual / m["valor_alvo"] if m["valor_alvo"] > 0 else 0
        falta = max(0.0, m["valor_alvo"] - montante_atual)

        # Instanciar a meta para calcular aporte e realizar operação
        try:
            meta_obj = Meta.from_dict(m)
            aporte_sugerido = meta_obj.calcular_aporte_mensal()
        except (ValueError, TypeError, KeyError, AttributeError):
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
                    if ativos_vinculados:
                        btn_aporte = st.button("Ativos Vinculados", key=f"aporte_meta_{i}", width="stretch", disabled=True)
                    else:
                        btn_aporte = st.button(f"Aporte\nR$ {aporte_sugerido:,.2f}", key=f"aporte_meta_{i}", width="stretch")
                with col_ed:
                    btn_edit = st.button("Editar", key=f"edit_meta_{i}", width="stretch")
                with col_de:
                    btn_del = st.button("Excluir", key=f"del_meta_{i}", width="stretch")
            
            # Linha 2: Métricas e Progresso
            col_m1, col_m2, col_m3 = st.columns(3)
            col_m1.metric("Já Acumulado", f"R$ {montante_atual:,.2f}", f"{progresso*100:.1f}% da meta")
            
            if falta > 0:
                col_m2.metric("Falta Conseguir", f"R$ {falta:,.2f}", f"{(1 - progresso)*100:.1f}% restante", delta_color="inverse")
            else:
                col_m2.metric("Status", "Meta Concluída!", "100%", delta_color="normal")
                
            col_m3.metric("Objetivo Alvo", f"R$ {m['valor_alvo']:,.2f}")
            
            st.progress(min(progresso, 1.0))

            # Recomendação de Ativos
            prazo = m["prazo_meses"]
            if prazo < 12:
                sugestao = "Renda Fixa (baixo risco), como Tesouro Selic ou CDB com liquidez diária."
            elif prazo <= 36:
                sugestao = "Carteira híbrida, combinando renda fixa e FIIs."
            else:
                sugestao = "Carteira diversificada com ações, ETFs, FIIs e Tesouro IPCA."
            st.success(f"**Recomendação de Ativos:** {sugestao}")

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

                feedback_sucesso(f"Aporte de R$ {aporte_feito:,.2f} realizado com sucesso!")
                st.rerun()
            except Exception as erro:
                import traceback
                traceback.print_exc()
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
                feedback_sucesso("Meta excluída.")
                st.rerun()
            except Exception as erro:
                import traceback
                traceback.print_exc()
                exibir_erro_amigavel(erro, "exclusão da meta")

st.write("---")
st.subheader("Previsão de Conclusão")

try:
    fluxo = TransacaoService.gerar_fluxo_caixa()
    saldo_aporte = fluxo.saldo_disponivel_aporte()
except (ValueError, TypeError, KeyError):
    saldo_aporte = 0.0

total_restante = sum(
    max(0.0, normalizar_meta_dict(m)["valor_alvo"] - normalizar_meta_dict(m).get("valor_atual", 0.0))
    for m in st.session_state.metas
)

if st.session_state.metas and total_restante <= 0:
    st.success("Parabéns! Você já atingiu todas as metas atuais!")
elif not st.session_state.metas:
    st.success("Nenhuma meta cadastrada no momento.")
elif saldo_aporte > 0:
    meses_necessarios = total_restante / saldo_aporte
    if meses_necessarios < 12:
        tempo_str = f"**{meses_necessarios:.1f} meses**"
    else:
        anos = int(meses_necessarios // 12)
        meses = int(meses_necessarios % 12)
        tempo_str = f"**{anos} anos e {meses} meses**" if meses > 0 else f"**{anos} anos**"
    st.success(f"Se continuar assim (aportando R$ {saldo_aporte:,.2f} por mês), chegará lá em {tempo_str}.")
else:
    st.warning("Atualmente seu saldo para aporte está zerado ou negativo. Revise suas despesas para conseguir atingir suas metas!")
