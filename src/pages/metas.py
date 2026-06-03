import streamlit as st

from src.exceptions import ValidacaoError

from src.models.meta import Meta
from src.services.storage_service import carregar_dados, salvar_dados
from src.services.ui_helpers import exibir_erro_amigavel
from src.services.transacao_service import TransacaoService

st.title("Metas")
st.caption("Cofrinhos financeiros com validação, persistência e integração ao fluxo de caixa.")

try:
    st.session_state.metas = carregar_dados("metas")
except Exception as erro:
    exibir_erro_amigavel(erro, "carga de metas")
    st.session_state.metas = st.session_state.get("metas", [])

if "meta_editando" not in st.session_state:
    st.session_state.meta_editando = None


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
        montante_atual = st.number_input("Montante Atual (R$)", min_value=0.0, step=100.0, format="%.2f")
        prazo_meses = st.number_input("Prazo (Meses)", min_value=1, step=1)

    cadastrar = st.form_submit_button("Adicionar Meta")
    if cadastrar:
        try:
            if montante_atual > valor_alvo:
                raise ValidacaoError("O montante atual não pode ser maior que o valor alvo.")
            nova = Meta(nome=nome, valor_alvo=valor_alvo, prazo_meses=prazo_meses, valor_atual=montante_atual).to_dict()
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

        with st.form("editar_meta_form", enter_to_submit=False):
            col1, col2 = st.columns(2)
            with col1:
                nome_edit = st.text_input("Nome da Meta", value=meta["nome"])
                valor_alvo_edit = st.number_input("Valor Alvo (R$)", value=float(meta["valor_alvo"]), min_value=0.0, step=100.0, format="%.2f")
            with col2:
                montante_atual_edit = st.number_input("Montante Atual (R$)", value=float(meta.get("valor_atual", 0.0)), min_value=0.0, step=100.0, format="%.2f")
                prazo_meses_edit = st.number_input("Prazo (Meses)", value=int(meta["prazo_meses"]), min_value=1, step=1)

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
        montante_atual = float(m.get("valor_atual", 0.0))
        progresso = montante_atual / m["valor_alvo"] if m["valor_alvo"] > 0 else 0

        col_info, col_btn_aporte, col_btn_edit, col_btn_del = st.columns([5, 2, 1, 1])
        with col_info:
            st.markdown(f"**{m['nome']}** - Prazo: {m['prazo_meses']} meses")
            st.progress(min(progresso, 1.0), text=f"R$ {montante_atual:,.2f} / R$ {m['valor_alvo']:,.2f} ({progresso*100:.0f}%)")

            prazo = m["prazo_meses"]
            if prazo < 12:
                sugestao = "Renda Fixa (baixo risco), como Tesouro Selic ou CDB com liquidez diária."
            elif prazo <= 36:
                sugestao = "Carteira híbrida, combinando renda fixa e FIIs."
            else:
                sugestao = "Carteira diversificada com ações, ETFs, FIIs e Tesouro IPCA."
            st.info(f"🎯 **Recomendação de Ativos:** {sugestao}")

        # Instanciar a meta para calcular aporte e realizar operação
        try:
            meta_obj = Meta.from_dict(m)
            aporte_sugerido = meta_obj.calcular_aporte_mensal()
        except Exception:
            aporte_sugerido = 0.0

        with col_btn_aporte:
            st.write("")  # espaçamento vertical para alinhar com o botão
            if st.button(f"Fazer Aporte\n(R$ {aporte_sugerido:,.2f})", key=f"aporte_meta_{i}", use_container_width=True):
                try:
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

        with col_btn_edit:
            st.write("")
            if st.button("Editar", key=f"edit_meta_{i}", use_container_width=True):
                st.session_state.meta_editando = i
                st.rerun()

        with col_btn_del:
            st.write("")
            if st.button("Excluir", key=f"del_meta_{i}", use_container_width=True):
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
    st.success("🎉 Parabéns! Você já atingiu todas as metas atuais!")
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
    st.info(f"💡 Se continuar assim (aportando R$ {saldo_aporte:,.2f} por mês), chegará lá em {tempo_str}.")
else:
    st.warning("⚠️ Atualmente seu saldo para aporte está zerado ou negativo. Revise suas despesas para conseguir atingir suas metas!")
