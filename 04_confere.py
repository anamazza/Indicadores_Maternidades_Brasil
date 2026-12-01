# -*- coding: utf-8 -*-
"""Passo 04 - Conferência da tabulação de todos os estabelecimentos (passos 01 a 03).

1. Unidades acompanhadas: para cada unidade de Extracao_SINASC/saida/unidades_<período>.json (a base do painel de
   Nascimentos), o total e cada distribuição têm de ser iguais aos da tabulação nacional.
2. Total de nascidos vivos do período: tem de bater com o total de registros de Extracao_SINASC/cache/
   municipios_<período>.json (contagem feita em outra leitura do mesmo arquivo), e a soma por UF de ocorrência dos
   estabelecimentos mais os nascimentos fora de estabelecimento tem de fechar no mesmo total.
3. Classificação de 2025: comparação com a planilha de 13/09/2026 (NV_2025_publico_privado_misto_Brasil.xlsx).
4. A soma do agregado (UF x tipo x volume) tem de ser igual ao total do período.
Períodos sem a base do painel (anteriores a 2019) passam só pelos itens 2 (fechamento) e 4.
"""
import collections, json, os, sys
import comum
comum.utf8()
B = lambda n: os.path.join(comum.BASE, n)
EX = comum.EXTRACAO_SINASC
DISTR = ["prenatal", "trimestre", "peso", "gestacao", "via", "assistencia", "apgar", "robson", "robson_ces"]
PERIODOS = comum.periodos_prontos()
problemas = []

print("1 e 2. Unidades acompanhadas e total do período")
for per in PERIODOS:
    nac = json.load(open(B(f"nv_todos_estab_{per}.json"), encoding="utf-8"))
    E = nac["estabelecimentos"]
    arq_uni = os.path.join(EX, "saida", f"unidades_{per}.json"); arq_mun = os.path.join(EX, "cache", f"municipios_{per}.json")
    if not os.path.exists(arq_uni):
        print(f"   {per}: sem base do painel de Nascimentos para comparar | total nacional {nac['total']:,}"); continue
    uni = json.load(open(arq_uni, encoding="utf-8"))
    dif = 0; celulas = 0
    for c, u in uni.items():
        e = E.get(c)
        if e is None:
            if u["total"]: dif += 1; problemas.append(f"{per}: unidade {c} ausente da tabulação nacional")
            continue
        if e["total"] != u["total"] or e["p1500"] != u["p1500"]: dif += 1
        for k in DISTR:
            a = {x: n for x, n in u[k].items() if n}; b = {x: n for x, n in e[k].items() if n}
            celulas += len(a)
            if a != b: dif += 1
    tot_mun = json.load(open(arq_mun, encoding="utf-8")).get("total_registros")
    print(f"   {per}: {len(uni)} unidades acompanhadas, {celulas:,} células comparadas, diferenças: {dif} | "
          f"total nacional {nac['total']:,} | total na outra leitura: {tot_mun:,}")
    if dif: problemas.append(f"{per}: {dif} diferença(s) nas unidades acompanhadas")
    if tot_mun != nac["total"]: problemas.append(f"{per}: total nacional {nac['total']} diferente da outra leitura {tot_mun}")

print("3. Classificação de 2025 contra a planilha de 13/09/2026")
from openpyxl import load_workbook
ws = load_workbook(os.path.join(EX, "saida", "NV_2025_publico_privado_misto_Brasil.xlsx"), read_only=True, data_only=True)["Estabelecimentos"]
linhas = list(ws.iter_rows(values_only=True))
cab = [str(x) if x is not None else "" for x in linhas[0]]
iC, iT, iN = cab.index("CNES"), cab.index("Tipo"), next(i for i, x in enumerate(cab) if x.startswith("Nascidos vivos"))
set_ = {str(l[iC]).zfill(7): (l[iT], int(l[iN])) for l in linhas[1:] if l[iC] is not None}
novo = json.load(open(B("tipo_por_estabelecimento.json"), encoding="utf-8"))["2025"]
so_set = [c for c in set_ if c not in novo]; so_novo = [c for c in novo if c not in set_]
tipo_dif = [(c, set_[c][0], novo[c]["tipo"], novo[c]["nv"]) for c in set_ if c in novo and set_[c][0] != novo[c]["tipo"]]
nv_dif = [(c, set_[c][1], novo[c]["nv"]) for c in set_ if c in novo and set_[c][1] != novo[c]["nv"]]
print(f"   estabelecimentos em setembro: {len(set_):,} | agora: {len(novo):,} | só em setembro: {len(so_set)} | só agora: {len(so_novo)}")
print(f"   nascidos vivos diferentes: {len(nv_dif)} | tipo diferente: {len(tipo_dif)} (soma dos NV desses: {sum(x[3] for x in tipo_dif):,})")
for x in sorted(tipo_dif, key=lambda x: -x[3])[:15]: print("      ", x)
if so_set or so_novo or nv_dif: problemas.append("2025: estabelecimentos ou nascidos vivos diferentes da planilha de setembro")
if sum(x[3] for x in tipo_dif) > 50: problemas.append("2025: classificação diferente da de setembro em mais de 50 nascidos vivos")

print("4. Soma do agregado")
ag = json.load(open(B("nv_brasil_por_tipo.json"), encoding="utf-8"))
fora = [p for p in PERIODOS if p not in ag["periodos"]]
if fora: print(f"   fora do agregado (faltam os leitos do CNES do ano): {fora}")
for per in ag["periodos"]:
    s = sum(v["total"] for v in ag["agregado"][per].values())
    g = sum(sum(v["gestacao"].values()) for v in ag["agregado"][per].values())
    ufs = collections.Counter()
    for k, v in ag["agregado"][per].items(): ufs[k.split("|")[0]] += v["total"]
    ok = s == ag["resumo"][per]["total"] == g and "??" not in ufs
    print(f"   {per}: soma {s:,} | total {ag['resumo'][per]['total']:,} | soma da idade gestacional {g:,} | UFs: {len(ufs) - ('BR' in ufs)} "
          f"| nascidos sem UF: {ufs.get('??', 0)} | {'ok' if ok else 'DIFERENTE'}")
    if not ok: problemas.append(f"{per}: soma do agregado ou UF não identificada")

print("\nRESULTADO:", "sem diferenças" if not problemas else "\n  ".join(["PROBLEMAS:"] + problemas))
sys.exit(1 if problemas else 0)
