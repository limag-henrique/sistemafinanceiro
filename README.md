### Visão Geral do Sistema Financeiro

**1. Controle de Entradas e Saídas**

- **Receitas:** Registro dos ganhos fixos e variáveis.
- **Despesas:** Separação dos gastos por categoria (essenciais, lazer, etc.).
- **Balanço:** O sistema calcula quanto sobra pra poder investir.

**2. Carteira de Investimentos**

- **Acompanhamento:** Veja os ativos que você tem e os que já vendeu.
- **Cotações:** Preços atualizados pela API do Yahoo Finance.

**3. Otimização de Carteira**

- **Diversificação:** O sistema sugere ativos diferentes entre si pra diminuir o risco.
- **Projeção:** Estimativa de crescimento baseada em dados do passado.

**4. Cofrinhos (Metas)**

- **Vários objetivos:** Crie caixas separadas (ex: "Carro", "Casa", "Reserva").
- **Sugestão:** O sistema cruza o valor da meta, o prazo e o perfil de risco pra sugerir onde colocar o dinheiro.
- **Viabilidade:** Calcula se dá pra bater a meta com os aportes mensais.

---

### Como foi feito

**Arquitetura do Projeto**

- **Orientação a Objetos:** Classe base `Ativo` com subclasses `Acao`, `FII`, `RendaFixa`. Polimorfismo nos cálculos de rendimento.
- **Modelagem:** User Stories e Cartões CRC pra definir as classes antes de programar.
- **Tratamento de erros:** Blocos `try-except` nas chamadas de API pra lidar com falhas de rede.
- **Organização:** GitHub com commits frequentes, além de scripts diretos e um Makefile pra rodar o projeto.

**Tecnologias usadas**

- **Dados:** `pandas` e `numpy` pra trabalhar com o histórico financeiro.
- **Otimização:** `scikit-learn` ou `scipy.optimize` pra calcular a distribuição ideal da carteira (Markowitz).
- **APIs:**
    - **yfinance:** Dados de ações, FIIs, ETFs e Cripto da B3 (sufixo `.SA`).
    - **API do Banco Central:** Taxa Selic, IPCA e CDI atuais.
- **Interface:**
    - **Streamlit:** Dashboard interativo que mostra gráficos e dados financeiros direto no navegador.

---

### Como rodar o sistema

Escolha a opção adequada para o seu sistema operacional:

#### Opção 1: Windows (PowerShell ou Prompt de Comando - CMD)

1. **Instale as dependências** (só precisa fazer na primeira vez):
   ```powershell
   python -m venv .venv
   .venv\Scripts\python -m pip install --upgrade pip
   .venv\Scripts\python -m pip install -r requirements.txt
   ```

2. **Rode o sistema**:
   ```powershell
   .venv\Scripts\python -m streamlit run src/app.py
   ```

#### Opção 2: Linux / macOS (ou Windows com suporte a Make)
Se o seu terminal possuir suporte ao comando `make`:

1. **Instale as dependências**:
   ```bash
   make install
   ```
2. **Rode o sistema**:
   ```bash
   make run
   ```

---

Depois de rodar, o sistema vai abrir automaticamente no seu navegador. Se não abrir, é só acessar `http://localhost:8501`.

