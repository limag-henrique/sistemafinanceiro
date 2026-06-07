import datetime
import streamlit as st
from src.services.ui_helpers import exibir_erro_amigavel
from src.services.transacao_service import TransacaoService
from src.models.despesa import Despesa
st.title("Gerenciamento de Despesas")


try:
    st.session_state.despesas = TransacaoService.listar_dicts("despesas")
except Exception as erro:
    exibir_erro_amigavel(erro, "carga de despesas")
    st.session_state.despesas = st.session_state.get("despesas", [])

if "despesa_editando" not in st.session_state:
    st.session_state.despesa_editando = None

CATEGORIAS = Despesa.CATEGORIAS_VALIDAS

st.subheader("Adicionar Nova Despesa")
with st.form("nova_despesa_form", clear_on_submit=True, enter_to_submit=False):
    col1, col2 = st.columns(2)
    with col1:
        valor = st.number_input("Valor (R$)", min_value=0.0, step=10.0, format="%.2f")
        descricao = st.text_input("Descrição do gasto")
    with col2:
        data = st.date_input("Data", value=datetime.date.today(), format="DD/MM/YYYY")
        categoria = st.selectbox("Categoria", options=CATEGORIAS, format_func=lambda x: x.capitalize())
        repetir = st.checkbox("Repetir mês que vem?")
        repeticoes = 1
        if repetir:
            repeticoes = st.number_input("Quantas vezes repetir?", min_value=1, step=1, value=1)

    cadastrar = st.form_submit_button("Adicionar Despesa")
    if cadastrar:
        try:
            if not descricao.strip():
                st.error("Por favor, digite uma descrição!")
            elif not data:
                st.error("Por favor, informe a data!")
            elif valor <= 0:
                st.error("O valor precisa ser maior que zero!")
            else:
                nova = {
                    "valor": valor,
                    "descricao": descricao.strip(),
                    "data": data.strftime("%d/%m/%Y"),
                    "categoria": categoria,
                    "repetir": repetir,
                    "repeticoes": repeticoes
                }
                st.session_state.despesas = TransacaoService.adicionar("despesas", **nova)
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

        with st.form("editar_despesa_form", enter_to_submit=False):
            col1, col2 = st.columns(2)
            with col1:
                valor_edit = st.number_input("Valor (R$)", value=float(des["valor"]), min_value=0.0, step=10.0, format="%.2f")
                desc_edit = st.text_input("Descrição do gasto", value=des["descricao"])
            with col2:
                try:
                    if "-" in des["data"]:
                        _data_edit_val = datetime.datetime.strptime(des["data"], "%Y-%m-%d").date()
                    else:
                        _data_edit_val = datetime.datetime.strptime(des["data"], "%d/%m/%Y").date()
                except Exception:
                    _data_edit_val = datetime.date.today()
                data_edit = st.date_input("Data", value=_data_edit_val, format="DD/MM/YYYY")
                
                # seleciona a categoria certa no selectbox
                cat_atual = des["categoria"]
                if cat_atual not in CATEGORIAS:
                    cat_atual = "outros"
                idx_cat = CATEGORIAS.index(cat_atual)
                categoria_edit = st.selectbox("Categoria", options=CATEGORIAS, index=idx_cat, format_func=lambda x: x.capitalize())
                repetir_edit = st.checkbox("Repetir mês que vem?", value=des.get("repetir", False))
                repeticoes_edit = 1
                if repetir_edit:
                    repeticoes_edit = st.number_input("Quantas vezes repetir?", min_value=1, step=1, value=des.get("repeticoes", 1))

            col_salvar, col_cancelar = st.columns(2)
            salvar = col_salvar.form_submit_button("Salvar Alterações")
            cancelar = col_cancelar.form_submit_button("Cancelar Edição")

            if salvar:
                try:
                    if not desc_edit.strip():
                        st.error("A descrição não pode ficar vazia!")
                    elif not data_edit:
                        st.error("A data não pode ficar vazia!")
                    elif valor_edit <= 0:
                        st.error("O valor precisa ser maior que zero!")
                    else:
                        dados_edit = {
                            "valor": valor_edit,
                            "descricao": desc_edit.strip(),
                            "data": data_edit.strftime("%d/%m/%Y"),
                            "categoria": categoria_edit,
                            "repetir": repetir_edit,
                            "repeticoes": repeticoes_edit
                        }
                        st.session_state.despesas = TransacaoService.atualizar("despesas", index_edit, **dados_edit)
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

    grupos_despesas = {}
    def processar_item(d, index, meses_add=0):
        try:
            data_str = d.get("data", "")
            if "-" in data_str:
                partes = data_str.split("-")
                ano = int(partes[0])
                mes = int(partes[1])
            else:
                partes = data_str.split("/")
                mes = int(partes[1])
                ano = int(partes[2])
                
            if meses_add > 0:
                mes += meses_add
                while mes > 12:
                    mes -= 12
                    ano += 1
            chave_mes = f"{mes:02d}/{ano}"
            ordem_mes = (ano, mes)
        except Exception:
            chave_mes = "Sem Data"
            ordem_mes = (0, 0)
            
        cat = d.get("categoria", "Outros").capitalize()

        if chave_mes not in grupos_despesas:
            grupos_despesas[chave_mes] = {"ordem": ordem_mes, "total": 0.0, "categorias": {}}
        
        if cat not in grupos_despesas[chave_mes]["categorias"]:
            grupos_despesas[chave_mes]["categorias"][cat] = {"total": 0.0, "itens": []}
            
        grupos_despesas[chave_mes]["categorias"][cat]["itens"].append((index, d, meses_add))
        grupos_despesas[chave_mes]["categorias"][cat]["total"] += float(d["valor"])
        grupos_despesas[chave_mes]["total"] += float(d["valor"])

    for i, d in enumerate(st.session_state.despesas):
        processar_item(d, i, meses_add=0)
        if d.get("repetir", False):
            qtd_rep = d.get("repeticoes", 1)
            for m in range(1, qtd_rep + 1):
                processar_item(d, i, meses_add=m)

    chaves_ordenadas = sorted(grupos_despesas.keys(), key=lambda k: grupos_despesas[k]["ordem"], reverse=True)

    for idx_chave, chave_mes in enumerate(chaves_ordenadas):
        grupo_mes = grupos_despesas[chave_mes]
        expandir_mes = True if idx_chave == 0 else False
        with st.expander(f"Mês/Ano: {chave_mes} - Total do mês: R$ {grupo_mes['total']:,.2f}", expanded=expandir_mes):
            
            cats_ordenadas = sorted(grupo_mes["categorias"].keys())
            for cat in cats_ordenadas:
                grupo_cat = grupo_mes["categorias"][cat]
                st.markdown(f"**Categoria: {cat}** - Subtotal: R$ {grupo_cat['total']:,.2f}")
                
                for i, d, meses_add in grupo_cat["itens"]:
                    if meses_add > 0:
                        qtd_rep = d.get('repeticoes', 1)
                        repetir_str = f" *(Repetição {meses_add}/{qtd_rep})*"
                    else:
                        qtd = d.get("repeticoes", 1) if d.get("repetir", False) else 0
                        repetir_str = f" *(Repete por {qtd} meses)*" if qtd > 0 else ""
                    
                    col_info, col_btn_edit, col_btn_del = st.columns([5, 1, 1])
                    with col_info:
                        data_exibicao = d.get('data', '')
                        if "-" in data_exibicao and len(data_exibicao) >= 10:
                            data_exibicao = f"{data_exibicao[8:10]}/{data_exibicao[5:7]}/{data_exibicao[0:4]}"
                        st.markdown(f"↳ {d['descricao']} - R$ {d['valor']:,.2f} em {data_exibicao}{repetir_str}")
                    with col_btn_edit:
                        if st.button("Editar", key=f"edit_des_{i}_{meses_add}"):
                            st.session_state.despesa_editando = i
                            st.rerun()
                    with col_btn_del:
                        if st.button("Excluir", key=f"del_des_{i}_{meses_add}"):
                            try:
                                st.session_state.despesas = TransacaoService.excluir("despesas", i)
                                if st.session_state.despesa_editando == i:
                                    st.session_state.despesa_editando = None
                                st.success("Despesa excluída.")
                                st.rerun()
                            except Exception as erro:
                                exibir_erro_amigavel(erro, "exclusão da despesa")
