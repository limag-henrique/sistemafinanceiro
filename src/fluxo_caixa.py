from datetime import datetime

class Transacao:
    """Classe base (Abstração) para movimentações financeiras."""
    def __init__(self, valor: float, descricao: str, data: str = None):
        # Programação Defensiva: Validação de campos (E9)
        if valor <= 0:
            raise ValueError("O valor deve ser estritamente positivo.")
        
        self._valor = valor  # Encapsulamento: Atributo protegido
        self._descricao = descricao
        self._data = data if data else datetime.now().strftime("%d/%m/%Y")

    @property
    def valor(self):
        return self._valor

    def to_dict(self):
        """Serialização para persistência em JSON (E7)."""
        return {
            "valor": self._valor,
            "descricao": self._descricao,
            "data": self._data
        }

class Receita(Transacao):
    """Subclasse para ganhos (Herança)."""
    def __init__(self, valor, descricao, data=None, fixa=True):
        super().__init__(valor, descricao, data)
        self._fixa = fixa

    def to_dict(self):
        dados = super().to_dict()
        dados["tipo"] = "Receita"
        dados["fixa"] = self._fixa
        return dados

class Despesa(Transacao):
    """Subclasse para gastos categorizados."""
    def __init__(self, valor, descricao, categoria, data=None):
        super().__init__(valor, descricao, data)
        self._categoria = categoria

    def to_dict(self):
        dados = super().to_dict()
        dados["tipo"] = "Despesa"
        dados["categoria"] = self._categoria
        return dados

class GerenciadorFinanceiro:
    def __init__(self):
        self._transacoes = []

    def adicionar(self, t: Transacao):
        self._transacoes.append(t)

    def calcular_balanco_mensal(self):
        """Cálculo: Somatório de Receitas - Despesas (US03)."""
        total_r = sum(t.valor for t in self._transacoes if isinstance(t, Receita))
        total_d = sum(t.valor for t in self._transacoes if isinstance(t, Despesa))
        return total_r - total_d

    def saldo_disponivel_aporte(self, reserva_percentual=0.2):
        """Regra do grupo: Balanço mensal menos margem de segurança (20%)."""
        balanco = self.calcular_balanco_mensal()
        if balanco <= 0:
            return 0.0
        return round(balanco * (1 - reserva_percentual), 2)
