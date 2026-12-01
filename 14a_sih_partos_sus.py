# -*- coding: utf-8 -*-
"""Passo 14a - Partos pagos pelo SUS por estabelecimento, 2023 a 2025 e janeiro a junho de 2026, direto dos arquivos RD
do SIH/SUS.

Duas contagens. (1) Pela data de internação (chaves "2023", "2024", "2025", "2026S1"). (2) Pela competência de processamento
(chaves "comp2023", "comp2024", "comp2025", "comp2026S1"): é a regra do Anexo da Portaria GM/MS nº 12.515/2026, cujas quantidades
são as AIH de parto das competências de janeiro a dezembro de 2025 (conferido em 01/12/2026).

Regra simples, para a planilha das maternidades privadas sem fins lucrativos (passo 14): toda AIH cujo procedimento
principal é parto (parto normal, parto normal em gestação de alto risco, parto normal em centro de parto normal, parto
cesariano, parto cesariano em gestação de alto risco e parto cesariano com laqueadura tubária), contada no ano da data
de internação. Não aplica o universo obstétrico do painel de Internação (diagnóstico do capítulo XV e mulher de 10 a 59
anos), que deixa de fora os partos sem diagnóstico obstétrico registrado.

Um processo só (computador de 8 GB). Uso: py -3.12 14a_sih_partos_sus.py
Saída: base/sih_partos_sus.json  ->  {período: {cnes: nº de AIH de parto}}
"""
import collections, json, os, sys, time
import comum
comum.utf8()
sys.path.insert(0, comum.EXTRACAO_SIH)
import datasus_dbc
from dbf_rapido import registros_bytes

PASTA_RD = os.path.join(comum.EXTRACAO_SIH, "dados", "brutos", "sih")
PARTO = {"0310010039", "0310010047", "0310010055", "0411010034", "0411010026", "0411010042"}
ANOS = ("23", "24", "25", "26")
cont = {p: collections.Counter() for p in ("2023", "2024", "2025", "2026S1", "comp2023", "comp2024", "comp2025", "comp2026S1")}
t0 = time.time(); lidas = 0
for uf in sorted(v[0] for v in comum.UF.values()):
    arqs = sorted(a for a in os.listdir(PASTA_RD) if a.startswith("RD" + uf) and a[4:6] in ANOS and a.lower().endswith(".dbc"))
    for a in arqs:
        dados = datasus_dbc.decompress_bytes(open(os.path.join(PASTA_RD, a), "rb").read())
        for reg in registros_bytes(dados, ("CNES", "PROC_REA", "DT_INTER")):
            lidas += 1
            if reg["PROC_REA"].strip() not in PARTO: continue
            cnes = reg["CNES"].strip().zfill(7)
            if a[4:6] != "26": cont["comp20" + a[4:6]][cnes] += 1
            elif a[6:8] <= "06": cont["comp2026S1"][cnes] += 1
            d = reg["DT_INTER"].strip(); ano = d[:4]
            if ano in ("2023", "2024", "2025"): per = ano
            elif ano == "2026" and d[4:6] in ("01", "02", "03", "04", "05", "06"): per = "2026S1"
            else: continue
            cont[per][cnes] += 1
    print(f"{uf}: {len(arqs)} arquivos | AIH lidas até aqui {lidas:,} | {time.time() - t0:.0f}s", flush=True)
json.dump({p: dict(c) for p, c in cont.items()}, open(os.path.join(comum.BASE, "sih_partos_sus.json"), "w", encoding="utf-8"))
print("gravado base/sih_partos_sus.json |", {p: (len(c), sum(c.values())) for p, c in cont.items()})
