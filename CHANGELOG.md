# Changelog

Este arquivo documenta as mudanças relevantes do projeto
Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/).

---

## [v1.1.0] — 10 de junho de 2026

### Funcionalidades novas

- Integração com **Kraken** via WebSocket para cotações de criptomoedas em tempo real (`src/services/kraken_client.py`)
- Máscara de input para todos os campos de valores monetários do sistema
- Coluna de **Proventos (R$)** no relatório de portfolio — proventos agora computados no rendimento de Ações e FIIs

### Correções

- **Markowitz:** algoritmo agora é determinístico — resultados consistentes a cada execução
- **Markowitz:** aviso exibido antes do botão quando há menos de 2 ativos de renda variável
- **Portfolio:** percentual de rendimento agora considera taxas de câmbio diferentes para calcular lucro em ativos dolarizados
- **Portfolio:** colunas da tabela de ativos corrigidas e reorganizadas
- **Coluna Lucro US$:** exibe "-" para ativos negociados em real em vez de "US$ +0.00"
- **BTC-USD:** classificado corretamente como "Criptomoeda" em vez de "Ação"
- **Status IR:** detalhado por tipo de ativo — "Tributável (Ações > 20k) (15.0%)", "Retido na Fonte (Tabela Regressiva) (17.5%)", "Tributável (Exterior/Offshore) (15.0%)"
- **Análise de Correlação:** justificativas personalizadas por ativo sugerido
- **Gráficos:** datas exibidas em português (pt-BR)

### Documentação

- `docs/user_stories.md` atualizado com US07–US21 (carteira, proventos, Markowitz, autenticação, IA, IR)
- `docs/crc.md` criado com cartões CRC completos em formato de tabela, incluindo `kraken_client`
- `docs/CRC Yasmim - Página1.pdf` removido (substituído pelo `crc.md`)
- Screenshots do sistema adicionados em `docs/img/`
- README atualizado com instruções, arquitetura e descrição das funcionalidades

---

## [v1.0.0] — 3 de junho de 2026

### Funcionalidades novas

#### Módulo de Investimentos
- Classe base abstrata `Ativo` com contrato completo (ABC) em `src/contratos/ativo.py`
- Subclasses `Acao`, `FII` e `RendaFixa` implementando polimorfismo de rendimento
- Classe intermediária `AtivoNegociavel` eliminando duplicação entre `Acao` e `FII`
- `AtivoFactory` com padrão Factory Method + Registry para criação dinâmica de ativos (`src/factory/ativo_factory.py`)

#### Integração Yahoo Finance (`src/services/yfinance_client.py`)
- `buscar_preco_atual(ticker)` — preço mais recente por ticker
- `buscar_ohlc(ticker, inicio, fim, periodo)` — histórico OHLCV como `pandas.DataFrame` padronizado
- `buscar_historico_datas(ticker, inicio, fim)` — histórico como `list[dict]` (contrato `Ativo`)
- `buscar_fechamentos_multiplos(tickers)` — DataFrame com múltiplos tickers alinhados por data
- `buscar_precos_multiplos(tickers)` — atualização em lote da carteira
- `buscar_info(ticker)` — metadados do ativo (nome, tipo, DY, P/VP)
- `buscar_ativos_por_nome(query)` — autocomplete de ativos para a UI
- Normalização automática de tickers `.SA` para ativos da B3
- Índice `DatetimeIndex` sem timezone em todos os DataFrames retornados

#### Integração BCB/SGS (`src/services/taxa_service.py`, `src/services/bacen_client.py`)
- `obter_taxa_selic_cdi()` — Meta Selic anual em decimal (série 432)
- `obter_cdi()` — CDI anual em decimal (série 12)
- `obter_ipca()` — IPCA anualizado via juros compostos (série 433)
- `obter_taxas()` — Selic, CDI e IPCA com data de referência e flag `do_cache`
- `buscar_taxa_cdi()` e `buscar_taxa_ipca()` com `@st.cache_data` para a UI
- `calcular_rendimento_renda_fixa()` com suporte a percentual do CDI

#### Módulo de Proventos (`src/services/proventos_service.py`)
- `buscar_proventos(ticker)` — histórico completo de dividendos via yfinance
- `calcular_dy_12m(ticker, preco)` — Dividend Yield dos últimos 12 meses
- `calcular_dy_posicao(ativo)` — proventos e DY considerando a posição do usuário
- `resumo_proventos(ticker, quantidade)` — dados completos para exibição no Streamlit

#### Cache Offline (`src/services/cache_service.py`)
- `salvar_valor(chave, valor)` — persiste último valor conhecido em `src/data/cache_api.json`
- `obter_valor(chave)` — lê do cache quando a API falha
- `obter_entrada_completa(chave)` — retorna valor + timestamp para exibição na UI
- Integrado em `yfinance_client`, `taxa_service` e `bacen_client`

#### Otimização de Carteira (`src/services/markowitz.py`)
- `preparar_dados_retornos(tickers, periodo)` — retornos diários via `pct_change()`
- `calcular_estatisticas(df_retornos)` — retorno médio anual e matriz de covariância
- `otimizar_portfolio(tickers, taxa_livre_risco)` — maximização do Índice de Sharpe via `scipy.optimize`

### Correções

- **Parsing BCB:** corrigido tratamento de vírgula como separador decimal (pt-BR)
- **CDI:** removida conversão mensal→anual incorreta — série 12 já retorna valor anual
- **Timezone:** removido fuso horário do índice de todos os DataFrames do yfinance
- **Conexões HTTP:** adicionado `finally: response.close()` em todas as chamadas para evitar vazamento
- **Colunas ausentes:** verificação de colunas obrigatórias no retorno do yfinance antes de processar

### Programação Defensiva

- `try/except` específico por tipo de erro em todas as chamadas de API:
  - `Timeout` — rede lenta ou serviço indisponível
  - `ConnectionError` / `gaierror` — sem internet ou falha de DNS
  - `HTTPError` — respostas 4xx/5xx
  - `JSONDecodeError` — resposta não é JSON válido
  - `ValueError` — dado retornado fora do intervalo esperado
- Retry automático com backoff exponencial (até 3 tentativas: 2s → 4s → 8s)
- Rate limit (HTTP 429) com respeito ao header `Retry-After`
- Falha de DNS interrompe imediatamente
- Erros 4xx fixos interrompem imediatamente

### Interface (Streamlit)

- `exibir_erro_amigavel(erro, contexto)` — mensagens por tipo de exceção, sem stack trace para o usuário
- `exibir_aviso_cache(endpoint, atualizado_em)` — aviso quando dado vem do cache offline
- `exibir_sucesso(mensagem)` e `exibir_info_offline()` — helpers padronizados
- `ValidacaoError` exibido como `st.warning` (amarelo)
- Detalhes técnicos escondidos em expander colapsado

### Documentação

- `docs/yfinance_client.md` — documentação completa de `buscar_ohlc` e demais funções
- `docs/user_stories.md` — user stories US01–US06
- Docstrings no padrão Google em todos os módulos novos