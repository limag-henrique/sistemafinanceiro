from datetime import datetime

class Transacao:
    """Classe base que utiliza Encapsulamento para proteger os dados."""
    def __init__(self, valor: float, descricao: str, data: str = None):
        # Programação Defensiva: Validação de valor positivo (E9) [1, 4]
        if valor <= 0:
            raise ValueError("O valor deve ser maior que zero.")
        
        self._valor = valor
        self._descricao = descricao
        self._data = data if data else datetime.now().strftime("%d/%m/%Y")

    @property
    def valor(self):
        return self._valor

    def to_dict(self):
        """Prepara os dados para persistência em JSON [1]."""
        return {
            "valor": self._valor,
            "descricao": self._descricao,
            "data": self._data
        }

class Receita(Transacao):
    """Herança: Especialização para ganhos [5]."""
    def __init__(self, valor, descricao, data=None, fixa=True):
        super().__init__(valor, descricao, data)
        self._fixa = fixa

    def to_dict(self):
        d = super().to_dict()
        d["tipo"] = "Receita"
        d["fixa"] = self._fixa
        return d

class Despesa(Transacao):
    """Herança: Especialização para gastos com categorias [1]."""
    def __init__(self, valor, descricao, categoria, data=None):
        super().__init__(valor, descricao, data)
        self._categoria = categoria

    def to_dict(self):
        d = super().to_dict()
        d["tipo"] = "Despesa"
        d["categoria"] = self._categoria
        return d

class GerenciadorFinanceiro:
    def __init__(self):
        self.historico = []

    def adicionar(self, t: Transacao):
        self.historico.append(t)

    def calcular_balanco_mensal(self):
        """Lógica: Somatório de receitas - despesas [1]."""
        receitas = sum(t.valor for t in self.historico if isinstance(t, Receita))
        despesas = sum(t.valor for t in self.historico if isinstance(t, Despesa))
        return receitas - despesas

    def saldo_disponivel_aporte(self, margem_reserva=0.2):
        """Lógica: Saldo livre após reserva de 20% (Regra do grupo) [1]."""
        balanco = self.calcular_balanco_mensal()
        if balanco <= 0:
            return 0.0
        return round(balanco * (1 - margem_reserva), 2)
