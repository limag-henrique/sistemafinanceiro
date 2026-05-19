class FluxoCaixa:

    @staticmethod
    def calcular_total_receitas(receitas):
        return sum(r.valor for r in receitas)

    @staticmethod
    def calcular_total_despesas(despesas):
        return sum(d.valor for d in despesas)

    @staticmethod
    def calcular_balanco(receitas, despesas):
        total_receitas = FluxoCaixa.calcular_total_receitas(receitas)
        total_despesas = FluxoCaixa.calcular_total_despesas(despesas)

        return total_receitas - total_despesas

    @staticmethod
    def saldo_disponivel_aporte(receitas, despesas):
        saldo = FluxoCaixa.calcular_balanco(receitas, despesas)

        if saldo <= 0:
            return 0

        return saldo * 0.20 
