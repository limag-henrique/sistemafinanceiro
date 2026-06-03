from src.contratos.fluxo_caixa import GerenciadorFinanceiro as IGerenciadorFinanceiro
from src.models.receita import Receita
from src.models.despesa import Despesa
from datetime import datetime

class GerenciadorFinanceiro(IGerenciadorFinanceiro):
    def __init__(self):
        self._transacoes = []

    def adicionar(self, transacao) -> None:
        self._transacoes.append(transacao)

    def calcular_balanco(self) -> float:
        total_r = sum(t.valor() for t in self._transacoes if isinstance(t, Receita))
        total_d = sum(t.valor() for t in self._transacoes if isinstance(t, Despesa))
        return total_r - total_d

    def calcular_balanco_mensal(self, mes: int, ano: int) -> float:
        total_r = 0.0
        total_d = 0.0
        for t in self._transacoes:
            try:
                data_t = datetime.strptime(t.data(), "%Y-%m-%d")
                if data_t.month == mes and data_t.year == ano:
                    if isinstance(t, Receita):
                        total_r += t.valor()
                    elif isinstance(t, Despesa):
                        total_d += t.valor()
            except ValueError:
                continue
        return total_r - total_d

    def saldo_disponivel_aporte(self) -> float:
        balanco = self.calcular_balanco()
        if balanco <= 0:
            return 0.0
        return round(balanco * (1 - 0.2), 2)

    def investir_em_meta(self, meta):

        aporte = meta.calcular_aporte_mensal()

        if aporte > self.saldo_disponivel_aporte():
            raise ValueError(
                "Saldo insuficiente para realizar aporte."
            )

        despesa = Despesa(
            descricao=f"Aporte para {meta.nome}",
            valor=aporte,
            data=datetime.now().strftime("%Y-%m-%d"),
            categoria="outros"
        )

        self.adicionar(despesa)

        meta.valor_atual += aporte

        return aporte
