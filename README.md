# Sistema Financeiro e Gestão de Investimentos

[Link do Vídeo de Demonstração](https://drive.google.com/file/d/1lvhCmMNL6Vd6hbValZWJa7xLvFc0a1ms/view?usp=sharing)

Acesse e teste em: https://sistemafinanceirpython.streamlit.app/

---

## Descrição

Este projeto consiste em uma aplicação em Python com Streamlit para gestão financeira pessoal, incluindo controle de receitas, despesas, metas e investimentos. A arquitetura foi organizada em módulos separados para interface, regras de negócio, persistência local e testes automatizados, com foco em clareza, manutenção e integração com fontes financeiras externas.

---

### Telas do Sistema

- **Página de Login**
  
  ![Página de Login](docs/img/pagina_de_login.png)

- **Página Principal (Dashboard)**
  
  ![Página Principal](docs/img/pagina_principal.png)

- **Gerenciamento de Investimentos**
  
  ![Gerenciamento de Investimentos](docs/img/gerenciamento_investimentos.png)

- **Relatório de Investimentos**
  
  ![Relatório de Investimentos](docs/img/relatorio_investimentos.png)

---

## 1. Como compilar e executar

**Pré-requisitos:** Python 3.10+ e `make` (ou utilizar os comandos do Python diretamente no Windows).

### Usando Make (Linux/macOS/Windows com Make)

1. **Compilar/Instalar as dependências:**
   ```bash
   make install
   ```
2. **Executar o sistema:**
   ```bash
   make run
   ```
3. Executar testes:
   ```bash
   make test
   ```
4. Gerar e acessar a documentação Doxygen no navegador:
   ```bash
   make docs-open
   ```

### Alternativa de instalação e exeução sem o Make

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run src/app.py
```

## Acesso à aplicação

Após executar o projeto com:

```bash
make run
```

O Streamlit exibirá os endereços de acesso da aplicação:

Local URL: http://localhost:8501
Network URL: http://192.168.18.37:8501
External URL: http://179.0.73.93:8501

> **Utilize a Local URL em seu navegador:** http://localhost:8501

## 2. Arquitetura e Organização

O sistema foi estruturado aplicando os princípios de Orientação a Objetos (Classes, Herança, Polimorfismo) com uma separação clara de responsabilidades:

- `/src/` (Equivalente ao `/src` para arquivos fonte e implementações)
  - `app.py`: Ponto de entrada da aplicação Streamlit (View principal).
  - `/pages/`: Telas e abas do dashboard (Dashboard, Carteira, Projeções).
  - `/services/`: Módulos de integração e regras de negócio (API do Banco Central, Yahoo Finance, Cache, Otimização com Markowitz).
  - `/factory/` e `/contratos/`: Definições abstratas (ABC) equivalentes ao que seria definido em uma pasta `/include/`. Contém implementações de design patterns (Factory Method, Registry) e interfaces para criação de ativos.
- `/docs/` (Arquivos suplementares de documentação)
  - Documentação do sistema, relatórios de Sprints e artefatos de engenharia (como User Stories).
- `/tests/`: Testes automatizados da aplicação.

> **Nota:** Por ser um projeto em Python, não se utiliza uma pasta fixa de `/include/` para arquivos `.h` de cabeçalho, sendo essas abstrações substituídas pelos pacotes de `/contratos/` (Abstrações) e geridas de forma nativa pelo Python, mas respeitando o mesmo princípio de separação entre Contrato e Implementação.

---

## 3. Funcionalidades Entregues e Fora do Escopo

### Entregues:
- **Gestão de Entradas e Saídas:** Registro de receitas e despesas com categorização, simulação e controle de saldo livre.
- **Carteira de Investimentos:** Acompanhamento de múltiplos ativos (Ações, FIIs, Renda Fixa) com cotações atualizadas dinamicamente em tempo real via API.
- **Otimização de Carteira (Markowitz):** Sugestão avançada de alocação visando a maximização do Índice de Sharpe para menor risco e maior retorno.
- **Projeção e Metas (Cofrinhos):** Criação de objetivos financeiros e cálculo de viabilidade (aporte mensal vs. prazo estabelecido).
- **Proventos e Dividendos:** Busca de histórico financeiro e cálculo automático de DY (Dividend Yield) dos últimos 12 meses.
- **Apuração de Imposto de Renda:** Cálculo mensal de ganhos/prejuízos de vendas, separando ações, ETFs/BDRs, FIIs/FIAGROs, day trade, criptoativos e ativos no exterior, com indicação de código DARF, vencimento, IRRF informado, prejuízo acumulado e regra de imposto inferior a R$ 10.
- **Cache Offline:** Persistência automática das cotações em base local para uso quando não houver conexão com a internet.

### Fora do Escopo:
- Sistema multi-usuário com permissões complexas e persistência remota em bancos de dados relacionais nas nuvens (sistema conta com login protegido na sessão local).
- Integração direta via Open Finance com corretoras (importação de histórico de negociação requer input manual dos primeiros dados).
- Emissão/transmissão oficial do DARF nos sistemas da Receita Federal. O projeto calcula os dados de apuração para conferência e preenchimento, mas não efetua pagamento nem substitui os canais oficiais.

---

## 4. Instruções de Uso com Exemplos

1. **Acesso:** Abra o navegador na URL `http://localhost:8501`.
2. **Dashboard de Resumo:** Veja o seu saldo geral e controle finanças básicas.
   - *Exemplo de entrada:* Adicione uma "Receita" de `R$ 5.000` e uma "Despesa" de `R$ 3.000`.
   - *Saída:* O saldo disponível é atualizado e exibido no gráfico em `R$ 2.000`.
3. **Gerenciamento de Ativos (Investimentos):**
   - Acesse a aba "Portfolio".
   - *Exemplo de entrada:* Selecione "Adicionar Ativo", Ticker: `PETR4.SA` (Ação), Quantidade: `100`, Preço Médio Pago: `R$ 35,00`.
   - *Saída:* O sistema consome a API do Yahoo Finance para buscar a cotação exata atual, calcula o Lucro/Prejuízo da sua posição em tela e atualiza o gráfico de pizza de alocação financeira do patrimônio.
4. **Apuração de IR/DARF:**
   - Registre a venda de um ativo na tela "Gerenciar", informando preço unitário de venda, taxas, IRRF retido na nota e se a operação foi day trade.
   - *Exemplo de entrada:* Venda de `BOVA11` com lucro de `R$ 2.500`.
   - *Saída:* Na aba "Relatório", a seção "Apuração de Imposto de Renda" mostra resultado mensal, código DARF 6015, vencimento no último dia útil do mês seguinte e valor calculado.
5. **Metas Financeiras:**
   - Crie uma meta: Nome "Trocar de Carro", Valor Alvo: `R$ 60.000`, Prazo: `24 meses`.
   - *Saída:* O sistema simula a rentabilidade futura atrelada à taxa Selic e retorna quanto deverá ser poupado mensalmente, com alertas caso o valor mensal estoure a renda livre calculada.

## 5. Tratamento de Exceções e Programação Defensiva

O sistema possui um modelo de tratamento de falhas contínuo em suas camadas críticas:
- **Requisições de Rede e APIs (`src/services/`):** Utiliza blocos fechados de `try/except` que capturam as principais falhas da web (Ex: YFinance e Bacen).
  - `Timeout`, `ConnectionError`, `gaierror`: Se a rede cair ou o serviço estiver instável, esses erros são engolidos no backend e acionam o **Cache Offline** fallback. O sistema continua rodando com a última cotação salva em disco (`cache_api.json`).
  - `HTTPError`: Limitação de chamadas (Rate Limit/HTTP 429) tratada de forma silenciosa via Backoff Exponencial (tentativas de 2s, 4s, 8s de espera) sem que a View caia.
- **Camada de Apresentação (View/Streamlit):** Os formulários possuem filtros severos de entrada. Em caso de tipos errados (ex: string onde seria valor), é levantada a classe `ValidacaoError` com emissão apenas de alertas amigáveis amarelos (`st.warning()`), blindando a execução de stack traces complexos para o usuário final.
- **Apuração Tributária (`src/services/ir_service.py`):** O cálculo de IR valida datas e valores de venda, ignora registros incompletos, separa categorias tributárias, compensa prejuízos apenas dentro da modalidade correspondente e acumula imposto inferior a R$ 10 para meses posteriores.

---

## 6. Documentação (Doxygen)

A documentação técnica avançada do código base (classes, atributos, métodos e contratos) pode ser gerada via Doxygen, de forma automatizada pelo fluxo configurado no Makefile.

- **Como gerar e abrir automaticamente no navegador:**
  ```bash
  make docs-open
  ```
  *(Obs: Requer que o `doxygen` esteja previamente instalado no path do seu sistema operacional).*
- **Onde acessar:** O comando acima criará um diretório `docs/html/` e abrirá o arquivo `docs/html/index.html` no seu navegador padrão. (Caso queira apenas gerar os arquivos, utilize `make docs`).

---

## 7. Equipe e Contribuições

- **Henrique Lima:**
  - Arquitetura de base Orientada a Objetos e refatoração de heranças (`Transacao`).
  - Criação da interface interativa em Streamlit (telas de Dashboard, Portfólio, Fluxo de Caixa, Evolução e CRUD de Receitas/Despesas).
  - Implementação de recursos avançados: Otimização de Markowitz, dolarização de ativos, análise de correlação e integração de predição via IA (Mistral AI).
  - Manutenção do ambiente (configurações do venv, dependências) e resolução de bugs de interface, cálculos cambiais e isolamento de usuários.
  - Produção e edição do vídeo de demonstração final do projeto.
  - *Evidência de Commits:* Foco majoritário na configuração de base, no diretório `/src/pages` (View) e desenvolvimento dos serviços complexos e de visualização (commits referentes ao dashboard e otimização).

- **Yasmim Pereira:**
  - Arquitetura do `AtivoFactory` utilizando Design Patterns (Factory Method e Registry) para criação dinâmica de ativos.
  - Integrações com APIs (YFinance e Bacen) orientadas à resiliência: programação defensiva com retry, rate limit e cache local (JSON) como fallback offline.
  - Implementação do módulo de proventos (cálculo de Dividend Yield) e padronização do histórico OHLC com DataFrames.
  - Criação do serviço de taxas (Selic/CDI/IPCA) e criação de mensagens de erro amigáveis para a UI sem stack trace.
  - Inclusão de novas User Stories implementadas no projeto e apoio às atividades de depuração (debug).
  - *Evidência de Commits:* Atuação na construção dos serviços de conectividade (`bacen_client.py`, `yfinance_client.py`), factory e estruturação analítica dos dados.

- **Luiza Regi:**
  - Criação dos módulos e classes fundamentais de negócio (`cofrinho.py`, `fluxo_caixa.py`, `meta.py`, `despesa.py`, `receita.py`).
  - Estruturação do banco de dados em arquivos JSON para persistência.
  - Elaboração da documentação de User Stories, casos de testes End-to-End e criação do `Makefile` para automação do projeto.
  - Implementação inicial do backend e testes base.
  - Criação e manutenção da documentação técnica utilizando Doxygen.
  - Revisão, refinamento e atualização do README do projeto.
  - *Evidência de Commits:* Grande volume de commits no núcleo de negócios em `/src/` e forte atuação nos arquivos de configuração do sistema de teste e `Makefile`.

- **Frederico Coelho:**
  - Atualização dos modelos centrais e regras de negócio de `fluxo_caixa.py`, `cofrinho.py` e `transacao.py`.
  - Refatoração de caminhos e organização de arquivos do repositório (ex: estruturação do diretório de dados em `src/data/`).
  - Ajustes de inicialização do pacote (`__init__.py`).
  - Elaboração dos slides utilizados na apresentação final do projeto.
  - *Evidência de Commits:* Commits pontuais voltados a refatoração e correção de diretórios, regras de negócio de caixa e organização do pacote.

---

## 8. Ciclo de Desenvolvimento (Sprints) e Aprendizados

### Linha do Tempo das Sprints

- **Sprint 1 (Semanas 1 e 2 - Fundação e Modelagem):**
  - *Objetivos:* Modelagem Orientada a Objetos (UML/CRC), User Stories e estruturação do Git/Repositório.
  - *Entregas:* Arquitetura principal, Classes abstratas criadas (`Ativo`) suportando o pilar do Polimorfismo de Rendimentos para futuros cálculos.
- **Sprint 2 (Semanas 3 e 4 - Serviços e APIs):**
  - *Objetivos:* Integração de ponta a ponta com sistemas externos financeiros.
  - *Entregas:* Arquivo `yfinance_client.py` operante e download de séries históricas e cotações. Integração oficial com a API do Banco Central via `bacen_client.py` para as taxas de referência (Selic/CDI/IPCA).
- **Sprint 3 (Semanas 5 e 6 - UI, Funcionalidades e Resiliência):**
  - *Objetivos:* Lançamento da interface visual (Streamlit) e robustez do código.
  - *Entregas:* Telas do Dashboard e Carteira implementadas, lógica de controle de despesas e sistema em cache offline funcionando com programação defensiva sólida.
- **Sprint 4 (Semanas 7 e 8 - Refinamentos e Deploy Final):**
  - *Objetivos:* Otimização estatística e correção dos problemas de negócio encontrados nos cenários reais de uso do usuário.
  - *Entregas:* Integração da lib `scipy` para Markowitz (Cálculo de Covariância e Sharpe), resolução de bugs nas conversões da API e lançamento oficial Tag v1.0.0.

### Planejado × Realizado
- **Evolução de Requisitos (User Stories vs Implementação Final):** 
  Os artefatos em `docs/` (`user_stories.md` e cartões CRC) refletem a concepção e planejamento inicial (MVP) do sistema, focando nas lógicas internas, estrutura de dados e objetos principais. Durante o desenvolvimento, constatou-se que a arquitetura baseada em "Contratos" (Interfaces) estava flexível e robusta o suficiente para suportar uma evolução técnica natural e entregar maior valor. Com isso, ao invés de depender exclusivamente de cadastros manuais do usuário em todos os pontos (como visado inicialmente), a equipe aproveitou a oportunidade para integrar APIs financeiras em tempo real (YFinance, Banco Central). Essa iniciativa extrapolou positivamente o escopo inicial, proporcionando uma experiência automatizada e mais rica para o usuário final, mas mantendo a base arquitetural das histórias de usuário originais.
- **Decisões/Impedimentos Relevantes:**
  - *Desempenho e Assincronia:* No planejamento inicial, a intenção era realizar os downloads em fluxos paralelos nativos do Python para ganho de velocidade. Como a estrutura da biblioteca base YFinance possuía gargalos nativos em loteadas grandes e o Streamlit apresenta um ciclo de vida síncrono no seu loop principal de interface, isso causava travamentos. A decisão de desvio de rota foi fazer "batch requests" por blocos e centralizar as consultas no pacote de cache persistente.
  - *Conflitos em Parsing Financeiro (SGS/Bacen):* Houve uma discrepância de *locale* (fuso/ponto flutuante) ao tratar números formatados em pt-BR versus cálculos do pandas, sendo corrigido em revisões focadas.

### Evidências no GitHub
- Os ciclos foram estritamente atrelados a fluxos de `issues`, `milestones` correspondentes com cada Sprint, além de processos de revisão em *Pull Requests*.
- **Release/Tag Final:** Versão consolidada disponível na tag oficial **`v1.1.0`** no GitHub (Repositório -> Tags).
