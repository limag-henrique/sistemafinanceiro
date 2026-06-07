"""
src/factory/ativo_factory.py
 
Factory para criação dinâmica de ativos financeiros.
 
Padrão utilizado: Factory Method + Registry
    - AtivoFactory.criar(dados)     → cria a partir de um dict salvo (JSON)
    - AtivoFactory.criar_acao(...)  → cria Acao com parâmetros explícitos
    - AtivoFactory.criar_fii(...)   → cria FII com parâmetros explícitos
    - AtivoFactory.criar_renda_fixa(...) → cria RendaFixa com parâmetros explícitos
    - AtivoFactory.registrar(tipo, cls) → permite registrar novos tipos sem alterar a factory
 
Por que Factory aqui?
    - A UI e o storage_service não precisam fazer if/elif para decidir qual classe criar
    - Adicionar um novo tipo (ex: ETF próprio, Cripto) é só registrar — sem tocar no resto
    - Centraliza validação de tipo em um único lugar
"""
 
from __future__ import annotations
 
from typing import Optional
 
from src.contratos.ativo import Ativo
from src.exceptions import ValidacaoError
 
 
# ---------------------------------------------------------------------------
# Registry de tipos — mapeamento tipo_string → classe
# ---------------------------------------------------------------------------
 
# Preenchido após importar as classes concretas (evita import circular)
_REGISTRY: dict[str, type[Ativo]] = {}
 
 
def _normalizar_tipo(tipo: str) -> str:
    """Normaliza a string de tipo para lookup no registry.
 
    Examples:
        >>> _normalizar_tipo("Ação")
        'acao'
        >>> _normalizar_tipo("FII")
        'fii'
        >>> _normalizar_tipo("Renda Fixa")
        'renda_fixa'
    """
    return (
        tipo.lower()
        .strip()
        .replace(" ", "_")
        .replace("ã", "a")
        .replace("ç", "c")
        .replace("é", "e")
        .replace("á", "a")
    )
 
 
def _popular_registry() -> None:
    """Preenche o registry com os tipos padrão do projeto.
 
    Importação local para evitar import circular com src.models.ativos.
    """
    if _REGISTRY:
        return  # já populado
 
    from src.models.ativos import Acao, FII, RendaFixa
 
    # Todos os aliases que podem aparecer no campo "tipo" do JSON
    _REGISTRY.update({
        "acao":        Acao,
        "ações":       Acao,
        "acoes":       Acao,
        "ação":        Acao,
        "bdr":         Acao,   # BDRs usam a mesma classe
        "criptomoeda": Acao,   # Cripto usa a mesma classe por ora
        "etf":         FII,    # ETFs usam FII (mesma lógica de cotas)
        "fii":         FII,
        "fundo":       FII,
        "renda_fixa":  RendaFixa,
        "renda fixa":  RendaFixa,
        "cdb":         RendaFixa,
        "lci":         RendaFixa,
        "lca":         RendaFixa,
        "cri":         RendaFixa,
        "cra":         RendaFixa,
        "tesouro":     RendaFixa,
        "debenture":   RendaFixa,
        "poupanca":    RendaFixa,
        "lc":          RendaFixa,
        "moeda":       RendaFixa,   # operações cambiais salvas como RendaFixa
    })
 
 
# ---------------------------------------------------------------------------
# Factory principal
# ---------------------------------------------------------------------------
 
