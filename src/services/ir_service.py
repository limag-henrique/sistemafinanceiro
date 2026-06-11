"""@file src/services/ir_service.py
Apuracao mensal de Imposto de Renda sobre investimentos.
"""

from __future__ import annotations

from calendar import monthrange
from datetime import date, datetime, timedelta
from typing import Any
import math
import unicodedata

CODIGO_DARF_BOLSA = "6015"
CODIGO_DARF_CRIPTO = "4600"
CODIGO_DARF_EXTERIOR = "8523"

LIMITE_ISENCAO_ACOES = 20_000.0
LIMITE_ISENCAO_CRIPTO = 35_000.0
VALOR_MINIMO_DARF = 10.0

ALIQUOTA_COMUM = 0.15
ALIQUOTA_DAY_TRADE = 0.20
ALIQUOTA_FII = 0.20


def _float(valor: Any, padrao: float = 0.0) -> float:
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return padrao
    if math.isnan(numero) or math.isinf(numero):
        return padrao
    return numero


def _texto(valor: Any) -> str:
    texto = str(valor or "")
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return texto.lower().strip()


def _parse_data(valor: Any) -> date | None:
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    texto = str(valor or "").strip()
    if not texto:
        return None
    for formato in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(texto, formato).date()
        except ValueError:
            continue
    return None


def _mes_chave(data_operacao: date) -> str:
    return data_operacao.strftime("%Y-%m")


def _mes_rotulo(chave: str) -> str:
    ano, mes = chave.split("-")
    return f"{mes}/{ano}"


def _ultimo_dia_util_mes_seguinte(chave_mes: str) -> str:
    ano, mes = map(int, chave_mes.split("-"))
    if mes == 12:
        ano += 1
        mes = 1
    else:
        mes += 1

    ultimo = date(ano, mes, monthrange(ano, mes)[1])
    while ultimo.weekday() >= 5:
        ultimo -= timedelta(days=1)
    return ultimo.isoformat()


def _aliquota_ganho_capital(ganho: float) -> float:
    if ganho <= 0:
        return 0.0
    if ganho <= 5_000_000:
        return 0.15
    if ganho <= 10_000_000:
        return 0.175
    if ganho <= 30_000_000:
        return 0.20
    return 0.225


def _categoria_operacao(ativo: dict[str, Any]) -> str:
    tipo = _texto(ativo.get("tipo"))
    ticker = _texto(ativo.get("ticker") or ativo.get("nome"))

    if "renda fixa" in tipo:
        return "renda_fixa"
    if "cripto" in tipo or "-usd" in ticker:
        return "cripto"
    if ativo.get("operacao_usd"):
        return "exterior"
    if bool(ativo.get("day_trade")):
        return "day_trade"

    data_compra = _parse_data(ativo.get("data_compra"))
    data_venda = _parse_data(ativo.get("data_venda"))
    if data_compra and data_venda and data_compra == data_venda:
        return "day_trade"

    if "fii" in tipo or "fiagro" in tipo:
        return "fii"
    if "acao" in tipo or "bdr" in tipo or "etf" in tipo or "unit" in tipo:
        return "comum"
    return "comum"


def _usa_limite_isencao_acoes(ativo: dict[str, Any]) -> bool:
    tipo = _texto(ativo.get("tipo"))
    return (
        "acao" in tipo
        and "bdr" not in tipo
        and "etf" not in tipo
        and not ativo.get("operacao_usd")
        and not ativo.get("day_trade")
    )


