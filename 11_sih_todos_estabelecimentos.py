# -*- coding: utf-8 -*-
"""Passo 11 - Internações obstétricas e neonatais (SIH/SUS) de TODOS os estabelecimentos do Brasil, por período.

Lê os arquivos reduzidos de AIH (RD<UF><AAMM>.dbc) que estão no projeto de internação e aplica, a cada AIH, as regras
do painel de Internação: as de tabula_periodo.py / 55_tabula_114_v3.py (regras v3, aprovadas pela coordenação em
09/09/2026), copiadas sem alteração no laço abaixo, e as funções de regras_sih.py, importadas de lá.

Fica de fora, nesta versão, o que depende de outros arquivos:
  - morbidade materna grave e analgesia (usam os arquivos de serviços profissionais, SP, que só foram lidos para as
    unidades acompanhadas);
  - taxas de ocupação (usam os leitos de cada unidade por competência).

A AIH entra no período da data de internação (em 2026, janeiro a junho) e só é lida de arquivos de competência do
mesmo ano em diante, como no original. O SIH só registra internações pagas pelo SUS.

Uso:  py -3.12 11_sih_todos_estabelecimentos.py            # todos os períodos, todas as UFs (demora)
      py -3.12 11_sih_todos_estabelecimentos.py --lotes 19 20   # só os lotes desses anos de competência, sem consolidar
Saída: base/sih_todos_estab_<período>.json  ->  {cnes: {"uf": UF, contador: n, ...}}
"""
import collections, json, os, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
import comum

PASTA_RD = os.path.join(comum.EXTRACAO_SIH, "dados", "brutos", "sih")
PERIODOS = ["2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024", "2025", "2026S1"]
ANO_INICIAL = 2016                                           # 01/12/2026: série desde 2016 (antes, 2019)
TAREFAS = os.path.join(comum.BASE, "sih_tarefas")            # um arquivo por UF e ano de competência (lotes prontos)
PROCESSOS = 2                                                # cada lote descomprime arquivos grandes na memória: com 8 GB, não passar de 3


def _faixa(p, a, b):
    return tuple(f"{p}{i:02d}" for i in range(a, b + 1))
GRUPOS_NEO = [
    ("Asfixia/Hipóxia", _faixa("P", 20, 21)),
    ("Infecções perinatais", _faixa("P", 35, 39)),
    ("Transtornos cardiovasculares perinatais", ("P29",)),
    ("Afecções respiratórias do RN", _faixa("P", 22, 28)),
    ("Condições relacionadas a fatores maternos", _faixa("P", 0, 4)),
    ("Prematuridade e baixo peso ao nascer", ("P07",)),
    ("Transtornos metabólicos e endócrinos", _faixa("P", 70, 74)),
    ("Anomalias congênitas", tuple(f"Q{i:02d}" for i in range(0, 100))),
    ("Causas mal definidas", tuple(f"R{i:02d}" for i in range(0, 100))),
    ("Outras afecções do período perinatal", _faixa("P", 0, 96)),
]
NOME_DEMAIS = "Demais causas"

def grupo_neo_princ(diags):
    d = diags[0] if diags else ""
    for nome, pref in GRUPOS_NEO:
        if d.startswith(pref):
            return nome
    return NOME_DEMAIS


