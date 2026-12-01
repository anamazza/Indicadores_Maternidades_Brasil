# -*- coding: utf-8 -*-
"""Passo 12 - Conferência das internações de todos os estabelecimentos (passo 11) contra as tabulações das unidades
acompanhadas que alimentam o painel de Internação (Extracao_SIH/saida/tabulacao_114_v3, tabulacao_2026S1 e as
adicionais).

Para cada unidade e período, monta as mesmas linhas (mesmas fórmulas e arredondamento de tabula_periodo.py) e compara
todas as que não dependem dos arquivos de serviços profissionais nem dos leitos: número de internações obstétricas,
motivos, aborto legal, AMIU, acompanhante, partos em CPN, tempos médios de permanência, internações neonatais, UTI
neonatal e grupos de causas neonatais.
"""
import json, os, sys
import comum
comum.utf8()
B = lambda n: os.path.join(comum.BASE, n)
SAIDA = os.path.join(comum.EXTRACAO_SIH, "saida")
GRUPOS_NEO = ["Asfixia/Hipóxia", "Infecções perinatais", "Transtornos cardiovasculares perinatais", "Afecções respiratórias do RN",
              "Condições relacionadas a fatores maternos", "Prematuridade e baixo peso ao nascer", "Transtornos metabólicos e endócrinos",
              "Anomalias congênitas", "Causas mal definidas", "Outras afecções do período perinatal", "Demais causas"]

def pc(c, n, d): return round(100.0 * c.get(n, 0) / c[d], 2) if c.get(d) else None
def media(c, s, n): return round(c[s] / c[n], 2) if c.get(n) else None

def linhas(c):
    L = {}
    L["Número de internações obstétricas"] = c.get("obst", 0)
    for m in ("Parto", "Aborto", "Intercorrências Clínicas", "Outros"):
        L[f"Distribuição percentual das internações obstétricas por motivos de internação - {m}"] = pc(c, "mot_" + m, "obst") if c.get("obst") else 0
    L["Número de internações obstétricas para assistência ao aborto legal"] = c.get("aborto_legal", 0)
    L["Porcentagem de AMIU dentre procedimentos de esvaziamento uterino"] = (round(100.0 * c.get("amiu", 0) / (c.get("amiu", 0) + c.get("curet_pos", 0)), 2)
                                                                               if (c.get("amiu", 0) + c.get("curet_pos", 0)) else 0)
    L["Porcentagem de internações que resultaram em parto com presença de acompanhante"] = pc(c, "ac_parto_c", "ac_parto_t") or 0
    L["Porcentagem de internações para assistência ao parto vaginal com presença de acompanhante"] = pc(c, "ac_pv_c", "ac_pv_t") or 0
    L["Porcentagem de internações para cesariana com presença de acompanhante"] = pc(c, "ac_ces_c", "ac_ces_t") or 0
    L["Porcentagem de internações para aborto com presença de acompanhante"] = pc(c, "ac_ab_c", "ac_ab_t") or 0
    L["Número de partos em Centro de Parto Normal"] = c.get("cpn", 0)
    L["Tempo médio de permanência - geral"] = media(c, "perm_s_geral", "perm_n_geral") or 0
    L["Tempo médio de permanência - parto vaginal"] = media(c, "perm_s_pv", "perm_n_pv") or 0
    L["Tempo médio de permanência - cesariana"] = media(c, "perm_s_ces", "perm_n_ces") or 0
    L["Tempo médio de permanência - aborto"] = media(c, "perm_s_ab", "perm_n_ab") or 0
    L["Tempo médio de permanência - intercorrências clínicas"] = media(c, "perm_s_int", "perm_n_int") or 0
    L["Número de internações neonatais"] = c.get("neo", 0)
    L["Porcentagem de internações neonatais em UTI neonatal"] = pc(c, "neo_utin", "neo") or 0
    L["Tempo médio de permanência - UTI neonatal"] = media(c, "utin_dias_todas", "utin_aih_todas") or 0
    for nome in GRUPOS_NEO:
        L[f"Distribuição percentual das internações neonatais por grupos de causas - {nome}"] = pc(c, f"neo_g_{nome}", "neo") or 0
    return L

MEU = {}
def meu(per):
    if per not in MEU:
        MEU[per] = json.load(open(B(f"sih_todos_estab_{per}.json"), encoding="utf-8"))["estabelecimentos"]
    return MEU[per]

# fontes: (arquivo, períodos na ordem dos valores)
fontes = []
for pasta, pers in (("tabulacao_114_v3", [str(a) for a in range(2019, 2026)]), ("tabulacao_2026S1", ["2026S1"])):
    for f in sorted(os.listdir(os.path.join(SAIDA, pasta))):
        if f.endswith(".json"): fontes.append((os.path.join(SAIDA, pasta, f), pers))
for f in ("tabulacao_adicionais_pe.json", "tabulacao_adicionais_ma_ce_sp.json", "tabulacao_adicionais_rs_ba.json"):
    if os.path.exists(os.path.join(SAIDA, f)): fontes.append((os.path.join(SAIDA, f), [str(a) for a in range(2019, 2026)]))

comp = dif = 0; unidades = set(); por_linha = {}; exemplos = []
for arq, pers in fontes:
    for cnes, L in json.load(open(arq, encoding="utf-8"))["unidades"].items():
        unidades.add(cnes)
        for i, per in enumerate(pers):
            minhas = linhas(meu(per).get(cnes, {}))
            for rot, vals in L.items():
                if rot not in minhas or i >= len(vals) or vals[i] is None: continue
                a, b = vals[i], minhas[rot]
                comp += 1
                if abs(float(a) - float(b)) > 0.005:
                    dif += 1; por_linha[rot] = por_linha.get(rot, 0) + 1
                    if len(exemplos) < 15: exemplos.append((cnes, per, rot[:70], "painel", a, "aqui", b))
print(f"{len(unidades)} unidades acompanhadas | {comp:,} valores comparados | diferentes: {dif}")
for rot, n in sorted(por_linha.items(), key=lambda x: -x[1])[:12]: print(f"   {n:>5}  {rot}")
for e in exemplos: print("   ", e)
sys.exit(1 if dif else 0)
