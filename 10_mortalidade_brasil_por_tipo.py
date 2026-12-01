# -*- coding: utf-8 -*-
"""Passo 10 - Mortalidade materna, fetal, neonatal e perinatal de todos os estabelecimentos do Brasil, agregada por
período, UF, tipo de estabelecimento e volume de nascimentos.

Insumos: base/sim_todos_estab_<período>.json (passo 08) e base/tipo_por_estabelecimento.json (passo 03).

Universo: os estabelecimentos com nascidos vivos no período, que são os que têm tipo, UF e volume definidos no passo
03. O óbito é contado no estabelecimento onde ocorreu e o denominador são os nascidos vivos do mesmo estabelecimento,
como no painel de Mortalidade das unidades acompanhadas. Óbitos ocorridos em estabelecimento sem nenhum nascido vivo
no período (hospitais sem maternidade) ficam fora dos três tipos e são contados à parte em "semNascimentos".

Uso:  py -3.12 10_mortalidade_brasil_por_tipo.py
Saída: base/mortalidade_brasil_por_tipo.json  ->  agregado[período]["UF|tipo|faixa"] = {nv, mat, fet, neo, np, ...distribuições}
"""
import collections, json, os, sys
import comum
comum.utf8()
B = lambda n: os.path.join(comum.BASE, n)
DISTR = ["mat_tipo", "mat_grupo", "fet_peso", "fet_momento", "fet_causa", "neo_momento", "neo_peso", "neo_causa", "neo_lbe", "np_peso", "np_causa"]

TIPO = json.load(open(B("tipo_por_estabelecimento.json"), encoding="utf-8"))
agreg, agreg_rs, resumo = {}, {}, {}
for per in TIPO:
    arq = B(f"sim_todos_estab_{per}.json")
    if not os.path.exists(arq):
        print(f"{per}: sem a contagem do SIM (passo 08); período pulado"); continue
    S = json.load(open(arq, encoding="utf-8")); E = S["estabelecimentos"]
    A = {}; ARS = {}                                         # por UF e por macrorregião e região de saúde
    def cel(A, k):
        if k not in A:
            A[k] = {"estab": 0, "nv": 0, "mat": 0, "fet": 0, "neo": 0, "np": 0}; A[k].update({d: {} for d in DISTR})
        return A[k]
    for c, t in TIPO[per].items():
        e = E.get(c)
        for d in (cel(A, f"{t['uf']}|{t['tipo']}|{t['faixa']}"), cel(ARS, f"{t['uf']}|{t['macro']}|{t['rs']}|{t['tipo']}|{t['faixa']}")):
            d["estab"] += 1; d["nv"] += t["nv"]
            if not e: continue
            for k in ("mat", "fet", "neo", "np"): d[k] += e[k]
            for k in DISTR:
                for lab, n in e[k].items(): d[k][lab] = d[k].get(lab, 0) + n
    fora = collections.Counter(); n_fora = 0
    for c, e in E.items():
        if c in TIPO[per]: continue
        n_fora += 1
        for k in ("mat", "fet", "neo", "np"): fora[k] += e[k]
    agreg[per] = A; agreg_rs[per] = {k: {x: v[x] for x in ("estab", "nv", "mat", "fet", "neo", "np")} for k, v in ARS.items()}
    tot = S["totais"]
    resumo[per] = {"totais": tot, "semNascimentos": dict(fora), "estabSemNascimentos": n_fora}
    for k in ("mat", "fet", "neo", "np"):
        assert sum(v[k] for v in A.values()) + fora[k] == tot[k], (per, k)
    pc = lambda k: f"{100 * fora[k] / tot[k]:.1f}%" if tot[k] else "-"
    print(f"{per}: maternos {tot['mat']:,} | fetais {tot['fet']:,} | neonatais {tot['neo']:,} | em estabelecimentos sem nascidos vivos no período "
          f"({n_fora:,}): maternos {fora['mat']:,} ({pc('mat')}), fetais {fora['fet']:,} ({pc('fet')}), neonatais {fora['neo']:,} ({pc('neo')})")
json.dump({"periodos": list(agreg), "resumo": resumo, "agregado": agreg}, open(B("mortalidade_brasil_por_tipo.json"), "w", encoding="utf-8"), ensure_ascii=False)
json.dump({"periodos": list(agreg_rs), "agregado": agreg_rs}, open(B("mortalidade_regioes_saude.json"), "w", encoding="utf-8"), ensure_ascii=False)
print("gravados base/mortalidade_brasil_por_tipo.json e base/mortalidade_regioes_saude.json")
