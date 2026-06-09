# Sistema Financeiro e Gestão de Investimentos

<<<<<<< HEAD
[Link do Vídeo de Demonstração (se possui limite, considerar só os primeiros 5 min)](https://drive.google.com/file/d/1DtaWoGiX8aYtY3E3D5qI6Yujjf9HMpPs/view?usp=sharing)
---

## 1. Descrição do Projeto

O sistema foi implementado para suportar cenários reais de acompanhamento financeiro, incluindo:

- cadastro e cálculo de receitas e despesas;
- acompanhamento do saldo disponível para aporte;
- gestão de metas financeiras (cofrinho);
- consulta e acompanhamento de ativos e carteira;
- integração com fontes externas como Yahoo Finance e Banco Central (via serviços em `src/services/`).

O objetivo principal é oferecer uma ferramenta acadêmica e funcional para simulação e acompanhamento de finanças pessoais, mantendo a lógica separada em módulos e favorecendo testes automatizados.
=======
[Link do Vídeo de Demonstração (se o limite pontuar, considerar só os primeiros 5 min)](https://drive.google.com/file/d/1lvhCmMNL6Vd6hbValZWJa7xLvFc0a1ms/view?usp=sharing)
>>>>>>> 6dbe0fac42d9a8c2637082fe62f95ec70e85f9f6

---

## 2. Tecnologias Utilizadas

As tecnologias e bibliotecas observadas no projeto são:

- Python 3.10+
- Streamlit (interface web interativa)
- pandas e numpy (manipulação e cálculo de dados)
- matplotlib e plotly (visualização)
- requests, yfinance, scipy, scikit-learn
- openai (integração com IA, quando presente nos serviços)
- customtkinter (presente no requirements, mas a interface principal do projeto está baseada em Streamlit)
- pytest (testes automatizados)
- Doxygen (geração de documentação técnica)

Ferramentas de automação:

- Makefile (`make install`, `make run`, `make test`, `make docs`)
- Git e GitHub (histórico de commits e tags)

---

## 3. Estrutura do Projeto

A organização atual do repositório é a seguinte:

<<<<<<< HEAD
- `src/` — aplicação principal e módulos de negócios.
  - `app.py` — ponto de entrada da interface Streamlit e autenticação de usuário.
  - `pages/` — telas de navegação (receitas, despesas, metas, investimentos, relatório).
  - `services/` — integração com APIs, persistência, regras de negócio e validações.
  - `models/` — classes de domínio como receitas, despesas, metas, fluxos de caixa e ativos.
  - `factory/` — implementação de padrões como Factory Method e Registry para criação de ativos.
  - `contratos/` — abstrações base (ABC) que funcionam como contratos de interface, substituindo o conceito de `include/` em projetos Python.
  - `data/` — dados locais e cache persistido.
- `tests/` — testes automatizados para fluxo, validações, integração e autenticação.
- `docs/` — documentação de suporte, user stories e artefatos do projeto.
- `docs/html/` — documentação gerada pelo Doxygen.
- `scripts/` — utilitários auxiliares de manutenção/refatoração.
=======
- `make install`
- `make run`
- `make test`
- `make docs`
- `make docs-open`
>>>>>>> 6dbe0fac42d9a8c2637082fe62f95ec70e85f9f6

Relação entre os módulos:

- a interface em `src/app.py` e em `src/pages/` consome os serviços de `src/services/`;
- os serviços usam os modelos em `src/models/` e as abstrações em `src/contratos/`;
- a persistência local é feita por módulos específicos em `src/services/` e grava dados em diretórios sob `src/data/` ou em pastas do usuário;
- os testes validam regras de negócio e integração com persistência e fluxos principais.

---

## 4. Funcionalidades Implementadas

Com base no código-fonte e nos testes, as funcionalidades atualmente entregues incluem:

- cadastro e cálculo de receitas e despesas;
- cálculo de saldo e saldo disponível para aporte;
- gerenciamento de metas financeiras (valor alvo, prazo, montante atual e simulação de aporte);
- interface Streamlit com navegação entre páginas principais;
- suporte a ativos e carteira de investimentos;
- integração com Yahoo Finance para consulta de preços, proventos e cotações;
- integração com serviços de taxas (Selic, CDI, IPCA) via Banco Central/SGS;
- cache local para redução de dependência de conexão;
- utilização de classes abstratas e design patterns para separar abstrações e implementação;
- testes automatizados para fluxo de caixa, validação e integração.

---

## 5. Funcionalidades Fora do Escopo

As limitações e pontos fora do escopo evidenciados no projeto são:

- sistema multiusuário com controle de permissões avançado em ambiente remoto;
- integração direta com corretoras via Open Finance;
- emissão oficial de DARF/B3 ou cálculo fiscal regulamentado;
- deploy em produção com infraestrutura remota persistente;
- documentação de vídeo de demonstração ainda precisa ser confirmada e inserida no repositório.

Essas funcionalidades podem ser consideradas melhorias futuras para a próxima versão.

---

## 6. Compilação e Execução

O projeto fornece os seguintes alvos no Makefile:

```bash
make
make run
make test
make docs
make clean
```

O comando `make` está definido como alias de `make install` e executa a criação do ambiente virtual e a instalação das dependências.

### Comandos disponíveis

1. `make install`
   - cria o ambiente virtual `.venv`;
   - atualiza o pip;
   - instala as dependências listadas em `requirements.txt`.

2. `make run`
   - executa a aplicação principal com:
     `python -m streamlit run src/app.py`.

3. `make test`
   - executa os testes automatizados com pytest.

4. `make docs`
   - gera a documentação técnica com Doxygen.

5. `make clean`
   - remove o ambiente virtual e arquivos temporários em `__pycache__`.

---

## 7. Instalação

Passo a passo para preparar o ambiente local:

1. Verifique se o Python 3.10+ está instalado.
2. Instale o Make (ou use os comandos equivalentes diretamente no terminal).
3. Crie o ambiente virtual e instale dependências:

   ```bash
   make install
   ```

   Alternativamente, em Windows PowerShell:

   ```powershell
   python -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```

4. Execute a aplicação:

   ```bash
   make run
   ```
<<<<<<< HEAD

5. Abra o navegador na URL exibida pelo Streamlit (normalmente `http://localhost:8501`).
=======
3. Executar testes:
   ```bash
   make test
   ```
4. Gerar e acessar a documentação Doxygen no navegador:
   ```bash
   make docs-open
   ```

### Alternativa de instalação e exeução sem o Make
>>>>>>> 6dbe0fac42d9a8c2637082fe62f95ec70e85f9f6

---

## 8. Exemplos de Uso

### Exemplo 1 — Cadastro de receita e despesa

Entrada do usuário:

```text
Receita: Salário = R$ 1.000,00
Despesa: Mercado = R$ 250,00
```

Processamento:

- o sistema soma receitas e despesas;
- calcula o saldo líquido;
- disponibiliza o valor que pode ser aplicado como aporte.

Saída esperada:

```text
Saldo: R$ 750,00
Saldo disponível para aporte: R$ 150,00
```

### Exemplo 2 — Criação de uma meta financeira

Entrada do usuário:

```text
Nome: Reserva de Emergência
Valor alvo: R$ 3.000,00
Prazo: 12 meses
Montante atual: R$ 0,00
```

Processamento:

- a meta é registrada no modelo de domínio;
- o sistema calcula a contribuição mensal necessária com base nas regras de negócio e nas taxas disponíveis.

Saída esperada:

```text
Aporte mensal estimado: valor calculado conforme taxa e prazo
Progresso da meta: percentual acumulado da meta atingida
```

### Exemplo 3 — Consulta de investimento

Entrada do usuário:

```text
Ticker: PETR4.SA
Quantidade: 100
Preço médio pago: R$ 35,00
```

Processamento:

- o sistema consulta a API da Yahoo Finance;
- calcula o valor atual e o rendimento da posição;
- atualiza a visão do usuário em tempo real, quando a conexão está disponível.

Saída esperada:

```text
Preço atual consultado da API
Valor total da posição
Lucro/prejuízo estimado
```

---

## 9. Tratamento de Exceções e Programação Defensiva

O projeto apresenta mecanismos de proteção em várias camadas. Os principais pontos identificados no código são:

- `src/exceptions.py` — definição de exceções específicas do domínio, como `ValidacaoError`, `DominioError`, `PersistenciaError`, `APIExternaError`, `OtimizacaoError` e `AutenticacaoError`.
- `src/services/validadores.py` — validação de entrada como datas, valores positivos e tickers válidos.
- `src/pages/` — uso de `try/except` para capturar erros de interação e exibir mensagens amigáveis na interface.
- `src/services/cache_service.py` e integrações como `yfinance_client.py`, `taxa_service.py`, `bacen_client.py` — fallback para cache local quando a rede ou uma API externa falha.
- `src/services/ui_helpers.py` — tratamento de mensagens para o usuário sem exposição de stack trace.

Proteções observadas:

- validação de dados de entrada antes de processar regras de negócio;
- captura de exceções de rede e API;
- persistência local em arquivos JSON;
- mensagens amigáveis para erros de usuário e erro de serviço;
- uso de classes de exceção para separar erro de validação, erro de negócio e erro de integração.

Pontos que merecem documentação adicional:

- detalhes específicos das políticas de retry e backoff em `src/services/`;
- comportamento exato do cache em cenários offline;
- regra de conversão entre valores em BRL e USD quando o ativo é dolarizado.

---

## 10. Testes

Os testes automatizados do projeto estão localizados em `tests/` e podem ser executados com:

```bash
make test
```

### Organização dos testes

- `test_fluxo_caixa.py` — valida o fluxo de caixa e regras de polimorfismo.
- `test_fluxo_completo.py` — verifica integração entre receitas, despesas, metas e investimento.
- `test_integracao_meta_fluxo.py` — testa a integração entre fluxo, meta e persistência.
- `test_usuario_service.py` — valida autenticação e criação de usuário demo.
- `test_validadores.py` — verifica normalização de data, validação de valores e ticker.

### Cobertura disponível

A suíte atual cobre:

- regras de negócio de fluxo de caixa;
- validação de entradas e formatos;
- integração entre módulos de metas e transações;
- autenticação básica de usuário.

Observação: não foi possível confirmar, com os artefatos presentes, uma métrica formal de cobertura percentual em relatório separado. Esse ponto pode ser melhor documentado em uma próxima versão.

---

## 11. Documentação Doxygen

A documentação técnica do código pode ser gerada com:

```bash
make docs
```

O comando executa o Doxygen configurado via `Doxyfile` e gera os arquivos em:

```text
/docs/html/
```

Para visualizar a documentação, abra o arquivo:

```text
/docs/html/index.html
```

A documentação gerada contempla classes, contratos abstratos, serviços e módulos do projeto, especialmente as áreas de fluxo de caixa, ativos e integração financeira.

---

<<<<<<< HEAD
## 12. Equipe
=======
## 5. Tratamento de Exceções e Programação Defensiva

O sistema possui um modelo de tratamento de falhas contínuo em suas camadas críticas:
- **Requisições de Rede e APIs (`src/services/`):** Utiliza blocos fechados de `try/except` que capturam as principais falhas da web (Ex: YFinance e Bacen).
  - `Timeout`, `ConnectionError`, `gaierror`: Se a rede cair ou o serviço estiver instável, esses erros são engolidos no backend e acionam o **Cache Offline** fallback. O sistema continua rodando com a última cotação salva em disco (`cache_api.json`).
  - `HTTPError`: Limitação de chamadas (Rate Limit/HTTP 429) tratada de forma silenciosa via Backoff Exponencial (tentativas de 2s, 4s, 8s de espera) sem que a View caia.
- **Camada de Apresentação (View/Streamlit):** Os formulários possuem filtros severos de entrada. Em caso de tipos errados (ex: string onde seria valor), é levantada a classe `ValidacaoError` com emissão apenas de alertas amigáveis amarelos (`st.warning()`), blindando a execução de stack traces complexos para o usuário final.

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
>>>>>>> 6dbe0fac42d9a8c2637082fe62f95ec70e85f9f6

- **Henrique Lima:**
  - Arquitetura de base Orientada a Objetos e refatoração de heranças (`Transacao`).
  - Criação da interface interativa em Streamlit (telas de Dashboard, Portfólio, Fluxo de Caixa, Evolução e CRUD de Receitas/Despesas).
  - Implementação de recursos avançados: Otimização de Markowitz, dolarização de ativos, análise de correlação e integração de predição via IA (Mistral AI).
  - Manutenção do ambiente (configurações do venv, dependências) e resolução de bugs de interface, cálculos cambiais e isolamento de usuários.
  - Produção e edição do vídeo de demonstração final do projeto.

- **Yasmim Pereira:**
  - Arquitetura do `AtivoFactory` utilizando Design Patterns (Factory Method e Registry) para criação dinâmica de ativos.
  - Integrações com APIs (YFinance e Bacen) orientadas à resiliência: programação defensiva com retry, rate limit e cache local (JSON) como fallback offline.
  - Implementação do módulo de proventos (cálculo de Dividend Yield) e padronização do histórico OHLC com DataFrames.
  - Criação do serviço de taxas (Selic/CDI/IPCA) e criação de mensagens de erro amigáveis para a UI sem stack trace.
  - Inclusão de novas User Stories implementadas no projeto e apoio às atividades de depuração (debug).

- **Luiza Regi:**
  - Criação dos módulos e classes fundamentais de negócio (`cofrinho.py`, `fluxo_caixa.py`, `meta.py`, `despesa.py`, `receita.py`).
  - Estruturação do banco de dados em arquivos JSON para persistência.
  - Elaboração da documentação de User Stories, casos de testes End-to-End e criação do `Makefile` para automação do projeto.
  - Implementação inicial do backend e testes base.
  - Criação e manutenção da documentação técnica utilizando Doxygen.
  - Revisão, refinamento e atualização do README do projeto.

- **Frederico Coelho:**
  - Atualização dos modelos centrais e regras de negócio de `fluxo_caixa.py`, `cofrinho.py` e `transacao.py`.
  - Refatoração de caminhos e organização de arquivos do repositório (ex: estruturação do diretório de dados em `src/data/`).
  - Ajustes de inicialização do pacote (`__init__.py`).
  - Elaboração dos slides utilizados na apresentação final do projeto.

---

## 13. Ciclo de Desenvolvimento

### 13.1 Sprints

Com base no changelog e no histórico Git, o projeto foi organizado em ciclos de evolução que podem ser descritos como:

| Sprint | Período | Objetivo | Entregas realizadas |
| --- | --- | --- | --- |
| Sprint 1 | Inferido a partir da estrutura inicial do projeto e dos commits iniciais | modelagem, classes de domínio e organização do repositório | arquitetura principal, abstrações e estrutura básica de fluxo financeiro |
| Sprint 2 | Inferido a partir dos commits de integração com serviços externos | integração com APIs e dados financeiros | serviços para Yahoo Finance, Banco Central, taxas e cache |
| Sprint 3 | Inferido no histórico recente | interface e robustez do sistema | telas Streamlit, validações, tratamento de erro e fluxo de metas/investimentos |
| Sprint 4 | Inferido a partir das versões de release e refinamentos | otimização, ajustes de UX e consolidação | correções de bugs, refinamento visual e lançamento da versão consolidada |

### 13.2 Planejado x Realizado

- O que foi planejado: interface para gestão financeira, integração com cotações e taxas, módulos de metas e investimento.
- O que foi entregue: a implementação atual em `src/` e `tests/` confirma a presença desses módulos e do fluxo principal.
- Alterações de escopo: o histórico Git mostra correções de UX, ajustes de armazenamento e melhorias de integração, mas não registra um plano formal de sprints em issues/PRs no repositório local.
- Decisões técnicas: uso de cache local, abstrações em `src/contratos/`, validação de erros e separação entre serviços e interface.
- Impedimentos: o histórico indica ajustes e correções em integração, erros de cotações, tratamento de exceções e compatibilidade de ambiente, mas não fornece um log detalhado de impedimentos por sprint.

### 13.3 Aprendizados

- Aprendizados técnicos: integração com APIs externas exige tratamento defensivo e cache local.
- Aprendizados de arquitetura: a separação entre interface, domínio e persistência facilita testes e manutenção.
- Aprendizados sobre testes: os cenários de fluxo e integração demonstram a importância da validação automática.
- Aprendizados sobre trabalho em equipe: o histórico Git evidencia diferentes contribuições ao projeto, especialmente em interface, documentação e integração.
- Melhorias para a próxima versão: documentar melhor o vídeo, consolidar a cobertura de testes e formalizar sprint/issue/PR no repositório.

---

## 14. Conclusão

O projeto apresenta uma solução funcional e acadêmica para gestão financeira pessoal em Python, com foco em fluxo de caixa, investimentos, metas e integração com fontes financeiras externas. As implementações atuais mostram uma base sólida de arquitetura, testes e documentação, com oportunidades claras de melhoria em automação, evidência de cobertura e consolidação das contribuições da equipe.

---

## 15. Informações Pendentes a Confirmar pela Equipe

As seguintes informações ainda precisam ser validadas ou completadas para maximizar a qualidade da documentação:

2. períodos exatos de cada sprint em issues/PRs, se houver histórico formal;
3. métricas de cobertura de testes, caso sejam geradas em CI/CD;
4. descrição detalhada das decisões de cada sprint, quando o time desejar registrar o histórico de forma mais explícita.
