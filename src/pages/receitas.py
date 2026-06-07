import datetime
import streamlit as st
from src.services.ui_helpers import exibir_erro_amigavel
from src.services.transacao_service import TransacaoService
st.title("Gerenciamento de Receitas")


try:
    st.session_state.receitas = TransacaoService.listar_dicts("receitas")
except Exception as erro:
    exibir_erro_amigavel(erro, "carga de receitas")
    st.session_state.receitas = st.session_state.get("receitas", [])

if "receita_editando" not in st.session_state:
    st.session_state.receita_editando = None

CATEGORIAS = ["geral", "salario", "trabalho", "freelance", "extra", "investimento", "outros"]

st.subheader("Adicionar Nova Receita")
with st.form("nova_receita_form", clear_on_submit=True, enter_to_submit=False):
    col1, col2 = st.columns(2)
    with col1:
        valor = st.number_input("Valor (R$)", min_value=0.0, step=10.0, format="%.2f")
        col_desc, col_rep = st.columns([3, 2])
        with col_desc:
            descricao = st.text_input("Descrição / Origem")
        with col_rep:
            st.markdown("<div style='margin-top: 35px;'></div>", unsafe_allow_html=True)
            repetir = st.checkbox("Repetir mês que vem?")
    with col2:
        data = st.date_input("Data", value=datetime.date.today(), format="DD/MM/YYYY")
        categoria = st.selectbox("Categoria", options=CATEGORIAS, format_func=lambda x: x.capitalize())

    cadastrar = st.form_submit_button("Adicionar Receita")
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
                    "fixa": False,
                    "repetir": repetir
                }
                st.session_state.receitas = TransacaoService.adicionar("receitas", **nova)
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

        with st.form("editar_receita_form", enter_to_submit=False):
            col1, col2 = st.columns(2)
            with col1:
                valor_edit = st.number_input("Valor (R$)", value=float(rec["valor"]), min_value=0.0, step=10.0, format="%.2f")
                desc_edit = st.text_input("Descrição / Origem", value=rec["descricao"])
            with col2:
                try:
                    if "-" in rec["data"]:
                        _data_edit_val = datetime.datetime.strptime(rec["data"], "%Y-%m-%d").date()
                    else:
                        _data_edit_val = datetime.datetime.strptime(rec["data"], "%d/%m/%Y").date()
                except Exception:
                    _data_edit_val = datetime.date.today()
                data_edit = st.date_input("Data", value=_data_edit_val, format="DD/MM/YYYY")
                
                cat_atual = rec.get("categoria", "geral")
                if cat_atual not in CATEGORIAS:
                    cat_atual = "outros"
                idx_cat = CATEGORIAS.index(cat_atual)
                categoria_edit = st.selectbox("Categoria", options=CATEGORIAS, index=idx_cat, format_func=lambda x: x.capitalize())
                
                repetir_edit = st.checkbox("Repetir mês que vem?", value=rec.get("repetir", False))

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
                            "fixa": rec.get("fixa", False),
                            "repetir": repetir_edit
                        }
                        st.session_state.receitas = TransacaoService.atualizar("receitas", index_edit, **dados_edit)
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

    grupos_receitas = {}
    def processar_item(r, index, is_duplicate=False):
        try:
            data_str = r.get("data", "")
            if "-" in data_str:
                partes = data_str.split("-")
                ano = int(partes[0])
                mes = int(partes[1])
            else:
                partes = data_str.split("/")
                mes = int(partes[1])
                ano = int(partes[2])
                
            if is_duplicate:
                mes += 1
                if mes > 12:
                    mes = 1
                    ano += 1
            chave_mes = f"{mes:02d}/{ano}"
            ordem_mes = (ano, mes)
        except Exception:
            chave_mes = "Sem Data"
            ordem_mes = (0, 0)
            
        cat = r.get("categoria", "Outros").capitalize()

        if chave_mes not in grupos_receitas:
            grupos_receitas[chave_mes] = {"ordem": ordem_mes, "total": 0.0, "categorias": {}}
        
        if cat not in grupos_receitas[chave_mes]["categorias"]:
            grupos_receitas[chave_mes]["categorias"][cat] = {"total": 0.0, "itens": []}
            
        grupos_receitas[chave_mes]["categorias"][cat]["itens"].append((index, r, is_duplicate))
        grupos_receitas[chave_mes]["categorias"][cat]["total"] += float(r["valor"])
        grupos_receitas[chave_mes]["total"] += float(r["valor"])

    for i, r in enumerate(st.session_state.receitas):
        processar_item(r, i, is_duplicate=False)
        if r.get("repetir", False):
            processar_item(r, i, is_duplicate=True)

    chaves_ordenadas = sorted(grupos_receitas.keys(), key=lambda k: grupos_receitas[k]["ordem"], reverse=True)

    for idx_chave, chave_mes in enumerate(chaves_ordenadas):
        grupo_mes = grupos_receitas[chave_mes]
        expandir_mes = True if idx_chave == 0 else False
        with st.expander(f"Mês/Ano: {chave_mes} - Total do mês: R$ {grupo_mes['total']:,.2f}", expanded=expandir_mes):
            
            cats_ordenadas = sorted(grupo_mes["categorias"].keys())
            for cat in cats_ordenadas:
                grupo_cat = grupo_mes["categorias"][cat]
                st.markdown(f"**Categoria: {cat}** - Subtotal: R$ {grupo_cat['total']:,.2f}")
                
                for i, r, is_dup in grupo_cat["itens"]:
                    if is_dup:
                        repetir_str = " *(Repetido do mês anterior)*"
                    else:
                        repetir_str = " *(Repete próximo mês)*" if r.get("repetir", False) else ""
                    
                    col_info, col_btn_edit, col_btn_del = st.columns([5, 1, 1])
                    with col_info:
                        data_exibicao = r.get('data', '')
                        if "-" in data_exibicao and len(data_exibicao) >= 10:
                            data_exibicao = f"{data_exibicao[8:10]}/{data_exibicao[5:7]}/{data_exibicao[0:4]}"
                        st.markdown(f"↳ {r['descricao']} - R$ {r['valor']:,.2f} em {data_exibicao}{repetir_str}")
                    with col_btn_edit:
                        if st.button("Editar", key=f"edit_rec_{i}_{is_dup}"):
                            st.session_state.receita_editando = i
                            st.rerun()
                    with col_btn_del:
                        if st.button("Excluir", key=f"del_rec_{i}_{is_dup}"):
                            try:
                                st.session_state.receitas = TransacaoService.excluir("receitas", i)
                                if st.session_state.receita_editando == i:
                                    st.session_state.receita_editando = None
                                st.success("Receita excluída.")
                                st.rerun()
                            except Exception as erro:
                                exibir_erro_amigavel(erro, "exclusão da receita")
