### Levantamento de Requisitos e Modelagem (E5)

Este documento detalha as histórias de usuário e a modelagem inicial para os módulos de **Fluxo de Caixa** e **Cofrinho (Metas Financeiras)**, sob responsabilidade da integrante Luiza [5, 6].

#### User Stories (Requisitos Funcionais)

**Módulo: Fluxo de Caixa**
- **US01 - Registro de Receitas:** Como usuário, quero cadastrar minhas receitas (fixas ou variáveis), informando valor e descrição, para que eu tenha controle da minha renda mensal bruta [5].
- **US02 - Categorização de Despesas:** Como usuário, quero registrar meus gastos e categorizá-los (ex: essencial, lazer, educação), para identificar para onde meu dinheiro está sendo destinado [5].
- **US03 - Balanço Mensal Automático:** Como usuário, quero que o sistema calcule automaticamente o saldo disponível (Receitas - Despesas), para saber quanto posso destinar a aportes ou investimentos [5].

**Módulo: Cofrinho / Metas Financeiras**
- **US04 - Criação de Metas:** Como usuário, quero criar metas específicas (ex: "Reserva de Emergência", "Viagem"), definindo um valor alvo e um prazo, para organizar meus objetivos de longo prazo [5].
- **US05 - Simulação de Aportes:** Como usuário, quero que o sistema calcule o valor necessário de aporte mensal com base em taxas como Selic ou CDI, para planejar meus depósitos de forma realista [5].
- **US06 - Acompanhamento de Progresso:** Como usuário, quero visualizar o percentual de conclusão de cada meta com base nos aportes realizados e no rendimento projetado [5].

---

### Modelagem Inicial - Cartões CRC (Etapa E5b)
*Este componente é essencial para a pontuação de modelagem da entrega parcial [7].*

| Classe: MetaFinanceira | |
| :--- | :--- |
| **Responsabilidades** | **Colaborações** |
| Armazenar valor alvo, prazo e montante atual. | API_BancoCentral (Selic/CDI) [8]. |
| Calcular o aporte mensal necessário usando juros compostos. | GerenciadorFinanceiro. |

| Classe: Transacao | |
| :--- | :--- |
| **Responsabilidades** | **Colaborações** |
| Armazenar valor, data e descrição da movimentação. | Nenhuma. |
| Validar se o valor inserido é positivo. | |

---

### Observações Técnicas

- **Linguagem:** O sistema será implementado em **Python**, utilizando um Makefile para execução (`make run`) [9].
- **Programação Defensiva:** As classes de Meta deverão prever um valor de **"fallback"** para as taxas Selic/CDI caso a API do Banco Central esteja fora do ar, garantindo a robustez exigida [5, 9].
- **Persistência:** Os dados de receitas, despesas e metas serão salvos localmente em formato **JSON ou SQLite** [5].
