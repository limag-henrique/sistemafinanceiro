import streamlit as st
import datetime

st.title("Gerenciamento de Despesas")

# inicializa as despesas na session se nao existirem
if "despesas" not in st.session_state:
    st.session_state.despesas = []

# controla qual despesa estamos editando (guarda o indice)
if "despesa_editando" not in st.session_state:
    st.session_state.despesa_editando = None

CATEGORIAS = ["essencial", "lazer", "educação", "outros"]

# Formulario para cadastrar uma nova despesa
st.subheader("Adicionar Nova Despesa")
with st.form("nova_despesa_form", clear_on_submit=True):
    col1, col2 = st.columns(2)
    with col1:
        valor = st.number_input("Valor (R$)", min_value=0.0, step=10.0, format="%.2f")
        descricao = st.text_input("Descrição do gasto")
    with col2:
        data = st.date_input("Data", value=datetime.date.today(), format="DD/MM/YYYY")
        categoria = st.selectbox("Categoria", options=CATEGORIAS, format_func=lambda x: x.capitalize())
        repetir = st.checkbox("Repetir mês que vem?")
        
    cadastrar = st.form_submit_button("Adicionar Despesa")
    
    if cadastrar:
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
                "data": data.strftime("%d/%m/%Y"),
                "categoria": categoria,
                "repetir": repetir
            }
            st.session_state.despesas.append(nova)
            st.success("Despesa adicionada com sucesso!")
            st.rerun()

# Se tiver alguma despesa sendo editada, mostra o formulario de edicao
if st.session_state.despesa_editando is not None:
    index_edit = st.session_state.despesa_editando
    # verifica se o indice ainda e valido
    if index_edit < len(st.session_state.despesas):
        des = st.session_state.despesas[index_edit]
        
        st.write("---")
        st.subheader(f"Editar Despesa: {des['descricao']}")
        
        with st.form("editar_despesa_form"):
            col1, col2 = st.columns(2)
            with col1:
                valor_edit = st.number_input("Valor (R$)", value=des["valor"], min_value=0.0, step=10.0, format="%.2f")
                desc_edit = st.text_input("Descrição do gasto", value=des["descricao"])
            with col2:
                try:
                    data_edit_default = datetime.datetime.strptime(des["data"], "%d/%m/%Y").date()
                except (ValueError, TypeError):
                    data_edit_default = datetime.date.today()
                data_edit = st.date_input("Data", value=data_edit_default, format="DD/MM/YYYY")
                
                # seleciona a categoria certa no selectbox
                cat_atual = des["categoria"]
                if cat_atual not in CATEGORIAS:
                    cat_atual = "outros"
                idx_cat = CATEGORIAS.index(cat_atual)
                categoria_edit = st.selectbox("Categoria", options=CATEGORIAS, index=idx_cat, format_func=lambda x: x.capitalize())
                repetir_edit = st.checkbox("Repetir mês que vem?", value=des.get("repetir", False))
                
            salvar = st.form_submit_button("Salvar Alterações")
            cancelar = st.form_submit_button("Cancelar Edição")
            
            if salvar:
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
                        "data": data_edit.strftime("%d/%m/%Y"),
                        "categoria": categoria_edit,
                        "repetir": repetir_edit
                    }
                    st.session_state.despesa_editando = None
                    st.success("Alterações salvas!")
                    st.rerun()
                    
            if cancelar:
                st.session_state.despesa_editando = None
                st.rerun()

st.write("---")
st.subheader("Lista de Despesas")

if len(st.session_state.despesas) == 0:
    st.info("Nenhuma despesa cadastrada.")
else:
    # Mostra o total geral
    total_despesas = sum(d["valor"] for d in st.session_state.despesas)
    st.markdown(f"**Total acumulado:** R$ {total_despesas:,.2f}")
    
    # Lista cada despesa com botoes de acao
    for i, d in enumerate(st.session_state.despesas):
        repetir_str = ""
        
        # Cria colunas para os dados e botoes de acao
        col_info, col_btn_edit, col_btn_del = st.columns([5, 1, 1])
        
        with col_info:
            st.markdown(f"**{d['descricao']}** - R$ {d['valor']:,.2f} em {d['data']} ({d['categoria'].capitalize()}){repetir_str}")
            
        with col_btn_edit:
            if st.button("Editar", key=f"edit_des_{i}"):
                st.session_state.despesa_editando = i
                st.rerun()
                
        with col_btn_del:
            if st.button("Excluir", key=f"del_des_{i}"):
                st.session_state.despesas.pop(i)
                # se era a que estava editando, limpa a edicao
                if st.session_state.despesa_editando == i:
                    st.session_state.despesa_editando = None
                st.rerun()
