Levantamento de Requisitos e Modelagem (E5)
Este documento detalha as histórias de usuário e a modelagem inicial para os módulos de Fluxo de Caixa e Cofrinho (Metas Financeiras).

1. User Stories (Requisitos Funcionais)
  Módulo: Fluxo de Caixa
    US01 - Registro de Receitas: Como usuário, quero cadastrar minhas receitas (fixas ou variáveis), informando valor e descrição, para que eu tenha controle da minha renda mensal bruta.
    US02 - Categorização de Despesas: Como usuário, quero registrar meus gastos e categorizá-los (ex: essencial, lazer, educação), para identificar para onde meu dinheiro está sendo destinado.
    US03 - Balanço Mensal Automático: Como usuário, quero que o sistema calcule automaticamente o saldo disponível (Receitas - Despesas), para saber quanto posso destinar a aportes ou investimentos.
  Módulo: Cofrinho / Metas Financeiras
    US04 - Criação de Metas: Como usuário, quero criar metas específicas (ex: "Reserva de Emergência", "Viagem"), definindo um valor alvo e um prazo, para organizar meus objetivos de longo prazo.
    US05 - Simulação de Aportes: Como usuário, quero que o sistema calcule o valor necessário de aporte mensal com base em taxas como Selic ou CDI, para planejar meus depósitos de forma realista.
    US06 - Acompanhamento de Progresso: Como usuário, quero visualizar o percentual de conclusão de cada meta com base nos aportes realizados e no rendimento projetado.

Observações Técnicas
Linguagem: O sistema será implementado em Python.
Programação Defensiva: As classes de Meta deverão prever um valor de "fallback" para as taxas Selic/CDI caso a API do Banco Central esteja fora do ar.
Persistência: Os dados de receitas, despesas e metas serão salvos localmente em formato JSON ou SQLite.