def _registro_venda(ativo: dict[str, Any], indice: int) -> dict[str, Any] | None:
    if str(ativo.get("status", "")).lower() != "vendido":
        return None

    data_venda = _parse_data(ativo.get("data_venda"))
    if data_venda is None:
        return None

    quantidade = _float(ativo.get("quantidade"))
    preco_venda = _float(ativo.get("preco_venda"))
    taxas_venda = _float(ativo.get("taxas_venda"))
    venda_bruta = _float(ativo.get("valor_venda_bruto_brl"), quantidade * preco_venda)
    venda_liquida = _float(ativo.get("valor_venda_liquido_brl"), max(venda_bruta - taxas_venda, 0.0))
    lucro = _float(ativo.get("lucro_prejuizo"))

    categoria = _categoria_operacao(ativo)
    return {
        "indice": indice,
        "mes": _mes_chave(data_venda),
        "nome": ativo.get("nome", "Ativo"),
        "tipo": ativo.get("tipo", "Outro"),
        "categoria": categoria,
        "data_venda": data_venda.isoformat(),
        "venda_bruta": venda_bruta,
        "venda_liquida": venda_liquida,
        "lucro": lucro,
        "irrf_retido": _float(ativo.get("irrf_retido")),
        "usa_limite_isencao_acoes": _usa_limite_isencao_acoes(ativo),
    }


def _novo_mes(mes: str) -> dict[str, Any]:
    return {
        "mes": mes,
        "mes_rotulo": _mes_rotulo(mes),
        "vendas_acoes_isencao": 0.0,
        "vendas_cripto": 0.0,
        "resultado_acoes_isencao": 0.0,
        "resultado_comum": 0.0,
        "resultado_day_trade": 0.0,
        "resultado_fii": 0.0,
        "resultado_cripto": 0.0,
        "resultado_exterior": 0.0,
        "irrf_retido": 0.0,
        "imposto_comum": 0.0,
        "imposto_day_trade": 0.0,
        "imposto_fii": 0.0,
        "imposto_bolsa": 0.0,
        "imposto_cripto": 0.0,
        "imposto_exterior": 0.0,
        "valor_darf_6015": 0.0,
        "valor_darf_4600": 0.0,
        "valor_darf_8523": 0.0,
        "saldo_menor_10_bolsa": 0.0,
        "prejuizo_acumulado_comum": 0.0,
        "prejuizo_acumulado_day_trade": 0.0,
        "prejuizo_acumulado_fii": 0.0,
        "comum_isento": False,
        "vencimento": _ultimo_dia_util_mes_seguinte(mes),
        "status": "Sem imposto a pagar",
        "detalhes": [],
    }


def _imposto_sobre_base(base: float, aliquota: float) -> float:
    return round(max(base, 0.0) * aliquota, 2)


