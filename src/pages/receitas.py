"""@file src/pages/receitas.py
Interface Streamlit para cadastro, edição e visualização de receitas.
"""

import datetime
import streamlit as st
from src.services.ui_helpers import exibir_erro_amigavel, feedback_sucesso
from src.services.transacao_service import TransacaoService
st.title("Gerenciamento de Receitas")


try:
    st.session_state.receitas = TransacaoService.listar_dicts("receitas")
except Exception as erro:
    import traceback
    traceback.print_exc()
    exibir_erro_amigavel(erro, "carga de receitas")
    st.session_state.receitas = st.session_state.get("receitas", [])

if "receita_editando" not in st.session_state:
    st.session_state.receita_editando = None

CATEGORIAS = ["geral", "salario", "trabalho", "freelance", "extra", "investimento", "outros"]

st.subheader("Adicionar Nova Receita")
if "form_key_receita" not in st.session_state:
    st.session_state.form_key_receita = 0

def clear_form_receita():
    st.session_state.form_key_receita += 1

key_prefix = f"rec_{st.session_state.form_key_receita}"

with st.container():
    col_desc, col_rep, col_qtd = st.columns([2, 1, 1], vertical_alignment="center")
    with col_desc:
        descricao = st.text_input("Descrição / Origem", key=f"{key_prefix}_desc")
    with col_rep:
        repetir = st.checkbox("Repetir lançamento?", key=f"{key_prefix}_repetir")
    with col_qtd:
        if repetir:
            repeticoes = st.number_input("Quantas vezes?", min_value=1, step=1, value=1, key=f"{key_prefix}_repeticoes")
        else:
            repeticoes = 1

    col_val, col_data, col_cat = st.columns(3)
    with col_val:
        valor = st.number_input("Valor (R$)", min_value=0.0, step=10.0, format="%.2f", key=f"{key_prefix}_valor")
    with col_data:
        data = st.date_input("Data", value=datetime.date.today(), format="DD/MM/YYYY", key=f"{key_prefix}_data")
    with col_cat:
        categoria = st.selectbox("Categoria", options=CATEGORIAS, format_func=lambda x: x.capitalize(), key=f"{key_prefix}_cat")

    cadastrar = st.button("Adicionar Receita")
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
                    "repetir": repetir,
                    "repeticoes": repeticoes
                }
                st.session_state.receitas = TransacaoService.adicionar("receitas", **nova)
                feedback_sucesso("Receita adicionada com sucesso!")
                clear_form_receita()
                st.rerun()
        except Exception as erro:
            import traceback
            traceback.print_exc()
            exibir_erro_amigavel(erro, "inclusão da receita")

if st.session_state.receita_editando is not None:
    index_edit = st.session_state.receita_editando
    if index_edit < len(st.session_state.receitas):
        rec = st.session_state.receitas[index_edit]
        st.write("---")
        st.subheader(f"Editar Receita: {rec['descricao']}")

        with st.container():
            col_desc, col_rep, col_qtd = st.columns([2, 1, 1], vertical_alignment="center")
            with col_desc:
                desc_edit = st.text_input("Descrição / Origem", value=rec["descricao"], key="edit_desc_rec")
            with col_rep:
                repetir_edit = st.checkbox("Repetir mês que vem?", value=rec.get("repetir", False), key="edit_repetir_rec")
            with col_qtd:
                if repetir_edit:
                    repeticoes_edit = st.number_input("Quantas vezes?", min_value=1, step=1, value=rec.get("repeticoes", 1), key="edit_repeticoes_rec")
                else:
                    repeticoes_edit = 1

            col_val, col_data, col_cat = st.columns(3)
            with col_val:
                valor_edit = st.number_input("Valor (R$)", value=float(rec["valor"]), min_value=0.0, step=10.0, format="%.2f", key="edit_valor_rec")
            with col_data:
                try:
                    if "-" in rec["data"]:
                        _data_edit_val = datetime.datetime.strptime(rec["data"], "%Y-%m-%d").date()
                    else:
                        _data_edit_val = datetime.datetime.strptime(rec["data"], "%d/%m/%Y").date()
                except (ValueError, TypeError):
                    _data_edit_val = datetime.date.today()
                data_edit = st.date_input("Data", value=_data_edit_val, format="DD/MM/YYYY", key="edit_data_rec")
            with col_cat:
                cat_atual = rec.get("categoria", "geral")
                if cat_atual not in CATEGORIAS:
                    cat_atual = "outros"
                idx_cat = CATEGORIAS.index(cat_atual)
                categoria_edit = st.selectbox("Categoria", options=CATEGORIAS, index=idx_cat, format_func=lambda x: x.capitalize(), key="edit_cat_rec")

            col_salvar, col_cancelar = st.columns(2)
            salvar = col_salvar.button("Salvar Alterações", key="btn_salvar_edit_rec")
            cancelar = col_cancelar.button("Cancelar Edição", key="btn_cancelar_edit_rec")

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
                            "repetir": repetir_edit,
                            "repeticoes": repeticoes_edit
                        }
                        st.session_state.receitas = TransacaoService.atualizar("receitas", index_edit, **dados_edit)
                        st.session_state.receita_editando = None
                        feedback_sucesso("Alterações salvas!")
                        st.rerun()
                except Exception as erro:
                    import traceback
                    traceback.print_exc()
                    exibir_erro_amigavel(erro, "edição da receita")

            if cancelar:
                st.session_state.receita_editando = None
                st.rerun()
    else:
        st.session_state.receita_editando = None

