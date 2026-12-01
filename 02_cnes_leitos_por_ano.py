# -*- coding: utf-8 -*-
"""Passo 02 - Natureza jurídica e leitos obstétricos de TODOS os estabelecimentos com leitos no CNES, ano a ano.

Base para classificar cada estabelecimento em PÚBLICO, MISTO ou PRIVADO em cada ano, pela regra da coordenação de
13/09/2026. Lê os arquivos de leitos do CNES (LT, 27 UFs x 12 competências por ano) que estão no projeto de
internação.

Para cada ano e estabelecimento guarda: natureza jurídica (a da última competência do ano em que aparece), se a
natureza mudou no ano, leitos obstétricos existentes e SUS (códigos 10 e 43; maior valor do ano), número de
competências com leito obstétrico SUS, maior número de leitos SUS de qualquer tipo, município e tipo de unidade.
Em 2026 entram só as competências de janeiro a junho, porque o período é o 1º semestre.
Ano sem nenhum arquivo em disco é pulado com aviso; ano com arquivos faltando interrompe o passo.

Uso:  py -3.12 02_cnes_leitos_por_ano.py
Saída: base/cnes_leitos_por_ano.json  ->  {"2019": {cnes: {...}}, ..., "2026S1": {...}}
"""
import json, os, sys, time
import comum
comum.utf8()
sys.path.insert(0, comum.EXTRACAO_SIH)
import datasus_dbc
from dbf_rapido import registros_bytes

CAMPOS = ["CNES", "CODLEITO", "QT_EXIST", "QT_SUS", "COMPETEN", "NAT_JUR", "CODUFMUN", "TP_UNID"]
S1 = {"01", "02", "03", "04", "05", "06"}

saida = {}
for rot in comum.TODOS_PERIODOS:
    aa = rot[2:4]; meses = S1 if rot.endswith("S1") else None
    arqs = sorted(a for a in os.listdir(comum.CNES_LT) if a.upper().startswith("LT") and a[4:6] == aa and a.lower().endswith(".dbc")
                  and (meses is None or a[6:8] in meses))
    esperado = 27 * (12 if meses is None else len(meses))
    if not arqs:
        print(f"{rot}: nenhum arquivo de leitos do CNES em disco; ano pulado"); continue
    if len(arqs) != esperado:
        sys.exit(f"ERRO: {rot}: esperava {esperado} arquivos LT, achei {len(arqs)}")
    acc = {}; t0 = time.time(); sem_natjur = 0
    for a in arqs:
        dados = datasus_dbc.decompress_bytes(open(os.path.join(comum.CNES_LT, a), "rb").read())
        for r in registros_bytes(dados, CAMPOS):
            c = r["CNES"].strip().zfill(7)
            d = acc.get(c)
            if d is None:
                d = acc[c] = {"nj": {}, "oe": 0, "os": 0, "mo": set(), "sq": 0, "mc": set(), "mun": "", "tp": "", "oc": {}}
            comp = r["COMPETEN"].strip(); nj = r["NAT_JUR"].strip()
            d["mc"].add(comp)
            d["mun"] = r["CODUFMUN"].strip() or d["mun"]; d["tp"] = r["TP_UNID"].strip() or d["tp"]
            if nj: d["nj"][comp] = nj
            qe = int(r["QT_EXIST"].strip() or 0); qs = int(r["QT_SUS"].strip() or 0)
            if qs > d["sq"]: d["sq"] = qs
            if r["CODLEITO"].strip() in ("10", "43"):
                if qe > d["oe"]: d["oe"] = qe
                if qs > d["os"]: d["os"] = qs
                if qs >= 1: d["mo"].add(comp)
                oc = d["oc"].setdefault(comp, [0, 0]); oc[0] += qe; oc[1] += qs      # obstetrícia cirúrgica + clínica na competência
    L = {}
    for c, d in acc.items():
        comps = sorted(d["nj"])
        if not comps: sem_natjur += 1
        L[c] = {"natjur": d["nj"][comps[-1]] if comps else "", "natjurVariou": len(set(d["nj"].values())) > 1,
                "obstExist": d["oe"], "obstSus": d["os"], "mesesObstSus": len(d["mo"]), "susQualquer": d["sq"],
                # obstExist e obstSus: maior valor de UMA especialidade obstétrica (servem só para saber se há leito). Para o número de
                # leitos obstétricos do ano, usar os dois campos abaixo: soma das duas especialidades em cada competência, maior do ano
                "obstExistAno": max((v[0] for v in d["oc"].values()), default=0), "obstSusAno": max((v[1] for v in d["oc"].values()), default=0),
                "mesesCadastro": len(d["mc"]), "mun": d["mun"], "tpUnid": d["tp"]}
    saida[rot] = L
    print(f"{rot}: {len(arqs)} arquivos, {len(L):,} estabelecimentos com leitos, {sem_natjur} sem natureza jurídica, "
          f"{sum(1 for v in L.values() if v['obstExist'] > 0):,} com leito obstétrico, "
          f"{sum(1 for v in L.values() if v['obstSus'] > 0):,} com leito obstétrico SUS ({time.time() - t0:.0f}s)", flush=True)
json.dump(saida, open(os.path.join(comum.BASE, "cnes_leitos_por_ano.json"), "w", encoding="utf-8"), ensure_ascii=False)
print("gravado base/cnes_leitos_por_ano.json")
