import streamlit as st

st.title("Metas")

# Inicializa as metas na session se nao existirem
if "metas" not in st.session_state:
    st.session_state.metas = []

# Controla qual meta estamos editando
if "meta_editando" not in st.session_state:
    st.session_state.meta_editando = None

st.subheader("Adicionar Nova Meta")
with st.form("nova_meta_form", clear_on_submit=True):
    col1, col2 = st.columns(2)
    with col1:
        nome = st.text_input("Nome da Meta")
        valor_alvo = st.number_input("Valor Alvo (R$)", min_value=0.0, step=100.0, format="%.2f")
    with col2:
        montante_atual = st.number_input("Montante Atual (R$)", min_value=0.0, step=100.0, format="%.2f")
        prazo_meses = st.number_input("Prazo (Meses)", min_value=1, step=1)
    
    cadastrar = st.form_submit_button("Adicionar Meta")
    
    if cadastrar:
        if not nome.strip():
            st.error("Por favor, digite o nome da meta!")
        elif valor_alvo <= 0:
            st.error("O valor alvo precisa ser maior que zero!")
        elif montante_atual > valor_alvo:
            st.error("O montante atual não pode ser maior que o valor alvo!")
        else:
            nova = {
                "nome": nome.strip(),
                "valor_alvo": valor_alvo,
                "montante_atual": montante_atual,
                "prazo_meses": prazo_meses
            }
            st.session_state.metas.append(nova)
            st.success("Meta adicionada com sucesso!")
            st.rerun()

if st.session_state.meta_editando is not None:
    index_edit = st.session_state.meta_editando
    if index_edit < len(st.session_state.metas):
        meta = st.session_state.metas[index_edit]
        
        st.write("---")
        st.subheader(f"Editar Meta: {meta['nome']}")
        
        with st.form("editar_meta_form"):
            col1, col2 = st.columns(2)
            with col1:
                nome_edit = st.text_input("Nome da Meta", value=meta["nome"])
                valor_alvo_edit = st.number_input("Valor Alvo (R$)", value=float(meta["valor_alvo"]), min_value=0.0, step=100.0, format="%.2f")
            with col2:
                montante_atual_edit = st.number_input("Montante Atual (R$)", value=float(meta.get("montante_atual", meta.get("valor_atual", 0.0))), min_value=0.0, step=100.0, format="%.2f")
                prazo_meses_edit = st.number_input("Prazo (Meses)", value=int(meta["prazo_meses"]), min_value=1, step=1)
                
            salvar = st.form_submit_button("Salvar Alterações")
            cancelar = st.form_submit_button("Cancelar Edição")
            
            if salvar:
                if not nome_edit.strip():
                    st.error("O nome da meta não pode ficar vazio!")
                elif valor_alvo_edit <= 0:
                    st.error("O valor alvo precisa ser maior que zero!")
                elif montante_atual_edit > valor_alvo_edit:
                    st.error("O montante atual não pode ser maior que o valor alvo!")
                else:
                    st.session_state.metas[index_edit] = {
                        "nome": nome_edit.strip(),
                        "valor_alvo": valor_alvo_edit,
                        "montante_atual": montante_atual_edit,
                        "prazo_meses": prazo_meses_edit
                    }
                    st.session_state.meta_editando = None
                    st.success("Alterações salvas!")
                    st.rerun()
                    
            if cancelar:
                st.session_state.meta_editando = None
                st.rerun()

st.write("---")
st.subheader("Lista de Metas")

if len(st.session_state.metas) == 0:
    st.info("Nenhuma meta cadastrada.")
else:
    for i, m in enumerate(st.session_state.metas):
        montante_atual = m.get("montante_atual", m.get("valor_atual", 0.0))
        progresso = montante_atual / m["valor_alvo"] if m["valor_alvo"] > 0 else 0
        
        col_info, col_btn_edit, col_btn_del = st.columns([5, 1, 1])
        
        with col_info:
            st.markdown(f"**{m['nome']}** - Prazo: {m['prazo_meses']} meses")
            st.progress(min(progresso, 1.0), text=f"R$ {montante_atual:,.2f} / R$ {m['valor_alvo']:,.2f} ({progresso*100:.0f}%)")
            
            prazo = m['prazo_meses']
            if prazo < 12:
                sugestao = "Renda Fixa (Baixo Risco) - Foque em Tesouro Selic, CDBs com liquidez diária ou fundos DI para preservar seu capital no curto prazo."
            elif prazo <= 36:
                sugestao = "Carteira Híbrida (Médio Risco) - Combine Renda Fixa (LCI/LCA) com Fundos Imobiliários (FIIs) para buscar rentabilidade extra protegendo o principal."
            else:
                sugestao = "Carteira Diversificada (Risco Moderado/Alto) - Alocação em Ações, ETFs, FIIs e Tesouro IPCA para proteção contra inflação e ganhos compostos a longo prazo."
                
            st.info(f"🎯 **Recomendação de Ativos:** {sugestao}")
            
        with col_btn_edit:
            if st.button("Editar", key=f"edit_meta_{i}"):
                st.session_state.meta_editando = i
                st.rerun()
                
        with col_btn_del:
            if st.button("Excluir", key=f"del_meta_{i}"):
                st.session_state.metas.pop(i)
                if st.session_state.meta_editando == i:
                    st.session_state.meta_editando = None
                st.rerun()

st.write("---")
st.subheader("Previsão de Conclusão")

# Cálculo: "Se continuar assim, chegará lá em ..."
# Baseado no saldo disponível para aporte do mês atual
MES_ATUAL = 5
ANO_ATUAL = 2026

def filtrar_por_mes(lista, mes, ano):
    resultado = []
    for item in lista:
        if "data" in item:
            partes = item["data"].split("/")
            if len(partes) == 3 and int(partes[1]) == mes and int(partes[2]) == ano:
                resultado.append(item)
    return resultado

receitas_mes = filtrar_por_mes(st.session_state.receitas, MES_ATUAL, ANO_ATUAL)
despesas_mes = filtrar_por_mes(st.session_state.despesas, MES_ATUAL, ANO_ATUAL)

total_receitas = sum(r["valor"] for r in receitas_mes)
total_despesas = sum(d["valor"] for d in despesas_mes)
saldo = total_receitas - total_despesas
saldo_aporte = max(saldo * 0.8, 0)

total_restante = sum(m["valor_alvo"] - m.get("montante_atual", m.get("valor_atual", 0.0)) for m in st.session_state.metas)

if len(st.session_state.metas) > 0 and total_restante <= 0:
    st.success("🎉 Parabéns! Você já atingiu (ou tem recursos suficientes para) todas as suas metas atuais!")
elif len(st.session_state.metas) == 0:
    st.info("Nenhuma meta cadastrada no momento.")
elif saldo_aporte > 0:
    meses_necessarios = total_restante / saldo_aporte
    
    if meses_necessarios < 12:
        tempo_str = f"**{meses_necessarios:.1f} meses**"
    else:
        anos = int(meses_necessarios // 12)
        meses = int(meses_necessarios % 12)
        if meses > 0:
            tempo_str = f"**{anos} anos e {meses} meses**"
        else:
            tempo_str = f"**{anos} anos**"
            
    st.info(f"💡 Se continuar assim (guardando R$ {saldo_aporte:,.2f} por mês), chegará lá em {tempo_str}.")
else:
    st.warning("⚠️ Atualmente seu saldo para aporte está zerado ou negativo. Revise suas despesas para conseguir atingir suas metas!")
