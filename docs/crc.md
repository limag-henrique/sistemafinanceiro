# Cartões CRC — Sistema Financeiro

CRC (Class-Responsibility-Collaborator) descreve o que cada classe faz e com quem ela colabora.

---

## Fluxo de Caixa

| **Classe: Transacao (Base)** | |
| :--- | :--- |
| **Responsabilidades** | **Colaboradores** |
| Guarda valor, data e descrição. | Nenhum. |
| Serve de modelo para Receita e Despesa. | |
| Não aceita valor negativo ou zero. | |

| **Classe: Receita (herda de Transacao)** | |
| :--- | :--- |
| **Responsabilidades** | **Colaboradores** |
| Diferencia receita fixa de variável. | GerenciadorFinanceiro. |
| Salva e carrega dados em JSON via `to_dict` / `from_dict`. | |

| **Classe: Despesa (herda de Transacao)** | |
| :--- | :--- |
| **Responsabilidades** | **Colaboradores** |
| Categoriza o gasto (essencial, lazer, educação). | GerenciadorFinanceiro. |
| Salva e carrega dados em JSON via `to_dict` / `from_dict`. | |

| **Classe: GerenciadorFinanceiro** | |
| :--- | :--- |
| **Responsabilidades** | **Colaboradores** |
| Guarda a lista de transações do mês. | Receita, Despesa. |
| Calcula saldo (receitas − despesas). | |
| Calcula quanto sobra para investir. | |

---

## Metas / Cofrinho

| **Classe: MetaFinanceira** | |
| :--- | :--- |
| **Responsabilidades** | **Colaboradores** |
| Guarda valor alvo, prazo e saldo acumulado. | taxa_service, bacen_client. |
| Calcula aporte mensal necessário por juros compostos. | |
| Usa taxa padrão se a API do BCB cair. | |

---

## Investimentos

| **Classe: Ativo (ABC — contrato base)** | |
| :--- | :--- |
| **Responsabilidades** | **Colaboradores** |
| Define a interface obrigatória para todos os ativos. | AtivoFactory, PortfolioService. |
| Declara como abstratos: `get_ticker`, `get_nome`, `get_tipo`, `preco_atual`, `valor_mercado`, `retorno_estimado`, `historico_precos`, `to_dict`, `from_dict`. | |

| **Classe: AtivoNegociavel (herda de Ativo)** | |
| :--- | :--- |
| **Responsabilidades** | **Colaboradores** |
| Implementa comportamento comum de Acao e FII. | yfinance_client, cache_service. |
| Busca preço atual via yfinance com fallback para preço de compra. | |
| Elimina duplicação de código entre Acao e FII. | |

| **Classe: Acao (herda de AtivoNegociavel)** | |
| :--- | :--- |
| **Responsabilidades** | **Colaboradores** |
| Representa ações, BDRs e criptomoedas. | AtivoNegociavel, AtivoFactory, PortfolioService. |
| Retorna tipo "Ação". | |

| **Classe: FII (herda de AtivoNegociavel)** | |
| :--- | :--- |
| **Responsabilidades** | **Colaboradores** |
| Representa FIIs e ETFs. | AtivoNegociavel, AtivoFactory, PortfolioService. |
| Retorna tipo "FII". | |

| **Classe: RendaFixa (herda de Ativo)** | |
| :--- | :--- |
| **Responsabilidades** | **Colaboradores** |
| Guarda taxa anual, indexador, prazo e banco emissor. | bacen_client, AtivoFactory, PortfolioService. |
| Calcula rendimento por juros compostos descontando taxa de administração. | |
| Suporta percentual do CDI (ex: 110% do CDI). | |

| **Classe: AtivoFactory** | |
| :--- | :--- |
| **Responsabilidades** | **Colaboradores** |
| Cria instâncias de Acao, FII ou RendaFixa a partir de dict ou parâmetros. | Acao, FII, RendaFixa. |
| Usa Registry para suportar novos tipos sem modificar o código existente. | |
| Centraliza a lógica de criação usada pelo storage_service e pela UI. | |

---

## Serviços

| **Classe: PortfolioService** | |
| :--- | :--- |
| **Responsabilidades** | **Colaboradores** |
| Normaliza ativos do JSON para objetos Python. | AtivoFactory, yfinance_client. |
| Calcula valor de mercado e rendimento total da carteira. | |
| Atualiza preços de todos os ativos em lote. | |

| **Classe: StorageService** | |
| :--- | :--- |
| **Responsabilidades** | **Colaboradores** |
| Salva e carrega dados por usuário em JSON. | Persistencia, AtivoFactory. |
| Isola os dados de cada usuário em pastas separadas. | |

| **Classe: UsuarioService** | |
| :--- | :--- |
| **Responsabilidades** | **Colaboradores** |
| Gerencia cadastro, login e sessão de usuários. | StorageService. |
| Valida credenciais e mantém o usuário logado na sessão do Streamlit. | |

| **Classe: Persistencia** | |
| :--- | :--- |
| **Responsabilidades** | **Colaboradores** |
| Salva e carrega arquivos JSON em `src/data/`. | StorageService. |
| Cria o diretório automaticamente se não existir. | |

---

## Integrações Externas

| **Módulo: yfinance_client** | |
| :--- | :--- |
| **Responsabilidades** | **Colaboradores** |
| Busca preço atual, histórico OHLCV e proventos via Yahoo Finance. | cache_service, AtivoNegociavel, PortfolioService. |
| Normaliza tickers `.SA` da B3 automaticamente. | |
| Retry com backoff, rate limit e fallback para cache offline. | |

| **Módulo: kraken_client** | |
| :--- | :--- |
| **Responsabilidades** | **Colaboradores** |
| Busca preços de criptomoedas em tempo real via WebSocket da Kraken (API v2). | cache_service, PortfolioService. |
| Converte tickers para o padrão Kraken (ex: `BTC-USD` → `BTC/USD`). | |
| Usa WebSocket assíncrono com timeout de 3s para não travar o Streamlit. | |
| Wrapper síncrono (`buscar_precos_kraken`) compatível com o loop do Streamlit. | |

| **Módulo: taxa_service** | |
| :--- | :--- |
| **Responsabilidades** | **Colaboradores** |
| Busca Selic, CDI e IPCA via API do Banco Central (SGS). | cache_service, markowitz. |
| Retry com backoff e fallback para cache offline. | |

| **Módulo: bacen_client** | |
| :--- | :--- |
| **Responsabilidades** | **Colaboradores** |
| Busca CDI e IPCA para cálculos de renda fixa. | cache_service, RendaFixa, MetaFinanceira. |
| Cache Streamlit (`@st.cache_data`) para evitar requisições repetidas. | |

| **Módulo: cache_service** | |
| :--- | :--- |
| **Responsabilidades** | **Colaboradores** |
| Persiste o último valor conhecido de cada endpoint em `src/data/cache_api.json`. | yfinance_client, kraken_client, taxa_service, bacen_client. |
| Retorna valor em cache quando a API falha (fallback offline). | |

| **Módulo: proventos_service** | |
| :--- | :--- |
| **Responsabilidades** | **Colaboradores** |
| Extrai histórico de dividendos via yfinance. | yfinance_client, cache_service. |
| Calcula DY dos últimos 12 meses e proventos totais da posição. | |
