def obter_taxa_selic_cdi():
    """
    Retorna a taxa Selic/CDI anual.
    Em sistema real viria de API externa.
    """

    try:
        # simulação de taxa realista
        taxa_anual = 0.105  # 10.5% ao ano
        return taxa_anual

    except Exception:
        # fallback obrigatório
        return 0.10