def calcular_apuracao_mensal(investimentos: list[dict[str, Any]]) -> dict[str, Any]:
    """@brief Calcula IR mensal para vendas registradas no portfolio.

    @param investimentos Lista de investimentos normalizados.
    @return Resumo mensal, detalhes por ativo vendido e saldos de prejuizo.
    """
    vendas = []
    for indice, ativo in enumerate(investimentos):
        registro = _registro_venda(ativo, indice)
        if registro is not None:
            vendas.append(registro)

    meses: dict[str, dict[str, Any]] = {}
    for venda in vendas:
        mes = meses.setdefault(venda["mes"], _novo_mes(venda["mes"]))
        mes["detalhes"].append(venda)
        mes["irrf_retido"] += venda["irrf_retido"]

        categoria = venda["categoria"]
        if categoria == "cripto":
            mes["vendas_cripto"] += venda["venda_bruta"]
            mes["resultado_cripto"] += venda["lucro"]
        elif categoria == "exterior":
            mes["resultado_exterior"] += venda["lucro"]
        elif categoria == "fii":
            mes["resultado_fii"] += venda["lucro"]
        elif categoria == "day_trade":
            mes["resultado_day_trade"] += venda["lucro"]
        else:
            if venda["usa_limite_isencao_acoes"]:
                mes["vendas_acoes_isencao"] += venda["venda_bruta"]
                mes["resultado_acoes_isencao"] += venda["lucro"]
            else:
                mes["resultado_comum"] += venda["lucro"]

    prejuizo_comum = 0.0
    prejuizo_day_trade = 0.0
    prejuizo_fii = 0.0
    saldo_menor_10_bolsa = 0.0
    detalhes_por_indice: dict[int, dict[str, Any]] = {}

    for chave in sorted(meses):
        mes = meses[chave]

        comum_isento = mes["vendas_acoes_isencao"] <= LIMITE_ISENCAO_ACOES
        resultado_acoes = mes["resultado_acoes_isencao"]
        resultado_comum_tributavel = mes["resultado_comum"]
        if not comum_isento or resultado_acoes < 0:
            resultado_comum_tributavel += resultado_acoes

        base_comum = resultado_comum_tributavel + prejuizo_comum
        base_day_trade = mes["resultado_day_trade"] + prejuizo_day_trade
        base_fii = mes["resultado_fii"] + prejuizo_fii

        imposto_comum = _imposto_sobre_base(base_comum, ALIQUOTA_COMUM)
        imposto_day_trade = _imposto_sobre_base(base_day_trade, ALIQUOTA_DAY_TRADE)
        imposto_fii = _imposto_sobre_base(base_fii, ALIQUOTA_FII)

        prejuizo_comum = min(base_comum, 0.0)
        prejuizo_day_trade = min(base_day_trade, 0.0)
        prejuizo_fii = min(base_fii, 0.0)

        imposto_bolsa = max(imposto_comum + imposto_day_trade + imposto_fii - mes["irrf_retido"], 0.0)
        imposto_bolsa = round(imposto_bolsa, 2)
        saldo_menor_10_bolsa += imposto_bolsa
        if saldo_menor_10_bolsa >= VALOR_MINIMO_DARF:
            mes["valor_darf_6015"] = round(saldo_menor_10_bolsa, 2)
            saldo_menor_10_bolsa = 0.0
        else:
            mes["valor_darf_6015"] = 0.0

        if mes["vendas_cripto"] > LIMITE_ISENCAO_CRIPTO and mes["resultado_cripto"] > 0:
            mes["imposto_cripto"] = _imposto_sobre_base(
                mes["resultado_cripto"], _aliquota_ganho_capital(mes["resultado_cripto"])
            )
            mes["valor_darf_4600"] = mes["imposto_cripto"] if mes["imposto_cripto"] >= VALOR_MINIMO_DARF else 0.0

        if mes["resultado_exterior"] > 0:
            mes["imposto_exterior"] = _imposto_sobre_base(
                mes["resultado_exterior"], _aliquota_ganho_capital(mes["resultado_exterior"])
            )
            mes["valor_darf_8523"] = mes["imposto_exterior"] if mes["imposto_exterior"] >= VALOR_MINIMO_DARF else 0.0

        mes["imposto_bolsa"] = imposto_bolsa
        mes["imposto_comum"] = imposto_comum
        mes["imposto_day_trade"] = imposto_day_trade
        mes["imposto_fii"] = imposto_fii
        mes["saldo_menor_10_bolsa"] = round(saldo_menor_10_bolsa, 2)
        mes["prejuizo_acumulado_comum"] = round(prejuizo_comum, 2)
        mes["prejuizo_acumulado_day_trade"] = round(prejuizo_day_trade, 2)
        mes["prejuizo_acumulado_fii"] = round(prejuizo_fii, 2)
        mes["comum_isento"] = comum_isento

        darf_total = mes["valor_darf_6015"] + mes["valor_darf_4600"] + mes["valor_darf_8523"]
        if darf_total > 0:
            mes["status"] = "DARF a pagar"
        elif imposto_bolsa > 0 or mes["imposto_cripto"] > 0 or mes["imposto_exterior"] > 0:
            mes["status"] = "Imposto acumulado (< R$ 10)"

        imposto_bolsa_bruto = imposto_comum + imposto_day_trade + imposto_fii
        fator_irrf = imposto_bolsa / imposto_bolsa_bruto if imposto_bolsa_bruto > 0 else 0.0
        imposto_liquido_categoria = {
            "comum": imposto_comum * fator_irrf,
            "day_trade": imposto_day_trade * fator_irrf,
            "fii": imposto_fii * fator_irrf,
        }
        lucro_tributavel_categoria = {"comum": 0.0, "day_trade": 0.0, "fii": 0.0}
        for detalhe in mes["detalhes"]:
            categoria = detalhe["categoria"]
            if detalhe["lucro"] <= 0:
                continue
            if categoria == "comum" and detalhe["usa_limite_isencao_acoes"] and comum_isento:
                continue
            if categoria in lucro_tributavel_categoria:
                lucro_tributavel_categoria[categoria] += detalhe["lucro"]

        for detalhe in mes["detalhes"]:
            categoria = detalhe["categoria"]
            if detalhe["lucro"] <= 0:
                status = "Prejuizo compensavel" if categoria in {"comum", "day_trade", "fii"} else "Sem imposto (prejuizo)"
                valor_devido = 0.0
                aliquota = 0.0
            elif categoria == "comum" and detalhe["usa_limite_isencao_acoes"] and comum_isento:
                status = "Isento (acoes <= R$ 20 mil no mes)"
                valor_devido = 0.0
                aliquota = 0.0
            elif categoria == "cripto" and mes["vendas_cripto"] <= LIMITE_ISENCAO_CRIPTO:
                status = "Isento (cripto <= R$ 35 mil no mes)"
                valor_devido = 0.0
                aliquota = 0.0
            elif categoria == "exterior":
                status = f"Ganho de capital exterior (DARF {CODIGO_DARF_EXTERIOR})"
                aliquota = _aliquota_ganho_capital(detalhe["lucro"]) * 100
                valor_devido = detalhe["lucro"] * (aliquota / 100)
            else:
                codigo = CODIGO_DARF_BOLSA
                if categoria == "fii":
                    aliquota = ALIQUOTA_FII * 100
                    status = f"Tributavel FII/FIAGRO (DARF {codigo})"
                elif categoria == "day_trade":
                    aliquota = ALIQUOTA_DAY_TRADE * 100
                    status = f"Tributavel day trade (DARF {codigo})"
                elif categoria == "cripto":
                    codigo = CODIGO_DARF_CRIPTO
                    aliquota = _aliquota_ganho_capital(detalhe["lucro"]) * 100
                    status = f"Tributavel cripto (DARF {codigo})"
                else:
                    aliquota = ALIQUOTA_COMUM * 100
                    status = f"Tributavel renda variavel (DARF {codigo})"
                if categoria in imposto_liquido_categoria and lucro_tributavel_categoria[categoria] > 0:
                    valor_devido = (
                        imposto_liquido_categoria[categoria]
                        * detalhe["lucro"]
                        / lucro_tributavel_categoria[categoria]
                    )
                else:
                    valor_devido = detalhe["lucro"] * (aliquota / 100)

            detalhes_por_indice[detalhe["indice"]] = {
                "status": status,
                "aliquota": round(aliquota, 2),
                "valor_devido": round(max(valor_devido, 0.0), 2),
                "mes": mes["mes_rotulo"],
                "vencimento": mes["vencimento"],
                "categoria": categoria,
            }

    return {
        "meses": [meses[chave] for chave in sorted(meses)],
        "detalhes_por_indice": detalhes_por_indice,
        "prejuizos_acumulados": {
            "comum": round(prejuizo_comum, 2),
            "day_trade": round(prejuizo_day_trade, 2),
            "fii": round(prejuizo_fii, 2),
        },
    }


def calcular_imposto_renda(ativo: dict, lucro: float) -> dict:
    """@brief Calcula o tratamento de IR de uma operacao isolada.

    Mantido por compatibilidade com o restante do sistema. Para o calculo
    completo, com limite mensal e compensacao de prejuizos, use
    `calcular_apuracao_mensal`.
    """
    dados = dict(ativo)
    dados.setdefault("status", "Vendido")
    dados["lucro_prejuizo"] = lucro
    dados.setdefault("data_venda", date.today().isoformat())
    apuracao = calcular_apuracao_mensal([dados])
    detalhe = apuracao["detalhes_por_indice"].get(0)
    if detalhe:
        return {
            "aplicavel": detalhe["valor_devido"] > 0,
            "status": detalhe["status"],
            "aliquota": detalhe["aliquota"],
            "valor_devido": detalhe["valor_devido"],
        }
    return {
        "aplicavel": False,
        "status": "Apuracao somente na venda",
        "aliquota": 0.0,
        "valor_devido": 0.0,
    }
