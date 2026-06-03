import streamlit as st

from src.services.transacao_service import TransacaoService
from src.services.ui_helpers import exibir_erro_amigavel
from src.services.validadores import formatar_data_br

st.title("Gerenciamento de Receitas")
st.caption("CRUD integrado ao motor de fluxo de caixa e à camada de validação.")

try:
    st.session_state.receitas = TransacaoService.listar_dicts("receitas")
except Exception as erro:
    exibir_erro_amigavel(erro, "carga de receitas")
    st.session_state.receitas = st.session_state.get("receitas", [])

if "receita_editando" not in st.session_state:
    st.session_state.receita_editando = None

CATEGORIAS = ["geral", "salario", "trabalho", "freelance", "extra", "investimento", "outros"]

st.subheader("Adicionar Nova Receita")
with st.form("nova_receita_form", clear_on_submit=True):
    col1, col2 = st.columns(2)
    with col1:
        valor = st.number_input("Valor (R$)", min_value=0.0, step=10.0, format="%.2f")
        descricao = st.text_input("Descrição / Origem")
    with col2:
        data = st.text_input("Data", placeholder="Ex: 18/05/2026 ou 2026-05-18")
        categoria = st.selectbox("Categoria", options=CATEGORIAS, format_func=lambda x: x.capitalize())
        fixa = st.selectbox("Tipo de Receita", options=[True, False], format_func=lambda x: "Fixa" if x else "Variável")
        repetir = st.checkbox("Repetir mês que vem?")

    cadastrar = st.form_submit_button("Adicionar Receita")
    if cadastrar:
        try:
            st.session_state.receitas = TransacaoService.adicionar(
                "receitas",
                descricao=descricao,
                valor=valor,
                data=data,
                categoria=categoria,
                fixa=fixa,
                repetir=repetir,
            )
            st.success("Receita adicionada com sucesso!")
            st.rerun()
        except Exception as erro:
            exibir_erro_amigavel(erro, "inclusão da receita")

if st.session_state.receita_editando is not None:
    index_edit = st.session_state.receita_editando
    if index_edit < len(st.session_state.receitas):
        rec = st.session_state.receitas[index_edit]
        st.write("---")
        st.subheader(f"Editar Receita: {rec['descricao']}")

        with st.form("editar_receita_form"):
            col1, col2 = st.columns(2)
            with col1:
                valor_edit = st.number_input("Valor (R$)", value=float(rec["valor"]), min_value=0.0, step=10.0, format="%.2f")
                desc_edit = st.text_input("Descrição / Origem", value=rec["descricao"])
            with col2:
                data_edit = st.text_input("Data", value=formatar_data_br(rec["data"]))
                cat_atual = rec.get("categoria", "geral") if rec.get("categoria", "geral") in CATEGORIAS else "geral"
                categoria_edit = st.selectbox("Categoria", options=CATEGORIAS, index=CATEGORIAS.index(cat_atual), format_func=lambda x: x.capitalize())
                fixa_edit = st.selectbox(
                    "Tipo de Receita",
                    options=[True, False],
                    index=0 if rec.get("fixa", False) else 1,
                    format_func=lambda x: "Fixa" if x else "Variável",
                )
                repetir_edit = st.checkbox("Repetir mês que vem?", value=rec.get("repetir", False))

            col_salvar, col_cancelar = st.columns(2)
            salvar = col_salvar.form_submit_button("Salvar Alterações")
            cancelar = col_cancelar.form_submit_button("Cancelar Edição")

            if salvar:
                try:
                    st.session_state.receitas = TransacaoService.atualizar(
                        "receitas",
                        index_edit,
                        descricao=desc_edit,
                        valor=valor_edit,
                        data=data_edit,
                        categoria=categoria_edit,
                        fixa=fixa_edit,
                        repetir=repetir_edit,
                    )
                    st.session_state.receita_editando = None
                    st.success("Alterações salvas!")
                    st.rerun()
                except Exception as erro:
                    exibir_erro_amigavel(erro, "edição da receita")

            if cancelar:
                st.session_state.receita_editando = None
                st.rerun()
    else:
        st.session_state.receita_editando = None

st.write("---")
st.subheader("Lista de Receitas")

if not st.session_state.receitas:
    st.info("Nenhuma receita cadastrada.")
else:
    total_receitas = sum(float(r["valor"]) for r in st.session_state.receitas)
    st.markdown(f"**Total acumulado:** R$ {total_receitas:,.2f}")

    for i, r in enumerate(st.session_state.receitas):
        tipo_str = "Fixa" if r.get("fixa", False) else "Variável"
        repetir_str = " 🔄 *(Repete próximo mês)*" if r.get("repetir", False) else ""
        data_exibicao = formatar_data_br(r["data"])

        col_info, col_btn_edit, col_btn_del = st.columns([5, 1, 1])
        with col_info:
            st.markdown(f"**{r['descricao']}** - R$ {r['valor']:,.2f} em {data_exibicao} ({tipo_str}){repetir_str}")
        with col_btn_edit:
            if st.button("Editar", key=f"edit_rec_{i}"):
                st.session_state.receita_editando = i
                st.rerun()
        with col_btn_del:
            if st.button("Excluir", key=f"del_rec_{i}"):
                try:
                    st.session_state.receitas = TransacaoService.excluir("receitas", i)
                    if st.session_state.receita_editando == i:
                        st.session_state.receita_editando = None
                    st.success("Receita excluída.")
                    st.rerun()
                except Exception as erro:
                    exibir_erro_amigavel(erro, "exclusão da receita")
