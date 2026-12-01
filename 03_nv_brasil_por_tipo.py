# -*- coding: utf-8 -*-
"""Passo 03 - Nascidos vivos de todos os estabelecimentos do Brasil, agregados por período, UF, tipo de
estabelecimento (PÚBLICO, MISTO, PRIVADO) e volume de nascimentos.

Insumos: base/nv_todos_estab_<período>.json (passo 01), base/cnes_leitos_por_ano.json (passo 02),
base/cnes_cadastro_api_todos.json (passo 02b) e os cadastros levantados em setembro de 2026
(base/cnes_cadastro_2025.json, cnes_404_via_st.json, leitos_portal_ausentes.json).

Tipo do estabelecimento em cada período: regra da coordenação de 13/09/2026, alinhada ao Nascer no Brasil II (a de
13_nv2025_publico_privado_misto.py, do projeto Extracao_SINASC, que só olhava 2025), aplicada ano a ano:
  PÚBLICO  natureza jurídica de administração pública (1xxx) ou 2011 Empresa Pública (hospitais da EBSERH);
  MISTO    entidade empresarial (2xxx) ou sem fins lucrativos (3xxx) com pelo menos um leito obstétrico SUS
           (códigos 10 ou 43, QT_SUS >= 1) em alguma competência do período;
  PRIVADO  entidade empresarial ou sem fins lucrativos sem leito obstétrico SUS no período.
Natureza jurídica: a do CNES-LT do próprio período; se o estabelecimento não tem leitos cadastrados no período, a do
período mais próximo em que aparece; depois o cadastro do CNES (API) e os cadastros antigos levantados em setembro.
Leitos lidos no portal do CNES em 15/09/2026 (estabelecimentos ausentes dos arquivos) valem só para 2025 e para o
1º semestre de 2026, como em setembro.

Volume: nascidos vivos do estabelecimento no ano (no 1º semestre de 2026, o do semestre vezes dois).
UF e região: as do município de ocorrência dos nascimentos do estabelecimento.

Uso:  py -3.12 03_nv_brasil_por_tipo.py
Saída: base/nv_brasil_por_tipo.json (agregado por período e "UF|tipo|faixa de volume", com todas as distribuições)
       base/tipo_por_estabelecimento.json (tipo, volume e UF de cada estabelecimento em cada período)
"""
import collections, json, os, sys
import comum
from comum import PUB, MIS, PRIV, NAOID, FORA, SEM
comum.utf8()
B = lambda n: os.path.join(comum.BASE, n)

NAT_ANTIGA_PUB = {"01", "02", "03", "04", "05", "06"}       # tabela antiga do CNES (campo NATUREZA)
# faixas definidas pela coordenação em 01/12/2026 (antes: 500 a 1.499, 1.500 a 2.999 e 3.000 ou mais)
FAIXAS = [(0, "Menos de 100"), (100, "100 a 499"), (500, "500 a 999"), (1000, "1000 a 1999"), (2000, "2000 ou mais")]
DISTR = ["prenatal", "trimestre", "peso", "gestacao", "via", "assistencia", "apgar", "robson", "robson_ces"]

def faixa(n):
    r = FAIXAS[0][1]
    for lim, rot in FAIXAS:
        if n >= lim: r = rot
    return r

LT = json.load(open(B("cnes_leitos_por_ano.json"), encoding="utf-8"))
sem_lt = [p for p in comum.periodos_prontos() if p not in LT]
if sem_lt:                                                   # sem os leitos do ano não há como separar misto de privado
    print(f"AVISO: {sem_lt} ficam de fora: faltam os leitos do CNES desses anos (passos 00 e 02)")
PERIODOS = [p for p in comum.periodos_prontos() if p in LT]
ORDEM_LT = [p for p in comum.TODOS_PERIODOS if p in LT]
cad = json.load(open(B("cnes_cadastro_2025.json"), encoding="utf-8"))
if os.path.exists(B("cnes_cadastro_api_todos.json")):
    for _c, _v in json.load(open(B("cnes_cadastro_api_todos.json"), encoding="utf-8")).items():
        cad.setdefault(_c, _v)
st = json.load(open(B("cnes_404_via_st.json"), encoding="utf-8"))
PORTAL = json.load(open(B("leitos_portal_ausentes.json"), encoding="utf-8")) if os.path.exists(B("leitos_portal_ausentes.json")) else {}

def natureza(c, per):
    """(código, fonte, é_tabela_antiga)"""
    lt = LT[per].get(c)
    if lt and lt["natjur"]:
        return lt["natjur"], "CNES-LT do período", False
    i = ORDEM_LT.index(per)
    for d in range(1, len(ORDEM_LT)):                        # período mais próximo; no empate, o posterior
        for j in (i + d, i - d):
            if 0 <= j < len(ORDEM_LT):
                o = LT[ORDEM_LT[j]].get(c)
                if o and o["natjur"]:
                    return o["natjur"], "CNES-LT de outro período", False
    api = cad.get(c, {})
    if api and not api.get("erro") and api.get("natjur"):
        return api["natjur"], "API do CNES (cadastro de 2026)", False
    if c in st:
        return st[c]["valor"], "cadastro antigo", st[c]["campo"] == "NATUREZA"
    return "", "não localizado", False

