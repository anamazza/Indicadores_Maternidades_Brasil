# -*- coding: utf-8 -*-
"""Passo 06 - Monta o painel (index.html, arquivo único) a partir de base/nv_brasil_por_tipo.json e painel_base.html.

Os dados vão embutidos no HTML, já agregados por período, UF, tipo de estabelecimento (públicos, mistos, privados) e
faixa de volume de nascimentos. Nenhum dado de estabelecimento individual vai para o painel.
Uso: py -3.12 06_montar_painel.py
"""
import json, os, sys
from datetime import date
import comum
from comum import PUB, MIS, PRIV
comum.utf8()

B = json.load(open(os.path.join(comum.BASE, "nv_brasil_por_tipo.json"), encoding="utf-8"))
PER = B["periodos"]; FAIXAS = B["faixas"]; TIPOS = [PUB, MIS, PRIV]
CAMPOS = ["estab", "total", "g37", "gIgn", "p1500", "p2500", "ces", "viaIgn", "vag", "enf", "assIgn", "pn7", "pnIgn",
          "tri1", "triTot", "triIgn", "apg06", "apgTot", "apgNI"] + [f"r{g}" for g in range(1, 6)] + [f"rc{g}" for g in range(1, 6)]          + ["mat", "fet", "neo", "np"]                       # óbitos maternos, fetais, neonatais (0 a 27 dias) e neonatais precoces (0 a 6)
# mortalidade (passo 10): mesmas chaves do agregado de nascimentos; período sem os óbitos tabulados fica com zeros e é
# marcado em semMortalidade, para o painel não mostrar taxa zero
MORT = json.load(open(os.path.join(comum.BASE, "mortalidade_brasil_por_tipo.json"), encoding="utf-8"))["agregado"]     if os.path.exists(os.path.join(comum.BASE, "mortalidade_brasil_por_tipo.json")) else {}

def celula(v):
    g, p, via, a, pn, tr, ap = v["gestacao"], v["peso"], v["via"], v["assistencia"], v["prenatal"], v["trimestre"], v["apgar"]
    lin = [v["estab"], v["total"],
           sum(g.get(x, 0) for x in ("Menos 22", "22 a 27", "28 a 31", "32 a 36")), g.get("N Inf", 0),
           v["p1500"], sum(p.get(x, 0) for x in ("0g a 999g", "1000g a 1499g", "1500g a 2499g")),
           via.get("Cesarea", 0), via.get("Ignorado", 0), sum(a.values()), a.get("Enferm/Obstetriz", 0), a.get("Ignorado", 0),
           pn.get("7 e + consultas", 0), pn.get("Ignorado", 0),
           tr.get("Primeiro Trimestre", 0), sum(tr.values()), tr.get("Ignorado", 0),
           ap.get("0 a 3", 0) + ap.get("4 a 6", 0), sum(ap.values()), ap.get("N Inf", 0) + ap.get("Ign", 0)]
    lin += [v["robson"].get(f"Grupo {n}", 0) for n in range(1, 6)] + [v["robson_ces"].get(f"Grupo {n}", 0) for n in range(1, 6)]
    assert sum(a.values()) == via.get("Parto Vaginal", 0), "partos vaginais diferentes entre via e assistência"
    assert v["p1500"] == p.get("0g a 999g", 0) + p.get("1000g a 1499g", 0), "menos de 1500 g diferente entre os dois campos"
    return lin

cel = {}
for per in PER:
    d = {}
    for k, v in B["agregado"][per].items():
        uf, tp, fx = k.split("|")
        if tp not in TIPOS: continue                        # não identificado e fora de estabelecimento ficam fora
        m = MORT.get(per, {}).get(k)
        if per in MORT:
            assert m is not None and m["nv"] == v["total"] and m["estab"] == v["estab"], f"mortalidade e nascimentos diferentes em {per} {k}"
        d[f"{uf}|{TIPOS.index(tp)}|{FAIXAS.index(fx)}"] = celula(v) + ([m["mat"], m["fet"], m["neo"], m["np"]] if m else [0, 0, 0, 0])
    cel[per] = d

ult = PER[-1]
periodo_txt = (f"{PER[0]} a {PER[-2]} e janeiro a junho de {ult[:4]}" if ult.endswith("S1") else f"{PER[0]} a {ult}")
DADOS = {
    "periodos": PER, "rotulos": [comum.rotulo(p) for p in PER], "periodoTexto": periodo_txt, "campos": CAMPOS, "faixas": FAIXAS,
    "ufs": [[v[0], v[1], comum.REGIAO[k[0]]] for k, v in sorted(comum.UF.items(), key=lambda kv: kv[1][1])],
    "fonte": ("Fonte: Ministério da Saúde, SINASC (nascidos vivos por estabelecimento de ocorrência), SIM (óbitos por estabelecimento "
              "de ocorrência) e CNES (natureza jurídica e leitos). "
              + (f"Dados de {ult[:4]} de janeiro a junho, preliminares. " if ult.endswith("S1") else "")
              + f"Tabulação de {date.today().strftime('%d/%m/%Y')}."),
    "semMortalidade": [p for p in PER if p not in MORT],
    "c": cel,
}
base = open(os.path.join(comum.PROJ, "painel_base.html"), encoding="utf-8").read()
assert base.count("/*DADOS*/null") == 1
html = base.replace("/*DADOS*/null", json.dumps(DADOS, ensure_ascii=False, separators=(",", ":")))
dst = os.path.join(comum.PROJ, "index.html")
open(dst, "w", encoding="utf-8", newline="\n").write(html)
print(f"gerado {dst} ({os.path.getsize(dst) // 1024} KB) | períodos: {PER[0]} a {PER[-1]} | células: {sum(len(d) for d in cel.values()):,}")