def tabula(uf, aa):
    """Arquivos de uma UF e de um ano de competência: {(cnes, período): contadores}."""
    sys.path.insert(0, comum.EXTRACAO_SIH)
    import datasus_dbc
    from dbf_rapido import registros_bytes
    import regras_sih as R
    PV3 = set(R.PROC_PARTO_VAGINAL) | {"0409060313"}
    CES3 = set(R.PROC_CESARIANA)
    PARTO3 = PV3 | CES3
    INTERC3 = set(R.PROC_INTERC) - {"0409060313"}
    def motivo_v3(p):
        if p in R.PROC_ABORTO_GRUPO: return "Aborto"
        if p in PARTO3: return "Parto"
        if p in INTERC3: return "Intercorrências Clínicas"
        return "Outros"
    CAMPOS = tuple(dict.fromkeys(R.CAMPOS_DICIONARIO))
    arqs = sorted(a for a in os.listdir(PASTA_RD) if a.startswith("RD" + uf + aa) and a.endswith(".dbc"))
    acc = collections.defaultdict(collections.Counter); lidas = 0
    for a in arqs:
        dados = datasus_dbc.decompress_bytes(open(os.path.join(PASTA_RD, a), "rb").read())
        for reg in registros_bytes(dados, CAMPOS):
            lidas += 1
            ano = R.ano_internacao(reg)
            if ano is None or ano < ANO_INICIAL or ano > 2026 or ano % 100 > int(aa):   # só competência do ano de internação em diante
                continue
            if ano == 2026:
                d = (reg.get("DT_INTER", "") or "").strip()
                if not (len(d) >= 6 and d[4:6].isdigit() and 1 <= int(d[4:6]) <= 6):
                    continue
                per = "2026S1"
            else:
                per = str(ano)
            cnes = reg["CNES"].strip()
            c = acc[(cnes, per)]
            c["aih"] += 1
            # ---- daqui em diante, o laço de tabula_periodo.py, sem a morbidade materna grave e a analgesia
            p = (reg.get("PROC_REA", "") or "").strip()
            perm = R.dias_perm(reg)
            mu = (reg.get("MARCA_UTI", "") or "").strip()
            d_uti = R.inteiro(reg, "UTI_MES_TO")
            diags = [d for d in ((reg.get(cf, "") or "").strip().replace(".", "") for cf in R.CAMPOS_DIAG) if d]
            if mu in ("81", "82") and d_uti > 0:
                c["utin_aih_todas"] += 1
                c["utin_dias_todas"] += d_uti
            if p in PV3:
                c["pv_tot"] += 1
            ci = (reg.get("COD_IDADE", "") or "").strip(); idade = (reg.get("IDADE", "") or "").strip()
            if ci.isdigit() and int(ci) <= 2 and idade.isdigit() and int(idade) <= 27:
                c["neo"] += 1
                if mu in ("81", "82"):
                    c["neo_utin"] += 1
                c["neo_g_" + grupo_neo_princ(diags)] += 1
            if p == R.PROC_CPN: c["cpn"] += 1
            if p in R.PROC_AMIU: c["amiu"] += 1
            if p == "0411020013": c["curet_pos"] += 1
            if p == "0409060046": c["curet_semio"] += 1
            acomp = R.tem_acompanhante(reg)
            if p in PARTO3:
                c["ac_parto_t"] += 1; c["ac_parto_c"] += acomp
            if p in PV3:
                c["ac_pv_t"] += 1; c["ac_pv_c"] += acomp
            if p in CES3:
                c["ac_ces_t"] += 1; c["ac_ces_c"] += acomp
            if not R.eh_obstetrica_dicionario(reg) or not R.eh_mulher_10_59(reg):
                continue
            c["obst"] += 1
            mot = motivo_v3(p)
            c["mot_" + mot] += 1
            if R.eh_aborto_legal_dicionario(reg) and mot == "Aborto":
                c["aborto_legal"] += 1
                c["ac_ab_t"] += 1; c["ac_ab_c"] += acomp
            if perm is not None:
                c["perm_s_geral"] += perm; c["perm_n_geral"] += 1
                if p in PV3: c["perm_s_pv"] += perm; c["perm_n_pv"] += 1
                if p in CES3: c["perm_s_ces"] += perm; c["perm_n_ces"] += 1
                if mot == "Aborto": c["perm_s_ab"] += perm; c["perm_n_ab"] += 1
                if mot == "Intercorrências Clínicas": c["perm_s_int"] += perm; c["perm_n_int"] += 1
        del dados
    # só interessa quem teve internação obstétrica, neonatal, parto ou esvaziamento uterino
    chaves = ("obst", "neo", "pv_tot", "ac_parto_t", "amiu", "curet_pos", "cpn", "utin_aih_todas")
    res = {"uf": uf, "aa": aa, "arquivos": len(arqs), "lidas": lidas,
           "acc": {f"{k[0]}|{k[1]}": dict(v) for k, v in acc.items() if any(v.get(x) for x in chaves)}}
    # cada lote é gravado ao terminar: se a rodada cair, os lotes prontos não são refeitos
    tmp = os.path.join(TAREFAS, f"{uf}{aa}.json.part")
    json.dump(res, open(tmp, "w", encoding="utf-8"), ensure_ascii=False)
    os.replace(tmp, os.path.join(TAREFAS, f"{uf}{aa}.json"))
    return uf, aa, len(arqs), lidas