def tipo(c, per):
    cod, fonte, antiga = natureza(c, per)
    lt = LT[per].get(c)
    obst_sus = lt["obstSus"] if lt else 0
    if not lt and per in ("2025", "2026S1"):
        pt = PORTAL.get(c)
        if pt and "erro" not in pt:
            obst_sus = sum(o["sus"] for o in pt["obst"])
    if not cod: return NAOID, cod, fonte
    publico = (cod in NAT_ANTIGA_PUB) if antiga else (cod.startswith("1") or cod == "2011")
    return (PUB if publico else MIS if obst_sus >= 1 else PRIV), cod, fonte

def novo():
    d = {"estab": 0, "total": 0, "p1500": 0}
    d.update({k: {} for k in DISTR})
    return d

def soma(dst, u, estab=1):
    dst["estab"] += estab
    dst["total"] += u["total"]; dst["p1500"] += u["p1500"]
    for k in DISTR:
        for rot, n in u[k].items():
            dst[k][rot] = dst[k].get(rot, 0) + n

TERR, NOMES_MAC, NOMES_RS = comum.territorio_saude()
agreg, agreg_rs, por_estab, resumo = {}, {}, {}, {}
for per in PERIODOS:
    base = json.load(open(B(f"nv_todos_estab_{per}.json"), encoding="utf-8"))
    A = collections.defaultdict(novo); ARS = collections.defaultdict(novo); E = {}
    cont = collections.Counter(); nvs = collections.Counter(); fontes = collections.Counter(); sem_uf = 0
    for c, u in base["estabelecimentos"].items():
        if c == SEM:
            soma(A[f"BR|{FORA}|-"], u, estab=0)             # sem código de estabelecimento: só o total nacional
            nvs[FORA] += u["total"]; continue
        uf = comum.UF.get(u["municipio"][:2], ("??", ""))[0]
        if uf == "??": sem_uf += u["total"]
        tp, cod, fonte = tipo(c, per)
        fx = faixa(u["total"] * (2 if per.endswith("S1") else 1))
        soma(A[f"{uf}|{tp}|{fx}"], u)
        mac, rs = TERR.get(u["municipio"], ("", ""))
        assert uf == "??" or (mac in NOMES_MAC and rs in NOMES_RS), f"município {u['municipio']} sem macrorregião ou região de saúde ativa"
        soma(ARS[f"{uf}|{mac}|{rs}|{tp}|{fx}"], u)
        E[c] = {"tipo": tp, "natjur": cod, "fonte": fonte, "uf": uf, "municipio": u["municipio"], "nv": u["total"], "faixa": fx,
                "macro": mac, "rs": rs}
        cont[tp] += 1; nvs[tp] += u["total"]; fontes[fonte] += 1
    agreg[per] = dict(A); agreg_rs[per] = dict(ARS); por_estab[per] = E
    resumo[per] = {"total": base["total"], "estab": dict(cont), "nv": dict(nvs), "fonteNatureza": dict(fontes), "nvSemUF": sem_uf}
    assert sum(nvs.values()) == base["total"], (per, sum(nvs.values()), base["total"])
    print(f"{per}: {base['total']:,} NV | " + " | ".join(f"{t} {cont[t]:,} estab {nvs[t]:,} NV ({100 * nvs[t] / base['total']:.2f}%)"
                                                        for t in (PUB, MIS, PRIV, NAOID)) +
          f" | fora de estab. {nvs[FORA]:,} ({100 * nvs[FORA] / base['total']:.2f}%) | NV sem UF: {sem_uf}")
    print("      fonte da natureza jurídica:", dict(fontes))

json.dump({"periodos": PERIODOS, "faixas": [f[1] for f in FAIXAS], "tipos": [PUB, MIS, PRIV, NAOID, FORA],
           "resumo": resumo, "agregado": agreg},
          open(B("nv_brasil_por_tipo.json"), "w", encoding="utf-8"), ensure_ascii=False)
json.dump(por_estab, open(B("tipo_por_estabelecimento.json"), "w", encoding="utf-8"), ensure_ascii=False)
# mesmo agregado, descendo a macrorregião e região de saúde (chave "UF|macro|região de saúde|tipo|faixa"); arquivo grande, fora do git
json.dump({"periodos": PERIODOS, "macros": NOMES_MAC, "regioes": NOMES_RS, "agregado": agreg_rs},
          open(B("nv_regioes_saude.json"), "w", encoding="utf-8"), ensure_ascii=False)
print("gravados base/nv_brasil_por_tipo.json, base/nv_regioes_saude.json e base/tipo_por_estabelecimento.json")
