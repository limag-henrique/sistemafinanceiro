class Transacao:
    def __init__(self, valor: float, descricao: str, data: str):
        pass

class Receita(Transacao):
    def __init__(self, valor, descricao, data, fixa: bool):
        pass

class Despesa(Transacao):
    def __init__(self, valor, descricao, data, categoria: str):
        pass

class GerenciadorFinanceiro:
    def calcular_balanco(self):
        """Soma receitas e subtrai despesas"""
        pass