if __name__ == "__main__":
    comum.utf8()
    ufs = sorted({a[2:4] for a in os.listdir(PASTA_RD) if a.startswith("RD") and a.endswith(".dbc")})
    anos = sorted({a[4:6] for a in os.listdir(PASTA_RD) if a.startswith("RD") and a.endswith(".dbc")})
    tarefas = [(uf, aa) for uf in ufs for aa in anos]
    tam = lambda t: sum(os.path.getsize(os.path.join(PASTA_RD, a)) for a in os.listdir(PASTA_RD) if a.startswith("RD" + t[0] + t[1]))
    pesos = {t: tam(t) for t in tarefas}; tarefas.sort(key=lambda t: -pesos[t])
    os.makedirs(TAREFAS, exist_ok=True)
    falta = [t for t in tarefas if not os.path.exists(os.path.join(TAREFAS, f"{t[0]}{t[1]}.json"))]
    # "--lotes 19 20 ..." faz só os lotes desses anos de competência e para antes de consolidar (serve para adiantar os anos cujos
    # arquivos já estão completos enquanto outros ainda estão sendo baixados)
    so_lotes = sys.argv[2:] if len(sys.argv) > 2 and sys.argv[1] == "--lotes" else None
    if so_lotes: falta = [t for t in falta if t[1] in so_lotes]
    print(f"{len(ufs)} UFs, anos de competência {anos[0]} a {anos[-1]}, {len(tarefas)} lotes, {len(falta)} a fazer", flush=True)
    t0 = time.time(); lidas = arqs = 0
    with ProcessPoolExecutor(max_workers=PROCESSOS) as ex:
        futs = [ex.submit(tabula, *t) for t in falta]
        for i, f in enumerate(as_completed(futs), 1):
            uf, aa, n_arq, n_lidas = f.result(); lidas += n_lidas; arqs += n_arq
            if i % 10 == 0 or i == len(falta):
                print(f"  {i}/{len(falta)} lotes, {arqs} arquivos, {lidas:,} AIH lidas ({time.time() - t0:.0f}s)", flush=True)
    if so_lotes:
        print("lotes prontos; consolidação não feita"); sys.exit(0)
    total = collections.defaultdict(collections.Counter); uf_de = {}; lidas = arqs = 0
    for uf, aa in tarefas:
        r = json.load(open(os.path.join(TAREFAS, f"{uf}{aa}.json"), encoding="utf-8")); lidas += r["lidas"]; arqs += r["arquivos"]
        for k, v in r["acc"].items():
            total[k].update(v); uf_de[k.split("|")[0]] = uf
    print(f"total: {arqs} arquivos, {lidas:,} AIH lidas", flush=True)
    for per in PERIODOS:
        E = {}
        for k, v in total.items():
            cnes, p = k.split("|")
            if p == per:
                d = dict(v); d["uf"] = uf_de[cnes]; E[cnes] = d
        json.dump({"periodo": per, "estabelecimentos": E}, open(os.path.join(comum.BASE, f"sih_todos_estab_{per}.json"), "w", encoding="utf-8"), ensure_ascii=False)
        print(f"{per}: {len(E):,} estabelecimentos | internações obstétricas {sum(e.get('obst', 0) for e in E.values()):,} | "
              f"neonatais {sum(e.get('neo', 0) for e in E.values()):,}", flush=True)
    print("FIM")
