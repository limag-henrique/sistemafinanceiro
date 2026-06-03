import streamlit as st

st.title("Gerenciamento de Despesas")
st.caption("CRUD integrado ao motor de fluxo de caixa e à camada de validação.")

try:
    st.session_state.despesas = TransacaoService.listar_dicts("despesas")
except Exception as erro:
    exibir_erro_amigavel(erro, "carga de despesas")
    st.session_state.despesas = st.session_state.get("despesas", [])

if "despesa_editando" not in st.session_state:
    st.session_state.despesa_editando = None

CATEGORIAS = Despesa.CATEGORIAS_VALIDAS

st.subheader("Adicionar Nova Despesa")
with st.form("nova_despesa_form", clear_on_submit=True):
    col1, col2 = st.columns(2)
    with col1:
        valor = st.number_input("Valor (R$)", min_value=0.0, step=10.0, format="%.2f")
        descricao = st.text_input("Descrição do gasto")
    with col2:
        data = st.text_input("Data (DD/MM/AAAA)", placeholder="Ex: 18/05/2026")
        categoria = st.selectbox("Categoria", options=CATEGORIAS, format_func=lambda x: x.capitalize())
        repetir = st.checkbox("Repetir mês que vem?")

    cadastrar = st.form_submit_button("Adicionar Despesa")
    if cadastrar:
        try:
            if not descricao.strip():
                st.error("Por favor, digite uma descrição!")
            elif not data.strip():
                st.error("Por favor, informe a data!")
            elif valor <= 0:
                st.error("O valor precisa ser maior que zero!")
            else:
                nova = {
                    "valor": valor,
                    "descricao": descricao.strip(),
                    "data": data.strip(),
                    "categoria": categoria,
                    "repetir": repetir
                }
                st.session_state.despesas.append(nova)
                st.success("Despesa adicionada com sucesso!")
                st.rerun()
        except Exception as erro:
            exibir_erro_amigavel(erro, "inclusão da despesa")

if st.session_state.despesa_editando is not None:
    index_edit = st.session_state.despesa_editando
    if index_edit < len(st.session_state.despesas):
        des = st.session_state.despesas[index_edit]
        st.write("---")
        st.subheader(f"Editar Despesa: {des['descricao']}")

        with st.form("editar_despesa_form"):
            col1, col2 = st.columns(2)
            with col1:
                valor_edit = st.number_input("Valor (R$)", value=float(des["valor"]), min_value=0.0, step=10.0, format="%.2f")
                desc_edit = st.text_input("Descrição do gasto", value=des["descricao"])
            with col2:
                data_edit = st.text_input("Data (DD/MM/AAAA)", value=des["data"])
                
                # seleciona a categoria certa no selectbox
                cat_atual = des["categoria"]
                if cat_atual not in CATEGORIAS:
                    cat_atual = "outros"
                idx_cat = CATEGORIAS.index(cat_atual)
                categoria_edit = st.selectbox("Categoria", options=CATEGORIAS, index=idx_cat, format_func=lambda x: x.capitalize())
                repetir_edit = st.checkbox("Repetir mês que vem?", value=des.get("repetir", False))

            col_salvar, col_cancelar = st.columns(2)
            salvar = col_salvar.form_submit_button("Salvar Alterações")
            cancelar = col_cancelar.form_submit_button("Cancelar Edição")

            if salvar:
                try:
                    if not desc_edit.strip():
                        st.error("A descrição não pode ficar vazia!")
                    elif not data_edit.strip():
                        st.error("A data não pode ficar vazia!")
                    elif valor_edit <= 0:
                        st.error("O valor precisa ser maior que zero!")
                    else:
                        st.session_state.despesas[index_edit] = {
                            "valor": valor_edit,
                            "descricao": desc_edit.strip(),
                            "data": data_edit.strip(),
                            "categoria": categoria_edit,
                            "repetir": repetir_edit
                        }
                        st.session_state.despesa_editando = None
                        st.success("Alterações salvas!")
                        st.rerun()
                except Exception as erro:
                    exibir_erro_amigavel(erro, "edição da despesa")

            if cancelar:
                st.session_state.despesa_editando = None
                st.rerun()
    else:
        st.session_state.despesa_editando = None

st.write("---")
st.subheader("Lista de Despesas")

if not st.session_state.despesas:
    st.info("Nenhuma despesa cadastrada.")
else:
    total_despesas = sum(float(d["valor"]) for d in st.session_state.despesas)
    st.markdown(f"**Total acumulado:** R$ {total_despesas:,.2f}")

    for i, d in enumerate(st.session_state.despesas):
        repetir_str = " 🔄 *(Repete próximo mês)*" if d.get("repetir", False) else ""
        
        # Cria colunas para os dados e botoes de acao
        col_info, col_btn_edit, col_btn_del = st.columns([5, 1, 1])
        with col_info:
            st.markdown(f"**{d['descricao']}** - R$ {d['valor']:,.2f} em {data_exibicao} ({d['categoria'].capitalize()}){repetir_str}")
        with col_btn_edit:
            if st.button("Editar", key=f"edit_des_{i}"):
                st.session_state.despesa_editando = i
                st.rerun()
        with col_btn_del:
            if st.button("Excluir", key=f"del_des_{i}"):
                try:
                    st.session_state.despesas = TransacaoService.excluir("despesas", i)
                    if st.session_state.despesa_editando == i:
                        st.session_state.despesa_editando = None
                    st.success("Despesa excluída.")
                    st.rerun()
                except Exception as erro:
                    exibir_erro_amigavel(erro, "exclusão da despesa")
