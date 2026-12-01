# -*- coding: utf-8 -*-
"""Passo 01 - Nascidos vivos de TODOS os estabelecimentos do Brasil, por período (01/12/2026, pedido da coordenação:
indicadores de todas as maternidades, com separação entre públicas, mistas e privadas, por Brasil, região e UF).

Lê o microdado do SINASC (SINASC_AAAA_csv.zip, OpenDataSUS) uma vez por período e guarda, para CADA estabelecimento
(CODESTAB), as mesmas distribuições que o painel de Nascimentos usa para as unidades acompanhadas (passo 2 do projeto
Extracao_SINASC, 2_tabelas_unidades.py): consultas de pré-natal, trimestre de início, peso, idade gestacional, via de
parto, assistência ao parto vaginal, Apgar no 5º minuto e grupos de Robson. As regras são as daquele passo, copiadas
sem alteração, para que o número de uma unidade aqui seja igual ao do painel (conferência no passo 04).

Nascimentos sem código de estabelecimento (domicílio, via pública, outros) ficam na chave "(sem estabelecimento)".

Uso:  py -3.12 01_nv_todos_estabelecimentos.py 2025
      py -3.12 01_nv_todos_estabelecimentos.py 2026S1     # nascidos de janeiro a junho de 2026 (DTNASC)
      py -3.12 01_nv_todos_estabelecimentos.py todos      # todos os períodos que têm o arquivo do SINASC em disco
Saída: base/nv_todos_estab_<período>.json
"""
import collections, csv, io, json, os, re, sys, time, zipfile
import comum
comum.utf8()

# ---- regras de 2_tabelas_unidades.py (Extracao_SINASC), sem alteração
PRENATAL = {"1": "Nenhuma", "2": "1-3 consultas", "3": "4-6 consultas", "4": "7 e + consultas"}
GEST = {"1": "Menos 22", "2": "22 a 27", "3": "28 a 31", "4": "32 a 36", "5": "37 a 41", "6": "42 e +"}
VIA = {"1": "Parto Vaginal", "2": "Cesarea"}
ASSIST = {"1": "Medico", "2": "Enferm/Obstetriz", "3": "Parteira", "4": "Outros"}

def faixa_peso(p):
    if not p.isdigit(): return None
    v = int(p)
    if v <= 0: return None
    if v < 1000: return "0g a 999g"
    if v < 1500: return "1000g a 1499g"
    if v < 2500: return "1500g a 2499g"
    if v < 3000: return "2500g a 2999g"
    if v < 4000: return "3000g a 3999g"
    return "4000g e mais"

def trimestre(mes):
    if not mes.isdigit(): return "Ignorado"
    v = int(mes)
    if 1 <= v <= 3: return "Primeiro Trimestre"
    if 4 <= v <= 6: return "Segundo Trimestre"
    if 7 <= v <= 12: return "Terceiro Trimestre"
    return "Ignorado"

def apgar_faixa(a):
    if not a.isdigit(): return "N Inf"
    v = int(a)
    if v == 99: return "Ign"
    if v <= 3: return "0 a 3"
    if v <= 6: return "4 a 6"
    return "7 a 10"

def novo():
    return {"total": 0, "p1500": 0, "mun_ocorrencia": collections.Counter(),
            "prenatal": collections.Counter(), "trimestre": collections.Counter(),
            "peso": collections.Counter(), "gestacao": collections.Counter(),
            "via": collections.Counter(), "assistencia": collections.Counter(),
            "apgar": collections.Counter(), "robson": collections.Counter(),
            "robson_ces": collections.Counter()}


def arquivo(per):
    return os.path.join(comum.SINASC_ZIPS, f"SINASC_{per[:4]}_csv.zip")


