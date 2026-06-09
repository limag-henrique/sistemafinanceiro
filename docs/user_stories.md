Requisitos do Sistema Financeiro
Este documento descreve as funcionalidades do sistema do ponto de vista do usuário.

Módulo: Fluxo de Caixa

US01 - Cadastro de Receitas: O usuário cadastra suas receitas (fixas ou variáveis) com valor e descrição, pra ter controle do quanto ganha por mês.
US02 - Cadastro de Despesas: O usuário registra seus gastos e coloca uma categoria em cada um (essencial, lazer, educação), pra saber pra onde o dinheiro tá indo.
US03 - Saldo do Mês: O sistema calcula quanto sobrou no mês (receitas menos despesas), pra o usuário saber quanto pode investir.

Módulo: Cofrinho / Metas

US04 - Criar Metas: O usuário cria metas como "Reserva de Emergência" ou "Viagem", com um valor alvo e prazo, pra organizar seus objetivos.
US05 - Simular Aportes: O sistema calcula quanto precisa depositar por mês, usando taxas como Selic ou CDI, pra ter um plano realista.
US06 - Ver Progresso: O usuário vê quanto já completou de cada meta, considerando os depósitos feitos e o rendimento esperado.

Módulo: Carteira de Investimentos

US07 - Cadastrar Ativo: O usuário busca e cadastra ações, FIIs, ETFs, BDRs, criptomoedas e renda fixa na carteira, com preço de compra, quantidade, data e plataforma.
US08 - Busca Inteligente de Ativos: O sistema sugere ativos enquanto o usuário digita, buscando na API do Yahoo Finance e numa base local de renda fixa brasileira (CDB, LCI, LCA, Tesouro, etc.).
US09 - Cotações em Tempo Real: O sistema atualiza os preços dos ativos automaticamente via Yahoo Finance, com fallback para o último valor conhecido em caso de falha de rede.
US10 - Ver Portfolio: O usuário visualiza todos os seus ativos com valor atual, rendimento e variação desde a compra.
US11 - Operação em Dólar: O usuário registra compras de ativos internacionais e operações cambiais, com cálculo automático de cotação e taxas.
US12 - Remover/Editar Ativo: O usuário pode editar ou remover qualquer ativo da carteira diretamente pela interface.

Módulo: Proventos e Dividendos

US13 - Ver Dividendos: O usuário visualiza o histórico completo de proventos pagos por cada ativo (ações e FIIs).
US14 - Dividend Yield Atualizado: O sistema calcula o DY dos últimos 12 meses com base no preço atual e nos proventos históricos do yfinance.
US15 - Proventos da Posição: O sistema mostra quanto o usuário recebeu em proventos desde a data de compra, considerando a quantidade de cotas.

Módulo: Otimização de Carteira

US16 - Sugestão de Diversificação: O sistema calcula a alocação ideal entre os ativos da carteira usando o modelo de Markowitz (maximização do Índice de Sharpe).
US17 - Projeção de Retorno: O sistema estima retorno e risco esperados da carteira otimizada com base em dados históricos.

Módulo: Autenticação e Usuários

US18 - Login e Cadastro: O usuário cria uma conta e faz login para acessar seus dados financeiros de forma isolada dos outros usuários.
US19 - Dados por Usuário: Cada usuário tem seus próprios dados de receitas, despesas, investimentos e metas salvos separadamente.

Módulo: Inteligência e Sugestões

US20 - Sugestões Inteligentes: O sistema usa IA para sugerir ações com base no perfil financeiro do usuário (saldo, metas e carteira atual).

Módulo: Imposto de Renda

US21 - Cálculo de IR: O sistema calcula o imposto de renda sobre os investimentos conforme as regras da Receita Federal brasileira.