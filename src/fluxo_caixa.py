from datetime import datetime

class Transacao:
    def __init__(self, valor, descricao, data=None):
        if valor <= 0:
            raise ValueError("Valor deve ser positivo") # Programação Defensiva (E9)
        self.valor = valor
        self.descricao = descricao
        self.data = data or datetime.now().strftime("%d/%m/%Y")

class Receita(Transacao):
    def __init__(self, valor, descricao, fixa=True):
        super().__init__(valor, descricao)
        self.fixa = fixa

class Despesa(Transacao):
    def __init__(self, valor, descricao, categoria):
        super().__init__(valor, descricao)
        self.categoria = categoria

def calcular_balanco(receitas, despesas):
    """Soma receitas e subtrai despesas conforme seu cronograma."""
    total_r = sum(r.valor for r in receitas)
    total_d = sum(d.valor for d in despesas)
    return total_r - total_d
