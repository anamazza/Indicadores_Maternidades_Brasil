# -*- coding: utf-8 -*-
"""Passo 09 - Conferência da mortalidade de todos os estabelecimentos (passos 07 e 08) contra os indicadores das
unidades acompanhadas que alimentam o painel de Mortalidade (os CSV de Mortalidade Indicadores/Pipeline_Python
listados no build_dados.py do painel).

Para cada unidade e período, compara todas as linhas de contagem: totais de óbitos maternos, fetais, perinatais e
neonatais (0 a 27, 0 a 6 e 7 a 27 dias) e cada distribuição (tipo e grupo de causa materna, faixa de peso, momento do
óbito, grupo de causas e evitabilidade). Compara também os nascidos vivos usados como denominador no painel com os do
SINASC por estabelecimento (passo 01).
O HCFAMEMA aparece nos indicadores como um complexo (2025523 = 2025507 + 2025523); aqui os dois códigos são somados.
"""
import collections, csv, json, os, sys
import comum, regras_mortalidade as R
comum.utf8()
B = lambda n: os.path.join(comum.BASE, n)
PIPE = os.path.join(comum.DOC, "Mortalidade Indicadores", "Pipeline_Python")
CSVS = ["indicadores_recalculados.csv", "indicadores_novas_2026-09.csv", "indicadores_2026S1.csv",
        "indicadores_adicional_2026-11.csv", "indicadores_adicional_2026-11b.csv"]
ALIAS = {"2025523": ["2025507", "2025523"]}

def meu(E, cnes):
    """Linhas (bloco, seção, rótulo) -> n, no formato dos CSV do painel, para um código (ou a soma do complexo)."""
    cods = ALIAS.get(cnes, [cnes]); z = collections.Counter(); D = collections.defaultdict(collections.Counter)
    for c in cods:
        e = E.get(c)
        if not e: continue
        for k in ("mat", "fet", "neo", "np"): z[k] += e[k]
        for k in e:
            if isinstance(e[k], dict):
                for lab, n in e[k].items(): D[k][lab] += n
    L = {}
    M, F, P, N = "MORTALIDADE MATERNA", "MORTALIDADE FETAL", "MORTALIDADE PERINATAL", "MORTALIDADE NEONATAL"
    L[(M, "Número de óbitos maternos", "Número de óbitos maternos")] = z["mat"]
    L[(M, "Tipo de causa obstétrica", "Total de óbitos maternos")] = z["mat"]
    for lab, t in (("Diretas (nº)", "Direta"), ("Indiretas (nº)", "Indireta"), ("Inespecíficas (nº)", "Inespecífica")):
        L[(M, "Tipo de causa obstétrica", lab)] = D["mat_tipo"][t]
    for g in R.DIRETAS: L[(M, "Grupo (direta)", g)] = D["mat_grupo"][g]
    L[(M, "Grupo (direta)", "Total diretas")] = D["mat_tipo"]["Direta"]
    for g in R.INDIRETAS: L[(M, "Grupo (indireta)", g)] = D["mat_grupo"][g]
    L[(M, "Grupo (indireta)", "Total indiretas")] = D["mat_tipo"]["Indireta"]
    L[(F, "Número de óbitos fetais", "Número de óbitos fetais")] = z["fet"]
    def dist(bloco, secao, cont, ordem, total):
        for lab in ordem: L[(bloco, secao, lab)] = cont[lab]
        L[(bloco, secao, "Total")] = total
    dist(F, "Faixa de peso ao nascer", D["fet_peso"], R.FAIXAS_PESO, z["fet"])
    dist(F, "Momento do óbito", D["fet_momento"], R.MOM_FET, z["fet"])
    dist(F, "Grupo de causas", D["fet_causa"], R.GC_ORDEM, z["fet"])
    peri = z["fet"] + z["np"]
    L[(P, "Número de óbitos perinatais", "Número de óbitos perinatais")] = peri
    dist(P, "Faixa de peso ao nascer", D["fet_peso"] + D["np_peso"], R.FAIXAS_PESO, peri)
    dist(P, "Momento do óbito (componente)", {"Fetal": z["fet"], "Neonatal precoce": z["np"]}, ["Fetal", "Neonatal precoce"], peri)
    dist(P, "Grupo de causas", D["fet_causa"] + D["np_causa"], R.GC_ORDEM, peri)
    L[(N, "Número de óbitos neonatais (0–27 dias)", "Número de óbitos neonatais (0–27 dias)")] = z["neo"]
    dist(N, "Momento do óbito (dias de vida)", D["neo_momento"], ["0 dias", "1-6 dias", "7-27 dias"], z["neo"])
    L[(N, "Número de óbitos neonatais 0–6 dias", "Número de óbitos neonatais 0–6 dias")] = z["np"]
    L[(N, "Número de óbitos neonatais 7–27 dias", "Número de óbitos neonatais 7–27 dias")] = z["neo"] - z["np"]
    dist(N, "Faixa de peso ao nascer", D["neo_peso"], R.FAIXAS_PESO, z["neo"])
    dist(N, "Grupo de causas", D["neo_causa"], R.GC_ORDEM, z["neo"])
    dist(N, "Grupo de causas evitáveis (LBE)", D["neo_lbe"], R.LBE_ORDEM, z["neo"])
    return L

