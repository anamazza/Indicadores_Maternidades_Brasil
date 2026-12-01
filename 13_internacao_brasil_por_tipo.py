# -*- coding: utf-8 -*-
"""Passo 13 - Internações obstétricas e neonatais (SIH/SUS) de todos os estabelecimentos do Brasil, agregadas por
período, UF, tipo de estabelecimento e volume de nascimentos.

Insumos: base/sih_todos_estab_<período>.json (passo 11) e base/tipo_por_estabelecimento.json (passo 03).

Universo: os estabelecimentos com nascidos vivos no período (os que têm tipo, UF e volume definidos no passo 03).
Internações em estabelecimento sem nenhum nascido vivo no período ficam fora dos três tipos e são contadas à parte.
O SIH só registra internações pagas pelo SUS: estabelecimento privado sem SUS não aparece, e o misto aparece só com
a parte SUS.

Uso:  py -3.12 13_internacao_brasil_por_tipo.py
Saída: base/internacao_brasil_por_tipo.json  ->  agregado[período]["UF|tipo|faixa"] = {estab, nv, estabSih, contadores...}
"""
import collections, json, os, sys
import comum
comum.utf8()
B = lambda n: os.path.join(comum.BASE, n)

TIPO = json.load(open(B("tipo_por_estabelecimento.json"), encoding="utf-8"))
agreg, agreg_rs, resumo = {}, {}, {}
for per in TIPO:
    arq = B(f"sih_todos_estab_{per}.json")
    if not os.path.exists(arq):
        print(f"{per}: sem a tabulação do SIH (passo 11); período pulado"); continue
    E = json.load(open(arq, encoding="utf-8"))["estabelecimentos"]
    A = collections.defaultdict(collections.Counter); ARS = collections.defaultdict(collections.Counter); uf_dif = 0
    for c, t in TIPO[per].items():
        e = E.get(c)
        if e and e["uf"] != t["uf"]: uf_dif += 1
        for d in (A[f"{t['uf']}|{t['tipo']}|{t['faixa']}"], ARS[f"{t['uf']}|{t['macro']}|{t['rs']}|{t['tipo']}|{t['faixa']}"]):
            d["estab"] += 1; d["nv"] += t["nv"]
            if not e: continue
            d["estabSih"] += 1
            for k, v in e.items():
                if k != "uf": d[k] += v
    fora = collections.Counter(); n_fora = 0
    for c, e in E.items():
        if c in TIPO[per]: continue
        n_fora += 1; fora["obst"] += e.get("obst", 0); fora["neo"] += e.get("neo", 0); fora["parto"] += e.get("mot_Parto", 0)
    tot = {k: sum(e.get(k, 0) for e in E.values()) for k in ("obst", "neo")}
    for k in ("obst", "neo"):
        assert sum(v[k] for v in A.values()) + fora[k] == tot[k], (per, k)
    agreg[per] = {k: dict(v) for k, v in A.items()}; agreg_rs[per] = {k: dict(v) for k, v in ARS.items()}
    resumo[per] = {"totais": tot, "semNascimentos": dict(fora), "estabSemNascimentos": n_fora, "ufDiferente": uf_dif}
    pc = lambda k: f"{100 * fora[k] / tot[k]:.1f}%" if tot[k] else "-"
    com = collections.Counter()
    for k, v in A.items(): com[k.split("|")[1]] += v["estabSih"]
    print(f"{per}: internações obstétricas {tot['obst']:,} | neonatais {tot['neo']:,} | em estabelecimentos sem nascidos vivos no período "
          f"({n_fora:,}): obstétricas {fora['obst']:,} ({pc('obst')}), neonatais {fora['neo']:,} ({pc('neo')}) | "
          f"estabelecimentos com AIH por tipo: {dict(com)} | UF diferente entre SIH e SINASC: {uf_dif}")
json.dump({"periodos": list(agreg), "resumo": resumo, "agregado": agreg}, open(B("internacao_brasil_por_tipo.json"), "w", encoding="utf-8"), ensure_ascii=False)
json.dump({"periodos": list(agreg_rs), "agregado": agreg_rs}, open(B("internacao_regioes_saude.json"), "w", encoding="utf-8"), ensure_ascii=False)
print("gravados base/internacao_brasil_por_tipo.json e base/internacao_regioes_saude.json")
