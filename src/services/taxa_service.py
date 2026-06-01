import requests

def obter_taxa_selic_cdi():
    """
    Retorna a taxa Selic anual utilizando a API SGS do Banco Central do Brasil.
    Em caso de falha de rede ou timeout, retorna a taxa de fallback (10%).
    """
    try:
        # Série 432: Meta para a taxa Selic
        url = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados/ultimos/1?formato=json"
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        
        dados = response.json()
        if dados and len(dados) > 0:
            # O valor vem como string em porcentagem (ex: "10.50" = 10.5%)
            taxa_percentual = float(dados[0]["valor"])
            # Converte para decimal (ex: 0.105)
            taxa_anual = taxa_percentual / 100.0
            return taxa_anual
            
        return 0.10
    except Exception as e:
        print(f"[taxa_service] Erro ao buscar taxa BCB: {e}")
        # fallback obrigatório
        return 0.10