class AtivoFactory:
    """Factory para criação de instâncias de Ativo a partir de dicts ou parâmetros.
 
    Uso básico:
        # A partir de um dict salvo (JSON do storage_service)
        ativo = AtivoFactory.criar(dados)
 
        # Com parâmetros explícitos
        acao = AtivoFactory.criar_acao("PETR4", quantidade=100, preco_compra=34.50, data_compra="2024-01-15")
        fii  = AtivoFactory.criar_fii("HGLG11", quantidade=50, preco_compra=165.00, data_compra="2024-03-01")
        rf   = AtivoFactory.criar_renda_fixa("CDB Banco X", valor_investido=5000.0, taxa_anual=0.135, data_compra="2024-01-01")
 
        # Registrar novo tipo
        AtivoFactory.registrar("coe", MinhaClasseCOE)
    """
 
    # ------------------------------------------------------------------
    # Método principal — cria a partir de dict
    # ------------------------------------------------------------------
 
    @staticmethod
    def criar(dados: dict) -> Ativo:
        """Cria um Ativo a partir de um dicionário salvo.
 
        Detecta o tipo pelo campo 'tipo' do dict e delega para
        o from_dict() da classe correspondente.
 
        Args:
            dados: dict com pelo menos o campo 'tipo' e os campos
                   necessários para a classe correspondente.
 
        Returns:
            Instância de Acao, FII ou RendaFixa.
 
        Raises:
            ValidacaoError: se 'tipo' estiver ausente ou não reconhecido.
 
        Examples:
            >>> ativo = AtivoFactory.criar({
            ...     "tipo": "Ação", "ticker": "PETR4", "nome": "PETR4",
            ...     "quantidade": 100, "preco_compra": 34.50,
            ...     "data_compra": "2024-01-15", "plataforma": "XP"
            ... })
            >>> type(ativo).__name__
            'Acao'
        """
        _popular_registry()
 
        tipo_raw = dados.get("tipo", "")
        if not tipo_raw:
            raise ValidacaoError(
                "Campo 'tipo' ausente ou vazio no dict do ativo. "
                "Não foi possível determinar qual classe criar."
            )
 
        tipo_norm = _normalizar_tipo(str(tipo_raw))
        cls = _REGISTRY.get(tipo_norm)
 
        if cls is None:
            tipos_disponiveis = sorted(set(_REGISTRY.keys()))
            raise ValidacaoError(
                f"Tipo de ativo '{tipo_raw}' não reconhecido. "
                f"Tipos disponíveis: {tipos_disponiveis}"
            )
 
        return cls.from_dict(dados)
 
    # ------------------------------------------------------------------
    # Métodos de criação explícita
    # ------------------------------------------------------------------
 
    @staticmethod
    def criar_acao(
        ticker: str,
        quantidade: float,
        preco_compra: float,
        data_compra: str,
        nome: Optional[str] = None,
        plataforma: str = "Não informada",
        operacao_usd: bool = False,
    ) -> "Acao":
        """Cria uma instância de Acao com parâmetros explícitos.
 
        Args:
            ticker:       código do ativo (ex: 'PETR4').
            quantidade:   número de ações compradas.
            preco_compra: preço unitário na compra.
            data_compra:  data no formato 'AAAA-MM-DD' ou 'DD/MM/AAAA'.
            nome:         nome de exibição (padrão: igual ao ticker).
            plataforma:   corretora (ex: 'XP', 'Clear').
            operacao_usd: True se o ativo é negociado em dólar.
 
        Returns:
            Instância de Acao.
 
        Examples:
            >>> acao = AtivoFactory.criar_acao("PETR4", 100, 34.50, "2024-01-15")
            >>> acao.get_tipo()
            'Ação'
        """
        _popular_registry()
        from src.models.ativos import Acao
        return Acao(
            ticker=ticker,
            nome=nome if nome is not None else ticker,
            quantidade=quantidade,
            preco_compra=preco_compra,
            data_compra=data_compra,
            plataforma=plataforma,
            operacao_usd=operacao_usd,
        )
 
    @staticmethod
    def criar_fii(
        ticker: str,
        quantidade: float,
        preco_compra: float,
        data_compra: str,
        nome: Optional[str] = None,
        plataforma: str = "Não informada",
        operacao_usd: bool = False,
    ) -> "FII":
        """Cria uma instância de FII com parâmetros explícitos.
 
        Args:
            ticker:       código do fundo (ex: 'HGLG11').
            quantidade:   número de cotas compradas.
            preco_compra: preço unitário na compra.
            data_compra:  data no formato 'AAAA-MM-DD' ou 'DD/MM/AAAA'.
            nome:         nome de exibição (padrão: igual ao ticker).
            plataforma:   corretora.
            operacao_usd: True se negociado em dólar.
 
        Returns:
            Instância de FII.
 
        Examples:
            >>> fii = AtivoFactory.criar_fii("HGLG11", 50, 165.00, "2024-03-01")
            >>> fii.get_tipo()
            'FII'
        """
        _popular_registry()
        from src.models.ativos import FII
        return FII(
            ticker=ticker,
            nome=nome if nome is not None else ticker,
            quantidade=quantidade,
            preco_compra=preco_compra,
            data_compra=data_compra,
            plataforma=plataforma,
            operacao_usd=operacao_usd,
        )
 
    @staticmethod
    def criar_renda_fixa(
        nome: str,
        valor_investido: float,
        taxa_anual: float,
        data_compra: str,
        quantidade: float = 1.0,
        plataforma: str = "Não informada",
        percentual_cdi: float = 100.0,
        prazo_meses: int = 0,
        taxa_administracao: float = 0.0,
        dias_resgate: int = 0,
        banco: str = "",
        is_custom: bool = True,
    ) -> "RendaFixa":
        """Cria uma instância de RendaFixa com parâmetros explícitos.
 
        Args:
            nome:               identificador do título (ex: 'CDB Banco X').
            valor_investido:    valor total aplicado em reais.
            taxa_anual:         taxa em decimal (ex: 0.135 para 13.5% a.a.).
            data_compra:        data no formato 'AAAA-MM-DD' ou 'DD/MM/AAAA'.
            quantidade:         número de títulos (padrão 1).
            plataforma:         corretora ou banco.
            percentual_cdi:     % do CDI (ex: 110.0 para 110% do CDI).
            prazo_meses:        prazo do título em meses.
            taxa_administracao: taxa de administração em % a.a.
            dias_resgate:       prazo de resgate em dias úteis.
            banco:              emissor do título.
            is_custom:          True se cadastrado manualmente.
 
        Returns:
            Instância de RendaFixa.
 
        Examples:
            >>> rf = AtivoFactory.criar_renda_fixa("CDB XP", 5000.0, 0.135, "2024-01-01")
            >>> rf.get_tipo()
            'Renda Fixa'
        """
        _popular_registry()
        from src.models.ativos import RendaFixa
 
        # preco_compra = valor por título
        preco_compra = valor_investido / quantidade if quantidade > 0 else valor_investido
 
        return RendaFixa(
            nome=nome,
            quantidade=quantidade,
            preco_compra=preco_compra,
            data_compra=data_compra,
            taxa_anual=taxa_anual,
            plataforma=plataforma,
            is_custom=is_custom,
            percentual_cdi=percentual_cdi,
            prazo_meses=prazo_meses,
            taxa_administracao=taxa_administracao,
            dias_resgate=dias_resgate,
            banco=banco,
        )
 
    # ------------------------------------------------------------------
    # Extensibilidade — registrar novos tipos
    # ------------------------------------------------------------------
 
    @staticmethod
    def registrar(tipo: str, cls: type[Ativo]) -> None:
        """Registra um novo tipo de ativo na factory.
 
        Permite adicionar novos tipos sem modificar o código da factory.
        A classe deve implementar o contrato Ativo (from_dict obrigatório).
 
        Args:
            tipo: string identificadora (ex: 'coe', 'cripto_defi').
            cls:  classe que implementa Ativo.
 
        Raises:
            TypeError: se cls não for subclasse de Ativo.
 
        Examples:
            >>> AtivoFactory.registrar("coe", MinhaClasseCOE)
            >>> AtivoFactory.criar({"tipo": "coe", ...})
        """
        _popular_registry()
        if not (isinstance(cls, type) and issubclass(cls, Ativo)):
            raise TypeError(f"'{cls}' precisa ser subclasse de Ativo.")
        _REGISTRY[_normalizar_tipo(tipo)] = cls
        print(f"[AtivoFactory] Tipo '{tipo}' registrado → {cls.__name__}")
 
    @staticmethod
    def tipos_disponiveis() -> list[str]:
        """Retorna todos os tipos registrados na factory.
 
        Returns:
            Lista de strings com os tipos disponíveis.
        """
        _popular_registry()
        return sorted(set(_REGISTRY.keys()))
 
 
