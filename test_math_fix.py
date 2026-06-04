import json
import pandas as pd

with open('c:/Users/Henrique Lima/Desktop/PDS/TP/sistemafinanceiro/src/data/usuarios_dados/rick/investimentos.json', 'r') as f:
    investimentos = json.load(f)

def normalizar_investimento(item) -> dict:
    dados = item.to_dict() if hasattr(item, "to_dict") else dict(item)
    dados.setdefault("nome", dados.get("ticker", "Ativo"))
    dados.setdefault("tipo", "Outro")
    dados.setdefault("quantidade", 0.0)
    dados.setdefault("preco_compra", 0.0)
    dados.setdefault("valor_investido", float(dados.get("quantidade", 0) or 0) * float(dados.get("preco_compra", 0) or 0))
    dados.setdefault("data_compra", "")
    dados.setdefault("plataforma", "Não informada")
    dados.setdefault("status", "Ativo")
    dados.setdefault("operacao_usd", False)
    dados.setdefault("is_custom", False)
    return dados

investimentos_dicts = [normalizar_investimento(inv) for inv in investimentos]
df_inv = pd.DataFrame(investimentos_dicts)

precos = {"BRL=X": 5.0}

_total_brl_conversoes = 0.0
_total_usd_conversoes = 0.0
for inv in investimentos_dicts:
    if (inv.get("operacao_usd") and 
            (inv.get("tipo", "").lower() == "moeda" or inv.get("nome", "") == "USD")):
        vi = float(inv.get("valor_investido", 0) or 0)
        qtd_usd = float(inv.get("quantidade", 0) or 0)
        _total_brl_conversoes += vi
        _total_usd_conversoes += qtd_usd

cotacao_original_media = (_total_brl_conversoes / _total_usd_conversoes) if _total_usd_conversoes > 0 else 5.0

total_dolares_gastos_em_acoes = 0.0
total_dolares_recebidos_vendas = 0.0
for inv in investimentos_dicts:
    if (inv.get("operacao_usd") and inv.get("tipo", "").lower() != "moeda" 
            and inv.get("nome", "") != "USD"):
        qtd = float(inv.get("quantidade", 0) or 0)
        preco = float(inv.get("preco_compra", 0) or 0)
        custo_usd = qtd * preco
        total_dolares_gastos_em_acoes += custo_usd
        if inv.get("status", "Ativo") != "Vendido":
            pass
        else:
            preco_venda = float(inv.get("preco_venda", 0) or 0)
            total_dolares_recebidos_vendas += preco_venda * qtd if preco_venda > 0 else 0

def calcular_valores(row):
    nome = row["nome"]
    is_usd = row.get("operacao_usd", False)
    tipo = row.get("tipo", "").lower()
    status = row.get("status", "Ativo")
    
    cotacao_dolar_atual = precos.get("BRL=X") or 5.0
        
    valor_inv_original = row.get("valor_investido", 0)
    if pd.isna(valor_inv_original): valor_inv_original = 0
    
    qtd = row.get("quantidade", 0)
    if pd.isna(qtd): qtd = 0
    
    valor_base = valor_inv_original

    if status == "Vendido":
        preco_venda_unitario = float(row.get("preco_venda") or row.get("preco_compra", 0))
        taxas_venda = float(row.get("taxas_venda") or 0)
        
        if is_usd:
            valor_base = (float(row.get("preco_compra", 0)) * qtd) * cotacao_original_media
            valor_venda_total_usd = (preco_venda_unitario * qtd) - taxas_venda
            lucro_usd = valor_venda_total_usd - (float(row.get("preco_compra", 0)) * qtd)
            
            valor_venda_total_brl = valor_venda_total_usd * cotacao_dolar_atual
            valor_atual = valor_venda_total_brl
            lucro_brl = valor_atual - valor_base
        else:
            valor_venda_total_brl = (preco_venda_unitario * qtd) - taxas_venda
            valor_atual = valor_venda_total_brl
            lucro_brl = valor_atual - valor_base
            lucro_usd = 0
            
        rendimento = (lucro_brl / valor_base) * 100 if valor_base > 0 else 0
        
    else:
        if is_usd:
            if tipo == "moeda" or nome == "USD":
                saldo_total_usd = _total_usd_conversoes - total_dolares_gastos_em_acoes + total_dolares_recebidos_vendas
                if saldo_total_usd < 0:
                    saldo_total_usd = 0
                proporcao = (qtd / _total_usd_conversoes) if _total_usd_conversoes > 0 else 0
                saldo_liquido_usd = saldo_total_usd * proporcao
                valor_atual = saldo_liquido_usd * cotacao_dolar_atual
                if qtd > 0:
                    valor_base_liquido = valor_base * (saldo_liquido_usd / qtd)
                else:
                    valor_base_liquido = 0
                lucro_brl = valor_atual - valor_base_liquido
                lucro_usd = 0.0
                valor_base = valor_base_liquido
            else:
                preco_ativo = precos.get(nome) or row.get("preco_compra", 0)
                preco_compra_unit = row.get("preco_compra", 0)
                lucro_usd = (preco_ativo - preco_compra_unit) * qtd
                valor_atual = preco_ativo * qtd * cotacao_dolar_atual
                valor_base = preco_compra_unit * qtd * cotacao_original_media
                lucro_brl = valor_atual - valor_base
                
            rendimento = (lucro_brl / valor_base) * 100 if valor_base > 0 else 0
        else:
            if "renda fixa" in tipo or (row.get("is_custom") and "renda" in tipo):
                valor_atual = valor_base # simplified for mock
            else:
                preco_ativo = precos.get(nome) or row.get("preco_compra", 0)
                valor_atual = qtd * preco_ativo
                
            lucro_brl = valor_atual - valor_base
            rendimento = (lucro_brl / valor_base) * 100 if valor_base > 0 else 0
            lucro_usd = 0.0

    return pd.Series([valor_atual, lucro_brl, rendimento, lucro_usd, "Isento", 0, valor_base])

res = df_inv.apply(calcular_valores, axis=1)
df_inv[["valor_atual", "lucro_prejuizo", "rendimento", "lucro_usd", "ir_status", "ir_devido", "valor_investido_brl"]] = res

print("ALL ASSETS:")
print(df_inv[["nome", "valor_investido_brl"]])
print("Total Investido global:", df_inv["valor_investido_brl"].sum())

mascara_investimentos = ~((df_inv["tipo"].str.lower() == "moeda") | ((df_inv["nome"] == "USD") & (df_inv["operacao_usd"] == True)))
df_investimentos = df_inv[mascara_investimentos]

print("Total Investido (sem moeda):", df_investimentos["valor_investido_brl"].sum())
