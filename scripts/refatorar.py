import sys

def rewrite_investimentos():
    with open('src/pages/investimentos.py', 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    out_lines = []
    i = 0
    while i < len(lines):
        line = lines[i]
        
        # Look for the start of the "Fazer Novo Aporte" section
        if "st.markdown(\"#### Fazer Novo Aporte\")" in line and "with st.container():" in lines[i-1]:
            # Remove the "with st.container():"
            out_lines.pop()
            
            # Insert the action buttons
            indent = "            "
            out_lines.append(f"{indent}# ─── Edição Condicional ───\n")
            out_lines.append(f"{indent}col_b1, col_b2, col_b3 = st.columns(3)\n")
            out_lines.append(f"{indent}with col_b1:\n")
            out_lines.append(f"{indent}    btn_ap = st.button(\"Fazer novo aporte\", key=f\"btn_ap_{{i}}\", use_container_width=True)\n")
            out_lines.append(f"{indent}with col_b2:\n")
            out_lines.append(f"{indent}    btn_ed = st.button(\"Editar Investimento\", key=f\"btn_ed_{{i}}\", use_container_width=True)\n")
            out_lines.append(f"{indent}with col_b3:\n")
            out_lines.append(f"{indent}    btn_vd = st.button(\"Vender\", key=f\"btn_vd_{{i}}\", use_container_width=True)\n\n")
            out_lines.append(f"{indent}if btn_ap: st.session_state[f\"acao_inv_{{i}}\"] = \"aporte\"; st.rerun()\n")
            out_lines.append(f"{indent}if btn_ed: st.session_state[f\"acao_inv_{{i}}\"] = \"editar\"; st.rerun()\n")
            out_lines.append(f"{indent}if btn_vd: st.session_state[f\"acao_inv_{{i}}\"] = \"vender\"; st.rerun()\n\n")
            out_lines.append(f"{indent}acao_atual = st.session_state.get(f\"acao_inv_{{i}}\", None)\n\n")
            
            # Now output the "Fazer Novo Aporte" block conditionally
            out_lines.append(f"{indent}if acao_atual == \"aporte\":\n")
            out_lines.append(f"{indent}    st.markdown(\"#### Fazer Novo Aporte\")\n")
            i += 1
            
            # Consume everything until the divider before "Editar Investimento"
            while i < len(lines):
                curr_line = lines[i]
                if "st.markdown(\"---\")" in curr_line and "#### Editar Investimento" in lines[i+2]:
                    # We found the end of the aporte section
                    # Don't output the divider
                    i += 1 # skip empty line
                    i += 1 # skip "st.markdown("#### Editar Investimento")"
                    i += 1 # skip "with st.form("
                    break
                else:
                    # increase indentation
                    if curr_line.strip():
                        out_lines.append("    " + curr_line)
                    else:
                        out_lines.append(curr_line)
                i += 1
                
            # Now we are at the start of Editar Investimento. We want to combine both Editar and Vender
            # in the "editar" and "vender" blocks. The simplest way is to wrap the existing form
            # in `elif acao_atual in ["editar", "vender"]:` and hide parts depending on the action.
            
            out_lines.append(f"\n{indent}elif acao_atual in [\"editar\", \"vender\"]:\n")
            out_lines.append(f"{indent}    st.markdown(\"#### \" + (\"Editar Investimento\" if acao_atual == \"editar\" else \"Vender Investimento\"))\n")
            
            form_def_line = lines[i-1]
            out_lines.append("    " + form_def_line)
            
            # Consume until the end
            continue
            
        # Add the date input fix for the edit form
        if 'nova_data = col_data.text_input("Data de Compra (DD/MM/YYYY)"' in line:
            line = line.replace('text_input(', 'date_input(').replace(')', ', format="DD/MM/YYYY")')
            
        if 'nova_data_venda = col_venda1.text_input("Data de Venda (DD/MM/YYYY)"' in line:
            line = line.replace('text_input(', 'date_input(').replace(')', ', format="DD/MM/YYYY")')
            
        out_lines.append(line)
        i += 1

    with open('src/pages/investimentos.py', 'w', encoding='utf-8') as f:
        f.writelines(out_lines)
        
rewrite_investimentos()