# ---------------------------------------------------------------------------
# Teste rápido — python src/factory/ativo_factory.py
# ---------------------------------------------------------------------------
 
if __name__ == "__main__":
    print("=== criar_acao ===")
    a = AtivoFactory.criar_acao("PETR4", 100, 34.50, "2024-01-15", plataforma="XP")
    print(f"  {a.get_tipo()} | {a.get_ticker()} | qtd: {a.quantidade} | compra: {a.preco_compra}")
 
    print("\n=== criar_fii ===")
    f = AtivoFactory.criar_fii("HGLG11", 50, 165.00, "2024-03-01", plataforma="Clear")
    print(f"  {f.get_tipo()} | {f.get_ticker()} | qtd: {f.quantidade} | compra: {f.preco_compra}")
 
    print("\n=== criar_renda_fixa ===")
    r = AtivoFactory.criar_renda_fixa("CDB Banco X", 5000.0, 0.135, "2024-01-01", banco="Banco X")
    print(f"  {r.get_tipo()} | {r.get_nome()} | taxa: {r.taxa_anual:.1%}")
 
    print("\n=== criar via dict (como o storage_service usa) ===")
    dicts = [
        {"tipo": "Ação",       "ticker": "VALE3",  "nome": "VALE3",  "quantidade": 50,  "preco_compra": 68.0, "data_compra": "2024-02-01"},
        {"tipo": "FII",        "ticker": "XPML11", "nome": "XPML11", "quantidade": 20,  "preco_compra": 108.0,"data_compra": "2024-04-01"},
        {"tipo": "Renda Fixa", "nome": "LCI XP",   "quantidade": 1,  "preco_compra": 10000.0, "data_compra": "2024-01-01", "taxa_anual": 0.12},
    ]
    for d in dicts:
        ativo = AtivoFactory.criar(d)
        print(f"  {ativo.get_tipo():12} | {ativo.get_nome()}")
 
    print("\n=== tipos disponíveis ===")
    print(" ", AtivoFactory.tipos_disponiveis())
 