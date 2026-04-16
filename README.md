### Visão Geral do Sistema Financeiro

**1. Gestão de Fluxo de Caixa**

- **Receitas:** Registro de ganhos fixos e variáveis.
- **Despesas:** Categorização de gastos (essenciais, lazer, etc.).
- **Balanço:** Cálculo automático do saldo disponível para aportes.

**2. Gestão de Portfólio (Investimentos)**

- **Rastreamento:** Monitoramento de ativos atuais e histórico de posições encerradas.
- **Cotações:** Atualização de preços em tempo real via API.

**3. Inteligência e Predição (Otimização de Carteira)**

- **Análise de Correlação:** Algoritmo que sugere ativos descorrelacionados para garantir estabilidade contra volatilidades e crises geopolíticas.
- **Predição:** Projeção de crescimento com base em dados históricos e tendências estatísticas.

**4. Módulo "Cofrinho" (Metas Financeiras)**

- **Objetivos Múltiplos:** Criação de caixas específicas (ex: "Carro", "Casa", "Reserva de Emergência").
- **Recomendação Direcionada:** O sistema cruza o valor da meta, o prazo desejado e o perfil de risco para sugerir a classe de ativos ideal (renda fixa vs. variável).
- **Viabilidade:** Cálculo do tempo necessário e percentual de conclusão baseado nos aportes mensais.

---

### Implementação Técnica

**Arquitetura e Boas Práticas (Foco no Trabalho Prático)**

- 
    
    **POO (Orientação a Objetos):** Aplique abstração e herança. Exemplo: Uma classe base `Ativo` e subclasses `Acao`, `FII`, `RendaFixa`. Utilize polimorfismo para o cálculo de rendimentos.
    
- 
    
    **Modelagem:** Comece definindo bem os *User Stories* e os *Cartões CRC* para estruturar as classes antes de programar.
    
- **Programação Defensiva:** Chamadas de rede falham. Use blocos `try-except` para lidar com timeouts de APIs e dados ausentes, garantindo a robustez exigida na avaliação.
- 
    
    **Infraestrutura:** Configure o GitHub desde o início com *commits* frequentes. Crie o `Makefile` configurado para executar os scripts Python (ex: `make run` chamando `python main.py`). A documentação pode ser feita com Doxygen (que suporta Python) ou adaptada para o padrão do ecossistema.
    

**Stack de Tecnologias (Gratuitas)**

- **Dados e Machine Learning:** * `pandas` e `numpy` para manipulação do histórico financeiro.
    - `scikit-learn` ou `scipy.optimize` para calcular a Teoria Moderna do Portfólio (Fronteira Eficiente de Markowitz), que resolve matematicamente a sugestão de ativos descorrelacionados.
- **APIs Financeiras (Acesso Livre):**
    - **yfinance (Yahoo Finance):** Biblioteca Python não oficial, mas excelente e sem limites estritos. Traz dados históricos e tempo real de ações, FIIs, ETFs e Cripto globais e da B3 (usando o sufixo `.SA`).
    - **Alpha Vantage:** Oferece cotações e indicadores técnicos gratuitos (limite de requisições diárias, exige chave).
    - **API do Banco Central do Brasil (SGS):** Essencial para pegar a taxa Selic, IPCA e CDI atuais via requisições HTTP simples, fundamentais para calcular a viabilidade dos "cofrinhos" conservadores.
- **Interface de Usuário:**
    - *Desktop:* `CustomTkinter` ou `PyQt` para criar uma aplicação gráfica robusta rapidamente.
    - *Web:* `FastAPI` (backend rápido com documentação automática) integrado a um frontend moderno, ou um dashboard interativo rápido construído com `Streamlit` (excelente para exibir dados e gráficos financeiros de forma nativa no Python).
