# -*- coding: utf-8 -*-
"""Caminhos e constantes comuns aos passos do projeto Indicadores das Maternidades do Brasil (todas as unidades)."""
import os, sys

PROJ = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(PROJ, "base")          # arquivos intermediários (uma linha por estabelecimento, agregados)
SAIDA = os.path.join(PROJ, "saida")        # planilhas entregues
DOC = os.path.join(os.path.expanduser("~"), "OneDrive", "Documentos")
# dados brutos, que ficam nos projetos de origem (não são copiados para cá)
EXTRACAO_SINASC = os.path.join(DOC, "Pojeto Apresentações NV_2026", "Extracao_SINASC")
SINASC_ZIPS = os.path.join(EXTRACAO_SINASC, "dados")                     # SINASC_AAAA_csv.zip (OpenDataSUS)
EXTRACAO_SIH = os.path.join(DOC, "Projeto Apresentações Internação", "Extracao_SIH")
CNES_LT = os.path.join(EXTRACAO_SIH, "dados", "brutos", "cnes_lt")       # LT<UF><AAMM>.dbc (DATASUS)

TODOS_PERIODOS = ["2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024", "2025", "2026S1"]
SEM = "(sem estabelecimento)"
PUB, MIS, PRIV, NAOID, FORA = "PÚBLICO", "MISTO", "PRIVADO", "NÃO IDENTIFICADO", "FORA DE ESTABELECIMENTO"

UF = {"11": ("RO", "Rondônia"), "12": ("AC", "Acre"), "13": ("AM", "Amazonas"), "14": ("RR", "Roraima"), "15": ("PA", "Pará"),
      "16": ("AP", "Amapá"), "17": ("TO", "Tocantins"), "21": ("MA", "Maranhão"), "22": ("PI", "Piauí"), "23": ("CE", "Ceará"),
      "24": ("RN", "Rio Grande do Norte"), "25": ("PB", "Paraíba"), "26": ("PE", "Pernambuco"), "27": ("AL", "Alagoas"),
      "28": ("SE", "Sergipe"), "29": ("BA", "Bahia"), "31": ("MG", "Minas Gerais"), "32": ("ES", "Espírito Santo"),
      "33": ("RJ", "Rio de Janeiro"), "35": ("SP", "São Paulo"), "41": ("PR", "Paraná"), "42": ("SC", "Santa Catarina"),
      "43": ("RS", "Rio Grande do Sul"), "50": ("MS", "Mato Grosso do Sul"), "51": ("MT", "Mato Grosso"), "52": ("GO", "Goiás"),
      "53": ("DF", "Distrito Federal")}
REGIAO = {"1": "Norte", "2": "Nordeste", "3": "Sudeste", "4": "Sul", "5": "Centro-Oeste"}
REGIOES = ["Norte", "Nordeste", "Sudeste", "Sul", "Centro-Oeste"]
SIGLA_COD = {v[0]: k for k, v in UF.items()}

BASE_TERRITORIAL = os.path.join(EXTRACAO_SINASC, "base_territorial.zip")   # DATASUS, base territorial de junho de 2026

def territorio_saude():
    """Macrorregião e região de saúde de cada município, pela base territorial do DATASUS (a mesma dos outros painéis).
    Devolve (mun -> (macro, região de saúde), nomes das macrorregiões, nomes das regiões de saúde). Uma região de saúde
    pode ter municípios em mais de uma macrorregião, por isso o par é guardado por município."""
    import csv, io, zipfile
    z = zipfile.ZipFile(BASE_TERRITORIAL)
    def le(nome):
        b = z.read(nome)
        try: t = b.decode("utf-8")
        except UnicodeDecodeError: t = b.decode("latin-1")
        return list(csv.DictReader(io.StringIO(t), delimiter=";" if ";" in t.splitlines()[0] else ","))
    rs = {r["CO_MUNICIP"]: r["CO_REGSAUD"] for r in le("rl_municip_regsaud.csv")}
    mac = {r["CO_MUNICIP"]: r["CO_MACSAUD"] for r in le("rl_municip_macsaud.csv")}
    nomes_mac = {r["CO_MACSAUD"]: r["DS_ABREV"].strip() for r in le("tb_macsaud.csv") if r["CO_STATUS"] == "S"}
    nomes_rs = {r["CO_REGSAUD"]: r["DS_NOME"].strip() for r in le("tb_regsaud.csv") if r["CO_STATUS"] == "S"}
    return {m: (mac.get(m, ""), rs.get(m, "")) for m in set(rs) | set(mac)}, nomes_mac, nomes_rs

def rotulo(per):
    return per if not per.endswith("S1") else "1º sem. " + per[:4]

def periodos_prontos():
    """Períodos que já têm a tabulação de nascidos vivos por estabelecimento (passo 01)."""
    return [p for p in TODOS_PERIODOS if os.path.exists(os.path.join(BASE, f"nv_todos_estab_{p}.json"))]

def utf8():
    sys.stdout.reconfigure(encoding="utf-8")