def periodo(per):
    m = re.fullmatch(r"(\d{4})(S[12])?", per)
    if not m: sys.exit(f"período inválido: {per}")
    meses = {None: None, "S1": set(range(1, 7)), "S2": set(range(7, 13))}[m.group(2)]
    arq = arquivo(per)
    U = collections.defaultdict(novo)
    total = fora = sem_data = 0
    t0 = time.time()
    zf = zipfile.ZipFile(arq)
    membro = next(n for n in zf.namelist() if n.lower().endswith(".csv"))
    with zf.open(membro) as raw:
        rd = csv.reader(io.TextIOWrapper(raw, encoding="latin-1", newline=""), delimiter=";")
        idx = {c.strip('"').upper(): i for i, c in enumerate(next(rd))}
        falta = [c for c in ("CODESTAB", "CODMUNNASC", "PESO", "CONSULTAS", "MESPRENAT", "GESTACAO", "PARTO", "TPNASCASSI",
                             "APGAR5", "IDANOMAL", "TPROBSON", "DTNASC") if c not in idx]
        if falta: sys.exit(f"ERRO: {per}: colunas ausentes no arquivo do SINASC: {falta}")
        g = lambda row, c: row[idx[c]].strip().strip('"')
        for row in rd:
            if meses is not None:
                dt = g(row, "DTNASC")
                if len(dt) != 8 or not dt.isdigit():
                    sem_data += 1; continue
                if int(dt[2:4]) not in meses:
                    fora += 1; continue
            total += 1
            est = g(row, "CODESTAB")
            u = U[est.zfill(7) if est else comum.SEM]
            u["total"] += 1
            u["mun_ocorrencia"][g(row, "CODMUNNASC")[:6]] += 1
            peso = g(row, "PESO")
            if peso.isdigit() and 0 < int(peso) < 1500: u["p1500"] += 1
            cons = g(row, "CONSULTAS")
            u["prenatal"][PRENATAL.get(cons, "Ignorado")] += 1
            if cons != "1":                              # exclui quem não fez nenhuma consulta
                u["trimestre"][trimestre(g(row, "MESPRENAT"))] += 1
            fp = faixa_peso(peso)
            if fp: u["peso"][fp] += 1
            u["gestacao"][GEST.get(g(row, "GESTACAO"), "N Inf")] += 1
            parto = g(row, "PARTO")
            u["via"][VIA.get(parto, "Ignorado")] += 1
            if parto == "1":
                u["assistencia"][ASSIST.get(g(row, "TPNASCASSI"), "Ignorado")] += 1
            if peso.isdigit() and int(peso) >= 2500 and g(row, "IDANOMAL") != "1":
                u["apgar"][apgar_faixa(g(row, "APGAR5"))] += 1
            rb = g(row, "TPROBSON")
            grupo = "Grupo %d" % int(rb) if rb.isdigit() and 1 <= int(rb) <= 10 else "Nao classificados"
            u["robson"][grupo] += 1
            if parto == "2": u["robson_ces"][grupo] += 1
            if total % 500_000 == 0:
                print(f"  {per}: {total:,} linhas ({time.time() - t0:.0f}s)", flush=True)
    saida = {}
    for c, u in U.items():
        d = {k: (dict(v) if isinstance(v, collections.Counter) else v) for k, v in u.items() if k != "mun_ocorrencia"}
        d["municipio"] = u["mun_ocorrencia"].most_common(1)[0][0]
        saida[c] = d
    dst = os.path.join(comum.BASE, f"nv_todos_estab_{per}.json")
    json.dump({"periodo": per, "arquivo": os.path.basename(arq), "membro": membro, "total": total,
               "foraDoPeriodo": fora, "semData": sem_data, "estabelecimentos": saida},
              open(dst, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"{per}: {total:,} nascidos vivos, {len(saida) - (comum.SEM in saida):,} estabelecimentos, "
          f"{saida.get(comum.SEM, {}).get('total', 0):,} sem estabelecimento ({time.time() - t0:.0f}s) -> {dst}", flush=True)


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "todos"
    if arg == "todos":
        for p in comum.TODOS_PERIODOS:
            if os.path.exists(arquivo(p)): periodo(p)
            else: print(f"{p}: arquivo do SINASC não está em disco ({os.path.basename(arquivo(p))}); período pulado")
    else:
        periodo(arg)
