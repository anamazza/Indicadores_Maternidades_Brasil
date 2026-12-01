# -*- coding: utf-8 -*-
"""Passo 08 - Óbitos maternos, fetais e neonatais por estabelecimento de ocorrência, de TODOS os estabelecimentos do
Brasil, com as regras do painel de Mortalidade (regras_mortalidade.py).

Lê base/sim_do_<ano>.parquet e base/sim_dofet_<ano>.parquet (passo 07). Em 2026 entram os óbitos de janeiro a junho,
pela data do óbito, como no painel.
Para cada estabelecimento guarda as contagens e as distribuições que o painel de Mortalidade mostra:
  maternos: total, tipo de causa obstétrica e grupo de causa;
  fetais (22 semanas ou mais, ou 500 g ou mais): total, faixa de peso, momento do óbito e grupo de causas;
  neonatais (0 a 27 dias): total, dias de vida, faixa de peso, grupo de causas e evitabilidade (LBE);
  neonatais precoces (0 a 6 dias): faixa de peso e grupo de causas, para compor os perinatais com os fetais.

Uso:  py -3.12 08_sim_por_estabelecimento.py
Saída: base/sim_todos_estab_<período>.json
"""
import json, os, sys, time
import pandas as pd
import comum, regras_mortalidade as R
comum.utf8()
B = lambda n: os.path.join(comum.BASE, n)

def conta(df, col):
    """{cnes: {rótulo: n}}"""
    out = {}
    if len(df):
        for (c, lab), n in df.groupby(["cnes", col]).size().items():
            out.setdefault(c, {})[lab] = int(n)
    return out

for per in ["2019", "2020", "2021", "2022", "2023", "2024", "2025", "2026S1"]:
    ano = per[:4]
    if not (os.path.exists(B(f"sim_do_{ano}.parquet")) and os.path.exists(B(f"sim_dofet_{ano}.parquet"))):
        print(f"{per}: extração do SIM não está em disco (passo 07); período pulado"); continue
    t0 = time.time()
    mat, fet, neo = R.prepara(pd.read_parquet(B(f"sim_do_{ano}.parquet")), pd.read_parquet(B(f"sim_dofet_{ano}.parquet")),
                              int(ano), set(range(1, 7)) if per.endswith("S1") else None)
    np_ = neo[neo.idade_dias <= 6]
    partes = {"mat_tipo": conta(mat, "tipo"), "mat_grupo": conta(mat, "grupo"),
              "fet_peso": conta(fet, "faixa_peso"), "fet_momento": conta(fet, "momento"), "fet_causa": conta(fet, "grupo_causa"),
              "neo_momento": conta(neo, "momento"), "neo_peso": conta(neo, "faixa_peso"), "neo_causa": conta(neo, "grupo_causa"),
              "neo_lbe": conta(neo, "lbe"), "np_peso": conta(np_, "faixa_peso"), "np_causa": conta(np_, "grupo_causa")}
    tot = {"mat": mat.groupby("cnes").size(), "fet": fet.groupby("cnes").size(), "neo": neo.groupby("cnes").size(), "np": np_.groupby("cnes").size()}
    E = {}
    for c in sorted(set().union(*[set(t.index) for t in tot.values()])):
        d = {k: int(t.get(c, 0)) for k, t in tot.items()}
        for k, p in partes.items(): d[k] = p.get(c, {})
        E[c] = d
    json.dump({"periodo": per, "totais": {k: int(t.sum()) for k, t in tot.items()}, "estabelecimentos": E},
              open(B(f"sim_todos_estab_{per}.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print(f"{per}: {len(E):,} estabelecimentos com óbitos | maternos {len(mat):,} | fetais {len(fet):,} | neonatais {len(neo):,} "
          f"(0 a 6 dias: {len(np_):,}) | perinatais {len(fet) + len(np_):,} ({time.time() - t0:.0f}s)", flush=True)
