# Teste E2E

## Cenário

1. Cadastro de usuário
2. Adição de receita
3. Registro de despesa
4. Criação de meta financeira
5. Realização de aporte

## Resultado Esperado

* Receita registrada corretamente
* Despesa registrada corretamente
* Balanço atualizado
* Aporte debitado do saldo disponível
* Valor da meta atualizado

## Resultado Obtido

* **Cadastro de Usuário**: Usuário `E2E Test User` (`e2etestuser`) criado com sucesso e redirecionado automaticamente após login.
* **Adição de Receita**: Receita de **R$ 5.000,00** ("Receita de Teste") adicionada corretamente e computada no balanço.
* **Registro de Despesa**: Despesa de **R$ 1.000,00** ("Despesa de Teste", categoria Lazer) adicionada e computada corretamente.
* **Criação de Meta**: Meta "Meta E2E" (Alvo: R$ 10.000,00, Montante Atual: R$ 2.000,00, Prazo: 12 meses) criada com sucesso.
* **Aporte na Meta**: O sistema calculou o aporte de **R$ 626,08** com base nos juros compostos (usando taxa Selic). Ao clicar em "Fazer Aporte", a despesa foi debitada automaticamente do fluxo de caixa e o montante atual da meta foi atualizado para R$ 2.626,08 (progresso de 26%).
* **Persistência**: Todas as movimentações foram salvas corretamente em arquivos JSON e persistidas sob o diretório do usuário `e2etestuser`.

## Falhas Encontradas

* Nenhuma falha crítica ou de validação encontrada. O sistema de persistência isolou corretamente as transações e o cálculo do aporte respondeu de forma robusta.

## Melhorias Sugeridas

* Exibir de forma explícita na tela de Metas a taxa anual de juros (Selic/CDI) recuperada pelo serviço de taxas do Banco Central, a fim de dar maior transparência ao usuário sobre os parâmetros do cálculo do aporte.

