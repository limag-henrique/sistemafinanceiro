import streamlit as st
import datetime

st.title("Gerenciamento de Receitas")

# inicializa as receitas na session se nao existirem
if "receitas" not in st.session_state:
    st.session_state.receitas = []

# controla qual receita estamos editando (guarda o indice)
if "receita_editando" not in st.session_state:
    st.session_state.receita_editando = None

# Formulario para adicionar uma nova receita
st.subheader("Adicionar Nova Receita")
with st.form("nova_receita_form", clear_on_submit=True):
    col1, col2 = st.columns(2)
    with col1:
        valor = st.number_input("Valor (R$)", min_value=0.0, step=10.0, format="%.2f")
        descricao = st.text_input("Descrição / Origem")
    with col2:
        data = st.date_input("Data", value=datetime.date.today(), format="DD/MM/YYYY")
        fixa = st.selectbox("Tipo de Receita", options=[True, False], format_func=lambda x: "Fixa" if x else "Variável")
        repetir = st.checkbox("Repetir mês que vem?")
    
    cadastrar = st.form_submit_button("Adicionar Receita")
    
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
                "fixa": fixa,
                "repetir": repetir
            }
            st.session_state.receitas.append(nova)
            st.success("Receita adicionada com sucesso!")
            st.rerun()

# Se tiver alguma receita sendo editada, mostra o formulario de edicao
if st.session_state.receita_editando is not None:
    index_edit = st.session_state.receita_editando
    # verifica se o indice ainda e valido
    if index_edit < len(st.session_state.receitas):
        rec = st.session_state.receitas[index_edit]
        
        st.write("---")
        st.subheader(f"Editar Receita: {rec['descricao']}")
        
        with st.form("editar_receita_form"):
            col1, col2 = st.columns(2)
            with col1:
                valor_edit = st.number_input("Valor (R$)", value=rec["valor"], min_value=0.0, step=10.0, format="%.2f")
                desc_edit = st.text_input("Descrição / Origem", value=rec["descricao"])
            with col2:
                try:
                    data_edit_default = datetime.datetime.strptime(rec["data"], "%d/%m/%Y").date()
                except (ValueError, TypeError):
                    data_edit_default = datetime.date.today()
                data_edit = st.date_input("Data", value=data_edit_default, format="DD/MM/YYYY")
                fixa_edit = st.selectbox("Tipo de Receita", options=[True, False], index=0 if rec.get("fixa", False) else 1, format_func=lambda x: "Fixa" if x else "Variável")
                repetir_edit = st.checkbox("Repetir mês que vem?", value=rec.get("repetir", False))
                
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
                    st.session_state.receitas[index_edit] = {
                        "valor": valor_edit,
                        "descricao": desc_edit.strip(),
                        "data": data_edit.strftime("%d/%m/%Y"),
                        "fixa": fixa_edit,
                        "repetir": repetir_edit
                    }
                    st.session_state.receita_editando = None
                    st.success("Alterações salvas!")
                    st.rerun()
                    
            if cancelar:
                st.session_state.receita_editando = None
                st.rerun()

st.write("---")
st.subheader("Lista de Receitas")

if len(st.session_state.receitas) == 0:
    st.info("Nenhuma receita cadastrada.")
else:
    # Mostra o total geral
    total_receitas = sum(r["valor"] for r in st.session_state.receitas)
    st.markdown(f"**Total acumulado:** R$ {total_receitas:,.2f}")
    
    # Lista cada receita com botoes de acao
    for i, r in enumerate(st.session_state.receitas):
        tipo_str = "Fixa" if r.get("fixa", False) else "Variável"
        repetir_str = ""
        
        # Cria colunas para os dados e botoes de acao
        col_info, col_btn_edit, col_btn_del = st.columns([5, 1, 1])
        
        with col_info:
            st.markdown(f"**{r['descricao']}** - R$ {r['valor']:,.2f} em {r['data']} ({tipo_str}){repetir_str}")
            
        with col_btn_edit:
            if st.button("Editar", key=f"edit_rec_{i}"):
                st.session_state.receita_editando = i
                st.rerun()
                
        with col_btn_del:
            if st.button("Excluir", key=f"del_rec_{i}"):
                st.session_state.receitas.pop(i)
                # se era a que estava editando, limpa a edicao
                if st.session_state.receita_editando == i:
                    st.session_state.receita_editando = None
                st.rerun()
