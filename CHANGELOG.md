# Changelog

Este arquivo documenta as mudanças relevantes do projeto
Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/).

---

## [v1.1.0] — 10 de junho de 2026



## Adicionado

### Investimentos e portfolio

- Novo fluxo de cadastro de investimentos separando melhor ativos nacionais, ativos dolarizados, renda fixa e ativos personalizados.
- Registro de aportes em investimentos existentes, com historico por data, valor, preco unitario e quantidade.
- Edicao de aportes anteriores dentro do fluxo de gerenciamento de investimentos.
- Calculo de preco medio a partir dos aportes registrados.
- Suporte a venda parcial ou total de ativos, mantendo historico de itens vendidos com `status`.
- Separacao entre ativos ativos e vendidos no relatorio, evitando que vendas sejam tratadas como posicao atual.
- Tratamento mais completo de ativos em USD, incluindo valor pago em reais, cotacao do dolar e lucro em USD/BRL.
- Consulta de precos de criptomoedas via WebSocket da Kraken.
- Sugestao de preco historico para aportes com base na data informada, sem cair automaticamente para o preco atual quando nao ha dado historico.
- Calculo de proventos recebidos desde a compra, respeitando datas e quantidades de aportes.

### Analises de carteira

- Aba de otimizacao de carteira por Markowitz no relatorio de portfolio.
- Exibicao de pesos sugeridos, retorno esperado, risco anualizado e indice de Sharpe.
- Analise de correlacao entre ativos da carteira.
- Sugestao de ativos descorrelacionados para diversificacao.
- Projecao de crescimento patrimonial em cenarios esperado, otimista e pessimista.
- Analise de carteira via IA usando Mistral AI com chave informada pelo usuario.

### Receitas, despesas e fluxo de caixa

- Lancamentos recorrentes para receitas e despesas, com quantidade de repeticoes.
- Exibicao de repeticoes futuras agrupadas por mes e categoria.
- Categoria `investimento` no gerenciamento de despesas.
- Melhor integracao do fluxo de caixa com o saldo disponivel para aportes.

### Metas financeiras

- Vinculo de metas a multiplos ativos da carteira.
- Atualizacao do valor atual da meta a partir dos ativos vinculados.
- Aporte em meta integrado ao fluxo de caixa e persistido como despesa.
- Previsao de conclusao das metas considerando saldo disponivel e rendimento dos ativos.

### Interface e experiencia do usuario

- Componente de input monetario com mascara brasileira (`R$`, centavos e separadores pt-BR).
- Aplicacao da mascara de valores em formularios financeiros.
- Remodelamento do gerenciamento de investimentos.
- Melhorias visuais na pagina inicial, pagina de login, botoes, mensagens e organizacao em grade.
- Realocacao e reorganizacao de graficos e informacoes do dashboard.
- Mensagens de sucesso via toast apos acoes com `st.rerun()`.

### Documentacao

- Inclusao do `Doxyfile` e documentacao HTML gerada pelo Doxygen em `docs/html`.
- Novo arquivo `docs/crc.md` com cartoes CRC em Markdown.
- Atualizacao do `README.md` com descricoes, instrucoes, contribuicoes, screenshots e referencia a nova versao.
- Inclusao de imagens do sistema em `docs/img`.
- Reorganizacao de user stories em `docs/user_stories.md`.

### Testes

- Nova suite de testes para `PortfolioService`.
- Testes de otimizacao Markowitz, incluindo retorno recente, candle do dia atual e alocacao com retornos negativos.
- Testes de fluxo completo envolvendo receitas, despesas, investimentos, aportes e metas.
- Testes de integracao entre metas, cofrinho e fluxo de caixa.
- Testes para inteligencia, validadores e fluxo de caixa.

## Alterado

### Arquitetura e dominio

- `src/fluxo_caixa.py` foi movido para `src/models/fluxo_caixa.py`.
- `src/data/renda_fixa_br.py` foi movido para `src/services/renda_fixa_br.py`.
- Modelos de `Receita` e `Despesa` passaram a validar categorias, datas e valores usando validadores reutilizaveis.
- Modelos de ativos passaram a armazenar dados adicionais de aportes, operacoes em USD e valor efetivamente pago.
- `PortfolioService` passou a centralizar normalizacao de investimentos, tickers de cotacao, cotacao do dolar, precos pendentes, proventos e calculos de rendimento.
- `TransacaoService` passou a concentrar CRUD de receitas/despesas e a aplicacao de aportes em metas.

### Markowitz e dados de mercado

- Otimizacao Markowitz passou a usar retorno esperado ajustado por comportamento recente.
- Preparacao de retornos passou a ignorar o candle do dia atual quando ele ainda pode estar incompleto.
- Otimizacao evita alocar em ativos com retorno esperado negativo quando ha alternativas melhores.
- Integracoes de cotacao passaram a lidar melhor com tickers B3, sufixo `.SA`, tickers fracionarios e cache antigo.
- Cache de API ganhou arquivo local inicial em `src/data/cache_api.json`.

### UI e relatorios

- Relatorio de portfolio passou a exibir retorno calculado, retorno real, lucro em USD, status de IR e dados de venda.
- Totais de portfolio agora consideram somente investimentos ativos nas visoes de posicao atual.
- Pagina inicial passou a consolidar melhor receitas, despesas, fluxo, metas e investimentos.
- Formularios de receitas e despesas foram reorganizados para suportar repeticao e categorias.

## Corrigido

- Percentual de rendimento de ativos dolarizados agora usa corretamente a base paga em reais, evitando distorcoes por diferencas de cambio.
- Soma incorreta de ativos USD/BRL e variacao cambial no portfolio.
- Ativos vendidos deixaram de ser contabilizados no total atual da carteira.
- Falhas ao localizar ativo nos relatorios e na pagina inicial.
- Ligacao entre metas e pagina inicial.
- Meta com ativo vinculado deixando valor estatico quando o investimento era apagado.
- Previsao de conclusao de metas com calculos inconsistentes.
- Edicao de data do ativo no gerenciamento de investimentos.
- Renda fixa com prazo de validade e calculo de rendimento.
- Problemas de portfolio e Markowitz encontrados em revisao manual.
- Falhas de integracoes e inteligencia ao executar o sistema em outra maquina.
- Mensagens excessivas ou ruidosas no terminal e na interface.

## Removido

- Arquivos antigos de teste manual na raiz, como `test_clean.py`, `test_new_user.py` e `src/teste_backend.py`.
- Documento antigo `docs/teste_e2e.md`.
- PDF antigo de CRC substituido por documentacao em Markdown.
- Dados de usuarios de teste e arquivos auxiliares desnecessarios foram limpos ou reorganizados.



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