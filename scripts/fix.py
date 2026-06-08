import json
import os

path = r'src/data/usuarios_dados/rick/investimentos.json'
with open(path, 'r', encoding='utf-8') as f:
    data = json.load(f)

for item in data:
    if item.get('operacao_usd'):
        taxa = item.get('valor_pago', 5.31)
        if taxa is not None and taxa < 100:  # clearly an exchange rate
            new_val = round(item['quantidade'] * item['preco_compra'] * taxa, 2)
            item['valor_investido'] = new_val
            item['valor_pago'] = new_val

with open(path, 'w', encoding='utf-8') as f:
    json.dump(data, f, indent=4, ensure_ascii=False)
