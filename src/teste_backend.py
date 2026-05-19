from models.receita import Receita
from models.despesa import Despesa
from models.meta import Meta

from services.persistencia import Persistencia
from services.fluxo_caixa import FluxoCaixa
from services.cofrinho import Cofrinho


receitas = [
    Receita("Salário", 3000, "2026-05-18", "trabalho"),
    Receita("Freelance", 800, "2026-05-10", "extra")
]


despesas = [
    Despesa("Mercado", 500, "2026-05-11", "alimentacao"),
    Despesa("Ônibus", 200, "2026-05-12", "transporte")
]


meta = Meta(
    nome="Notebook Novo",
    valor_alvo=5000,
    prazo_meses=12,
    taxa_anual=Cofrinho.obter_taxa()
)


balanco = FluxoCaixa.calcular_balanco(receitas, despesas)
print(f"Balanço mensal: R$ {balanco:.2f}")


aporte = FluxoCaixa.saldo_disponivel_aporte(receitas, despesas)
print(f"Saldo disponível para aporte: R$ {aporte:.2f}")


aporte_meta = Cofrinho.calcular_aporte_mensal(
    meta.valor_alvo,
    meta.prazo_meses,
    meta.taxa_anual
)

print(f"Aporte mensal necessário: R$ {aporte_meta:.2f}")


Persistencia.salvar(
    "receitas.json",
    [r.to_dict() for r in receitas]
)

Persistencia.salvar(
    "despesas.json",
    [d.to_dict() for d in despesas]
)

Persistencia.salvar(
    "metas.json",
    [meta.to_dict()]
)


receitas_carregadas = Persistencia.carregar("receitas.json")
despesas_carregadas = Persistencia.carregar("despesas.json")
metas_carregadas = Persistencia.carregar("metas.json")


print("\nReceitas carregadas:")
print(receitas_carregadas)

print("\nDespesas carregadas:")
print(despesas_carregadas)

print("\nMetas carregadas:")
print(metas_carregadas)
