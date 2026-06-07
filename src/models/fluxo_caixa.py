from __future__ import annotations

from datetime import datetime
from typing import Iterable

from src.contratos.fluxo_caixa import GerenciadorFinanceiro as IGerenciadorFinanceiro
from src.contratos.transacao import Transacao
from src.exceptions import DominioError
from src.models.despesa import Despesa
from src.models.receita import Receita
from src.services.validadores import inteiro_positivo


class GerenciadorFinanceiro(IGerenciadorFinanceiro):
    """
    @brief Motor principal de fluxo de caixa do sistema.

    Usa polimorfismo sobre o contrato ``Transacao``: receitas e despesas entram
    na mesma coleção, mas são interpretadas de formas diferentes no cálculo do
    balanço.
    """

    def __init__(self, transacoes: Iterable[Transacao] | None = None):
        """
        @brief Cria um gerenciador de fluxo de caixa.
        @param transacoes Transações iniciais a serem registradas.
        """
        self._transacoes: list[Transacao] = []
        for transacao in transacoes or []:
            self.adicionar(transacao)

    def adicionar(self, transacao: Transacao) -> None:
        """
        @brief Adiciona uma transação ao fluxo de caixa.
        @param transacao Transação financeira a ser registrada.
        """
        if not isinstance(transacao, Transacao):
            raise DominioError("Só é possível adicionar objetos do tipo Receita ou Despesa ao fluxo de caixa.")
        if not transacao.validar():
            raise DominioError("A transação informada não passou nas validações do domínio.")
        self._transacoes.append(transacao)

    def listar(self) -> list[Transacao]:
        """
        @brief Lista as transações registradas.
        @return Lista de transações do fluxo de caixa.
        """
        return list(self._transacoes)

    def calcular_total_receitas(self) -> float:
        """
        @brief Soma todas as receitas registradas.
        @return Total de receitas do período.
        """
        return round(sum(t.valor() for t in self._transacoes if isinstance(t, Receita)), 2)

    def calcular_total_despesas(self) -> float:
        """
        @brief Soma todas as despesas registradas.
        @return Total de despesas do período.
        """
        return round(sum(t.valor() for t in self._transacoes if isinstance(t, Despesa)), 2)

    def calcular_balanco(self) -> float:
        """
        @brief Calcula o saldo líquido do fluxo de caixa.
        @return Receitas menos despesas.
        """
        return round(self.calcular_total_receitas() - self.calcular_total_despesas(), 2)

    def calcular_balanco_mensal(self, mes: int, ano: int) -> float:
        """
        @brief Calcula o saldo de um mês e ano específicos.
        @param mes Mês analisado.
        @param ano Ano analisado.
        @return Saldo líquido do período informado.
        """
        mes_validado = inteiro_positivo(mes, "mês")
        ano_validado = inteiro_positivo(ano, "ano")
        if mes_validado < 1 or mes_validado > 12:
            raise DominioError("O mês deve estar entre 1 e 12.")

        total_r = 0.0
        total_d = 0.0
        for t in self._transacoes:
            data_t = datetime.strptime(t.data(), "%Y-%m-%d")
            if data_t.month == mes_validado and data_t.year == ano_validado:
                if isinstance(t, Receita):
                    total_r += t.valor()
                elif isinstance(t, Despesa):
                    total_d += t.valor()
        return round(total_r - total_d, 2)

    def saldo_disponivel_aporte(self) -> float:
        """
        @brief Retorna a margem disponível para aportes.
        @return 20% do saldo positivo como sugestão conservadora.
        """
        balanco = self.calcular_balanco()
        return round(max(0.0, balanco) * 0.20, 2)

    def investir_em_meta(self, meta):
        """
        @brief Realiza um aporte em uma meta financeira.
        @param meta Meta que receberá o aporte.
        @return Valor aplicado na meta.
        """
        aporte = meta.calcular_aporte_mensal()
        if aporte > self.saldo_disponivel_aporte():
            raise DominioError("Saldo insuficiente para realizar aporte nesta meta.")

        despesa = Despesa(
            descricao=f"Aporte para {meta.nome}",
            valor=aporte,
            data=datetime.now().strftime("%Y-%m-%d"),
            categoria="outros",
        )
        self.adicionar(despesa)
        meta.valor_atual += aporte
        return aporte