SIM = {}; NV = {}
def base(per):
    if per not in SIM:
        a = B(f"sim_todos_estab_{per}.json")
        SIM[per] = json.load(open(a, encoding="utf-8"))["estabelecimentos"] if os.path.exists(a) else None
        NV[per] = json.load(open(B(f"nv_todos_estab_{per}.json"), encoding="utf-8"))["estabelecimentos"]
    return SIM[per]

# o arquivo mais recente vale para cada (unidade, período), como no painel
linhas = {}
for nome in CSVS:
    for r in csv.DictReader(open(os.path.join(PIPE, nome), encoding="utf-8")):
        per = "2026S1" if r["ano"].startswith("2026") else str(int(float(r["ano"])))
        linhas[(r["cnes"].zfill(7), per, r["bloco"], r["secao"], r["rotulo"])] = r
comp = dif = sem_par = nv_comp = nv_dif = 0; exemplos = []; unidades = collections.defaultdict(set); pulados = set()
for (cnes, per, bloco, secao, rot), r in linhas.items():
    E = base(per)
    if E is None: pulados.add(per); continue
    unidades[per].add(cnes)
    if r["n"] in ("", None): continue
    n = int(float(r["n"]))
    if rot == "Nascidos vivos (denominador)":
        meu_nv = sum(NV[per].get(c, {}).get("total", 0) for c in ALIAS.get(cnes, [cnes]))
        nv_comp += 1
        if meu_nv != n:
            nv_dif += 1
            if len(exemplos) < 12: exemplos.append(("NV", cnes, per, "painel", n, "SINASC", meu_nv))
        continue
    if rot == "Nascimentos (NV + óbitos fetais)": continue      # depende do denominador, conferido acima
    L = meu(E, cnes)
    if (bloco, secao, rot) not in L: sem_par += 1; continue
    comp += 1
    if L[(bloco, secao, rot)] != n:
        dif += 1
        if len(exemplos) < 12: exemplos.append((cnes, per, bloco, secao, rot, "painel", n, "aqui", L[(bloco, secao, rot)]))
for per in sorted(unidades): print(f"   {per}: {len(unidades[per])} unidades acompanhadas comparadas")
print(f"contagens de óbitos comparadas: {comp:,} | diferentes: {dif} | linhas do painel sem correspondência aqui: {sem_par}")
print(f"nascidos vivos (denominador do painel x SINASC por estabelecimento): {nv_comp:,} comparados | diferentes: {nv_dif}")
if pulados: print("períodos sem extração do SIM:", sorted(pulados))
for e in exemplos: print("   ", e)
sys.exit(1 if dif else 0)
