### Requisitos e Modelagem

Este documento descreve as funcionalidades e a estrutura de classes dos módulos de **Fluxo de Caixa** e **Cofrinho (Metas)**.

#### Funcionalidades

**Módulo: Fluxo de Caixa**
- **US01 - Cadastro de Receitas:** O usuário cadastra suas receitas (fixas ou variáveis) com valor e descrição, pra ter controle do quanto ganha por mês.
- **US02 - Cadastro de Despesas:** O usuário registra seus gastos e coloca uma categoria em cada um (essencial, lazer, educação), pra saber pra onde o dinheiro tá indo.
- **US03 - Saldo do Mês:** O sistema calcula quanto sobrou no mês (receitas menos despesas), pra o usuário saber quanto pode investir.

**Módulo: Cofrinho / Metas**
- **US04 - Criar Metas:** O usuário cria metas como "Reserva de Emergência" ou "Viagem", com um valor alvo e prazo, pra organizar seus objetivos.
- **US05 - Simular Aportes:** O sistema calcula quanto precisa depositar por mês, usando taxas como Selic ou CDI, pra ter um plano realista.
- **US06 - Ver Progresso:** O usuário vê quanto já completou de cada meta, considerando os depósitos feitos e o rendimento esperado.

---

### 2. Cartões CRC (Estrutura das Classes)

| **Classe: Transacao (Base)** | |
| :--- | :--- |
| **O que faz** | **Trabalha com** |
| Guarda valor, data e descrição. | Nenhuma. |
| Serve de modelo pra Receitas e Despesas. | |
| Não aceita valor negativo ou zero. | |

| **Classe: Receita (herda de Transacao)** | |
| :--- | :--- |
| **O que faz** | **Trabalha com** |
| Diferencia receita fixa de variável. | GerenciadorFinanceiro. |
| Salva os dados em JSON. | |

| **Classe: Despesa (herda de Transacao)** | |
| :--- | :--- |
| **O que faz** | **Trabalha com** |
| Coloca categoria no gasto (essencial, lazer, educação). | GerenciadorFinanceiro. |
| Salva os dados em JSON. | |

| **Classe: GerenciadorFinanceiro** | |
| :--- | :--- |
| **O que faz** | **Trabalha com** |
| Guarda a lista de transações. | Receita, Despesa. |
| Calcula o saldo do mês (receitas - despesas). | |
| Calcula quanto sobra pra investir (tirando a reserva). | |

| **Classe: MetaFinanceira** | |
| :--- | :--- |
| **O que faz** | **Trabalha com** |
| Guarda o valor alvo, prazo e quanto já juntou. | Módulo de taxas (Yasmin). |
| Calcula o aporte mensal usando juros compostos. | |
| Usa uma taxa padrão se a API cair. | |

### 3. Classes de Investimento

| **Classe: Investimento (Base)** | |
| :--- | :--- |
| **O que faz** | **Trabalha com** |
| Guarda nome e valor investido. | Portfolio. |
| Define calcularRendimento() e getTipo() como obrigatórios. | |

| **Classe: Acao (herda de Investimento)** | |
| :--- | :--- |
| **O que faz** | **Trabalha com** |
| Guarda ticker, quantidade e preço atual. | Portfolio, Investimento. |
| Calcula rendimento: preço atual * quantidade - custo. | |

| **Classe: FII (herda de Investimento)** | |
| :--- | :--- |
| **O que faz** | **Trabalha com** |
| Guarda código, cotas e dividend yield. | Portfolio, Investimento. |
| Calcula rendimento contando valorização e proventos. | |

| **Classe: RendaFixa (herda de Investimento)** | |
| :--- | :--- |
| **O que faz** | **Trabalha com** |
| Guarda taxa anual, indexador e vencimento. | Portfolio, Investimento. |
| Calcula rendimento por juros compostos. | |
| Avisa se o título já venceu. | |

| **Classe: Portfolio** | |
| :--- | :--- |
| **O que faz** | **Trabalha com** |
| Guarda a coleção de investimentos. | Investimento, Acao, FII, RendaFixa. |
| Adiciona e remove ativos pelo nome. | |
| Calcula valor total e rendimento total. | |
| Filtra ativos por tipo. | |

---

### Observações

- **Linguagem:** Python, com Makefile pra rodar (`make run`).
- **Tratamento de falhas:** As classes de Meta usam uma taxa padrão caso a API do Banco Central esteja fora do ar.
- **Salvamento:** Dados de receitas, despesas e metas ficam em JSON ou SQLite local.