st.write("---")
st.subheader("Lista de Receitas")

if not st.session_state.receitas:
    st.success("Nenhuma receita cadastrada.")
else:
    total_receitas = sum(float(r["valor"]) for r in st.session_state.receitas)
    st.markdown(f"**Total acumulado:** R$ {total_receitas:,.2f}")

    grupos_receitas = {}
    def processar_item(r, index, meses_add=0):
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
                
            if meses_add > 0:
                mes += meses_add
                while mes > 12:
                    mes -= 12
                    ano += 1
            meses_nomes = {1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril", 5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto", 9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro"}
            nome_mes = meses_nomes.get(mes, str(mes).zfill(2))
            chave_mes = f"{nome_mes}/{ano}"
            ordem_mes = (ano, mes)
        except (ValueError, TypeError, IndexError):
            chave_mes = "Sem Data"
            ordem_mes = (0, 0)
            
        cat = r.get("categoria", "Outros").capitalize()

        if chave_mes not in grupos_receitas:
            grupos_receitas[chave_mes] = {"ordem": ordem_mes, "total": 0.0, "categorias": {}}
        
        if cat not in grupos_receitas[chave_mes]["categorias"]:
            grupos_receitas[chave_mes]["categorias"][cat] = {"total": 0.0, "itens": []}
            
        grupos_receitas[chave_mes]["categorias"][cat]["itens"].append((index, r, meses_add))
        grupos_receitas[chave_mes]["categorias"][cat]["total"] += float(r["valor"])
        grupos_receitas[chave_mes]["total"] += float(r["valor"])

    for i, r in enumerate(st.session_state.receitas):
        processar_item(r, i, meses_add=0)
        if r.get("repetir", False):
            qtd_rep = r.get("repeticoes", 1)
            for m in range(1, qtd_rep + 1):
                processar_item(r, i, meses_add=m)

    chaves_ordenadas = sorted(grupos_receitas.keys(), key=lambda k: grupos_receitas[k]["ordem"], reverse=True)

    for idx_chave, chave_mes in enumerate(chaves_ordenadas):
        grupo_mes = grupos_receitas[chave_mes]
        expandir_mes = True if idx_chave == 0 else False
        with st.expander(f"{chave_mes} - R$ {grupo_mes['total']:,.2f}", expanded=expandir_mes):
            
            cats_ordenadas = sorted(grupo_mes["categorias"].keys())
            for cat in cats_ordenadas:
                grupo_cat = grupo_mes["categorias"][cat]
                st.markdown(f"**Categoria: {cat}** - Subtotal: R$ {grupo_cat['total']:,.2f}")
                
                for i, r, meses_add in grupo_cat["itens"]:
                    if meses_add > 0:
                        qtd_rep = r.get('repeticoes', 1)
                        repetir_str = f" *(Repetição {meses_add}/{qtd_rep})*"
                    else:
                        qtd = r.get("repeticoes", 1) if r.get("repetir", False) else 0
                        repetir_str = f" *(Repete por {qtd} meses)*" if qtd > 0 else ""
                    
                    col_info, col_btn_edit, col_btn_del = st.columns([5, 1, 1])
                    with col_info:
                        data_exibicao = r.get('data', '')
                        if "-" in data_exibicao and len(data_exibicao) >= 10:
                            data_exibicao = f"{data_exibicao[8:10]}/{data_exibicao[5:7]}/{data_exibicao[0:4]}"
                        st.markdown(f"↳ {r['descricao']} - R$ {r['valor']:,.2f} em {data_exibicao}{repetir_str}")
                    with col_btn_edit:
                        if st.button("Editar", key=f"edit_rec_{i}_{meses_add}"):
                            st.session_state.receita_editando = i
                            st.rerun()
                    with col_btn_del:
                        if st.button("Excluir", key=f"del_rec_{i}_{meses_add}"):
                            try:
                                st.session_state.receitas = TransacaoService.excluir("receitas", i)
                                if st.session_state.receita_editando == i:
                                    st.session_state.receita_editando = None
                                feedback_sucesso("Receita excluída.")
                                st.rerun()
                            except Exception as erro:
                                import traceback
                                traceback.print_exc()
                                exibir_erro_amigavel(erro, "exclusão da receita")
