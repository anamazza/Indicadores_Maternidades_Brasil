# -*- coding: utf-8 -*-
"""Passo 14 - Planilha: maternidades privadas sem fins lucrativos que prestam serviços ao SUS, quantas são e quantos
nascimentos ocorrem nelas (pedido da coordenação de 01/12/2026, por causa de um financiamento para esses serviços).

Critérios (os mesmos da classificação em públicos, mistos e privados, regra de 13/09/2026):
- privado sem fins lucrativos: natureza jurídica do grupo 3 (entidades sem fins lucrativos) no CNES;
- presta serviços ao SUS: pelo menos um leito obstétrico SUS (códigos 10 e 43) em algum mês do período.
Como segunda informação, as internações por parto pagas pelo SUS no SIH (motivo Parto, regra do painel de Internação).

Lê base/tipo_por_estabelecimento.json (passo 03), base/cnes_leitos_por_ano.json (02), base/sih_todos_estab_<período>.json
(11) e os cadastros com o nome dos estabelecimentos. Uso: py -3.12 14_privadas_sem_fins_lucrativos.py
Saída: saida/Maternidades_privadas_sem_fins_lucrativos_SUS.xlsx (fora do repositório: traz a lista dos estabelecimentos)
"""
import csv, io, json, os, sys, zipfile
from datetime import date
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import comum
from comum import MIS, PRIV, REGIOES, rotulo
comum.utf8()
B = lambda n: os.path.join(comum.BASE, n)
PER = ["2023", "2024", "2025", "2026S1"]; ANO_LISTA = "2025"
TIPO = json.load(open(B("tipo_por_estabelecimento.json"), encoding="utf-8"))
LT = json.load(open(B("cnes_leitos_por_ano.json"), encoding="utf-8"))
PARTOS = json.load(open(B("sih_partos_sus.json"), encoding="utf-8"))            # passo 14a: AIH de parto pela data de internação e pela competência
ANEXO = json.load(open(B("portaria_12515_anexo.json"), encoding="utf-8"))       # passo 15
PERFIL = json.load(open(B("perfil_portaria_12515.json"), encoding="utf-8"))["unidades"]   # passo 16
FORA = json.load(open(B("portaria_12515_fora_do_anexo.json"), encoding="utf-8")) if os.path.exists(B("portaria_12515_fora_do_anexo.json")) else []
NO_ANEXO = {}
for _r in ANEXO: NO_ANEXO[_r["cnes"]] = NO_ANEXO.get(_r["cnes"], 0) + _r["partos"]
CAD = json.load(open(B("cnes_cadastro_2025.json"), encoding="utf-8")); API = json.load(open(B("cnes_cadastro_api_todos.json"), encoding="utf-8"))
_z = zipfile.ZipFile(comum.BASE_TERRITORIAL)
MUN = {r["CO_MUNICIP"]: r["DS_NOME"].strip() for r in csv.DictReader(io.StringIO(_z.read("tb_municip.csv").decode("latin-1")), delimiter=";")}
MUN.update({u["ibge"]: u["municipio"] for u in PERFIL.values()})            # nome com acentuação (IBGE), quando o município está no perfil
NATUREZA = {"3069": "Fundação privada", "3999": "Associação privada", "3077": "Serviço social autônomo", "3301": "Organização social (OS)",
            "3220": "Organização religiosa", "3131": "Entidade sindical", "3085": "Condomínio edilício"}
nat_txt = lambda c: NATUREZA.get(c, "Outra entidade sem fins lucrativos")
UFS_DA_REGIAO = {r: sorted((v[1], v[0]) for k, v in comum.UF.items() if comum.REGIAO[k[0]] == r) for r in REGIOES}
FAIXAS = ["Menos de 100", "100 a 499", "500 a 999", "1000 a 1999", "2000 ou mais"]

# uma linha por estabelecimento e período, só os privados (mistos e privados da regra), com a natureza jurídica
E = {p: [] for p in PER}
for p in PER:
    for c, t in TIPO[p].items():
        if t["tipo"] not in (MIS, PRIV): continue
        nj = t["natjur"]
        # grupo: "sfl" = sem fins lucrativos (3xxx), "emp" = entidade empresarial (2xxx), "out" = natureza só na tabela antiga do
        # CNES (dois dígitos, estabelecimento que saiu do cadastro) ou pessoa física (4xxx): não dá para dizer se é sem fins lucrativos
        grupo = "sfl" if len(nj) == 4 and nj[0] == "3" else "emp" if len(nj) == 4 and nj[0] == "2" else "out"
        assert grupo != "out" or t["tipo"] == PRIV, (p, c, nj)   # nenhum desses tem leito obstétrico SUS
        E[p].append({"cnes": c, "sfl": grupo == "sfl", "emp": grupo == "emp", "natjur": nj, "sus": t["tipo"] == MIS, "uf": t["uf"], "mun": t["municipio"], "nv": t["nv"],
                     "faixa": t["faixa"], "partos": PARTOS[p].get(c, 0), "leitos": LT[p].get(c, {}).get("obstSusAno", 0)})

def conta(p, f):
    """(estabelecimentos, nascidos vivos, internações por parto pagas pelo SUS)"""
    s = [e for e in E[p] if f(e)]
    return len(s), sum(e["nv"] for e in s), sum(e["partos"] for e in s)

VERDE, INDIGO, CLARO, CINZA = "279261", "0A213D", "EAF5EE", "F4F7F5"
fina = Side(style="thin", color="C9D9CF"); BORDA = Border(left=fina, right=fina, top=fina, bottom=fina)
COLS = ("Estabelecimentos (nº)", "Nascidos vivos (nº)", "Internações por parto pagas pelo SUS (nº)")
FONTE = ("Fonte: SINASC (nascidos vivos por estabelecimento de ocorrência, todos os pagadores), CNES (natureza jurídica e leitos) e SIH/SUS "
         f"(internações por parto pagas pelo SUS). 2024 a 2026: dados preliminares; 2026: janeiro a junho. Tabulação de {date.today().strftime('%d/%m/%Y')}.")

def titulo(ws, txt, sub):
    ws["A1"] = txt; ws["A1"].font = Font(bold=True, size=13, color=INDIGO)
    ws["A2"] = sub; ws["A2"].font = Font(size=10, color="4E6A5C")
    ws["A3"] = FONTE; ws["A3"].font = Font(size=9, italic=True, color="4E6A5C")
    return 5

def cabecalho(ws, lin, primeira, pers):
    ws.cell(lin, 1, primeira); ws.merge_cells(start_row=lin, start_column=1, end_row=lin + 1, end_column=1)
    for j, p in enumerate(pers):
        col = 2 + 3 * j
        ws.cell(lin, col, rotulo(p)); ws.merge_cells(start_row=lin, start_column=col, end_row=lin, end_column=col + 2)
        for k, h in enumerate(COLS): ws.cell(lin + 1, col + k, h)
    for r in (lin, lin + 1):
        for col in range(1, 2 + 3 * len(pers)):
            c = ws.cell(r, col); c.font = Font(bold=True, color="FFFFFF", size=9 if r > lin else 11)
            c.fill = PatternFill("solid", fgColor=VERDE if r == lin else "1E7550")
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); c.border = BORDA
    ws.row_dimensions[lin + 1].height = 42
    ws.column_dimensions["A"].width = 62
    for col in range(2, 2 + 3 * len(pers)): ws.column_dimensions[get_column_letter(col)].width = 15
    return lin + 2

def linha(ws, lin, rot, f, nivel, pers):
    """nivel 0 = total, 1 = subtotal, 2 = detalhe"""
    fundo = PatternFill("solid", fgColor=CLARO) if nivel == 0 else PatternFill("solid", fgColor=CINZA) if nivel == 1 else None
    c = ws.cell(lin, 1, rot); c.border = BORDA; c.alignment = Alignment(indent=2 if nivel == 2 else 0, wrap_text=True, vertical="center")
    c.font = Font(bold=nivel < 2, color=INDIGO if nivel < 2 else "000000")
    if fundo: c.fill = fundo
    for j, p in enumerate(pers):
        for k, v in enumerate(conta(p, f)):
            x = ws.cell(lin, 2 + 3 * j + k, v); x.number_format = "#,##0"; x.border = BORDA; x.alignment = Alignment(horizontal="right", vertical="center")
            x.font = Font(bold=nivel < 2, color=INDIGO if nivel < 2 else "000000")
            if fundo: x.fill = fundo
    return lin + 1

SFL_SUS = lambda e: e["sfl"] and e["sus"]
wb = Workbook()

# ---------------- 1. Resumo ----------------
ws = wb.active; ws.title = "Resumo Brasil"
lin = titulo(ws, "Maternidades privadas sem fins lucrativos que prestam serviços ao SUS, Brasil",
             "Estabelecimentos com nascidos vivos no período. Presta serviços ao SUS: pelo menos um leito obstétrico SUS cadastrado no CNES em algum mês do período.")
lin = cabecalho(ws, lin, "Estabelecimentos privados com nascidos vivos", PER)
lin = linha(ws, lin, "Privados sem fins lucrativos com leito obstétrico SUS", SFL_SUS, 0, PER)
for cod in ("3999", "3069", "3077", "3301"):
    lin = linha(ws, lin, nat_txt(cod), lambda e, cod=cod: SFL_SUS(e) and e["natjur"] == cod, 2, PER)
lin = linha(ws, lin, "Outra entidade sem fins lucrativos", lambda e: SFL_SUS(e) and e["natjur"] not in ("3999", "3069", "3077", "3301"), 2, PER)
lin = linha(ws, lin, "Com internação por parto paga pelo SUS no período", lambda e: SFL_SUS(e) and e["partos"] > 0, 2, PER)
lin = linha(ws, lin, "Privados sem fins lucrativos sem leito obstétrico SUS", lambda e: e["sfl"] and not e["sus"], 1, PER)
lin = linha(ws, lin, "Total de privados sem fins lucrativos", lambda e: e["sfl"], 1, PER)
lin += 1
lin = cabecalho(ws, lin, "Para comparação: privados com fins lucrativos (entidades empresariais)", PER)
lin = linha(ws, lin, "Entidades empresariais com leito obstétrico SUS", lambda e: e["emp"] and e["sus"], 2, PER)
lin = linha(ws, lin, "Entidades empresariais sem leito obstétrico SUS", lambda e: e["emp"] and not e["sus"], 2, PER)
lin = linha(ws, lin, "Total de entidades empresariais", lambda e: e["emp"], 1, PER)
lin = linha(ws, lin, "Natureza jurídica só na tabela antiga do CNES ou pessoa física, sem leito obstétrico SUS", lambda e: not e["sfl"] and not e["emp"], 1, PER)
ws.freeze_panes = "B5"

# ---------------- 2. Por região e UF ----------------
ws = wb.create_sheet("Por região e UF")
lin = titulo(ws, "Privados sem fins lucrativos com leito obstétrico SUS, por região e UF",
             "Região e UF do município onde ocorreram os nascimentos do estabelecimento.")
lin = cabecalho(ws, lin, "Região e UF", PER); ws.column_dimensions["A"].width = 30
lin = linha(ws, lin, "Brasil", SFL_SUS, 0, PER)
for r in REGIOES:
    ufs = [s for _, s in UFS_DA_REGIAO[r]]
    lin = linha(ws, lin, r, lambda e, ufs=ufs: SFL_SUS(e) and e["uf"] in ufs, 1, PER)
    for nome, s in UFS_DA_REGIAO[r]:
        lin = linha(ws, lin, nome, lambda e, s=s: SFL_SUS(e) and e["uf"] == s, 2, PER)
ws.freeze_panes = "B7"

# ---------------- 3. Por volume ----------------
ws = wb.create_sheet("Por volume de nascimentos")
lin = titulo(ws, "Privados sem fins lucrativos com leito obstétrico SUS, por volume de nascimentos",
             "Volume: nascidos vivos do estabelecimento no ano; em 2026, o número de janeiro a junho multiplicado por dois.")
lin = cabecalho(ws, lin, "Nascidos vivos do estabelecimento no ano", PER); ws.column_dimensions["A"].width = 40
lin = linha(ws, lin, "Todos", SFL_SUS, 0, PER)
for fx in FAIXAS:
    lin = linha(ws, lin, fx, lambda e, fx=fx: SFL_SUS(e) and e["faixa"] == fx, 2, PER)

# ---------------- 4. Lista dos estabelecimentos ----------------
ws = wb.create_sheet(f"Lista {ANO_LISTA}")
ws["A1"] = f"Estabelecimentos privados sem fins lucrativos com nascidos vivos em {ANO_LISTA}"; ws["A1"].font = Font(bold=True, size=13, color=INDIGO)
ws["A2"] = FONTE; ws["A2"].font = Font(size=9, italic=True, color="4E6A5C")
cab = ["UF", "Município", "CNES", "Estabelecimento", "Natureza jurídica (código)", "Natureza jurídica", "Leito obstétrico SUS",
       "Leitos obstétricos SUS (maior número no ano)", f"Nascidos vivos em {ANO_LISTA}", f"Internações por parto pagas pelo SUS em {ANO_LISTA}",
       "No Anexo da Portaria nº 12.515/2026", "Partos no Anexo"]
for j, h in enumerate(cab, 1):
    c = ws.cell(4, j, h); c.font = Font(bold=True, color="FFFFFF", size=10); c.fill = PatternFill("solid", fgColor=VERDE)
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); c.border = BORDA
ws.row_dimensions[4].height = 44
nome = lambda c: (CAD.get(c, {}).get("nome") or API.get(c, {}).get("nome") or CAD.get(c, {}).get("razao") or "").strip()
cod_uf = {v[0]: k for k, v in comum.UF.items()}
lista = sorted((e for e in E[ANO_LISTA] if e["sfl"]), key=lambda e: (not e["sus"], cod_uf[e["uf"]], MUN.get(e["mun"], ""), -e["nv"]))
for i, e in enumerate(lista, 5):
    vals = [e["uf"], MUN.get(e["mun"], e["mun"]), e["cnes"], nome(e["cnes"]), e["natjur"], nat_txt(e["natjur"]), "Sim" if e["sus"] else "Não",
            e["leitos"], e["nv"], e["partos"], "Sim" if e["cnes"] in NO_ANEXO else "Não", NO_ANEXO.get(e["cnes"])]
    for j, v in enumerate(vals, 1):
        c = ws.cell(i, j, v); c.border = BORDA
        if j >= 8 and j != 11: c.number_format = "#,##0"; c.alignment = Alignment(horizontal="right")
for j, w in enumerate([6, 28, 10, 52, 12, 30, 12, 16, 14, 18, 14, 12], 1): ws.column_dimensions[get_column_letter(j)].width = w
ws.freeze_panes = "A5"; ws.auto_filter.ref = f"A4:{get_column_letter(len(cab))}{4 + len(lista)}"

# ---------------- 4a. Portaria GM/MS nº 12.515/2026 ----------------
ws = wb.create_sheet("Portaria 12.515", 0)
ws["A1"] = "Maternidades do Anexo da Portaria GM/MS nº 12.515, de 19/11/2026 (DOU de 23/11/2026)"; ws["A1"].font = Font(bold=True, size=13, color=INDIGO)
ws["A2"] = ("Elegíveis pela Portaria: natureza jurídica do grupo Entidades sem Fins Lucrativos no CNES e produção de partos no SIH/SUS de 1º de janeiro a 31 de dezembro de 2025. "
            "Nascidos vivos: SINASC de 2025, dados preliminares, todos os nascimentos do estabelecimento."); ws["A2"].font = Font(size=10, color="4E6A5C")
cabp = ["Região e UF", "Estabelecimentos", "Partos no SUS em 2025 (Anexo)", "Valor (Anexo), R$", "Nascidos vivos em 2025 (SINASC)", "Com leito obstétrico SUS no CNES em 2025"]
for j, h in enumerate(cabp, 1):
    c = ws.cell(4, j, h); c.font = Font(bold=True, color="FFFFFF", size=10); c.fill = PatternFill("solid", fgColor=VERDE)
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); c.border = BORDA
ws.row_dimensions[4].height = 44
REG_DA_UF = {v[0]: comum.REGIAO[k[0]] for k, v in comum.UF.items()}; NOME_DA_UF = {v[0]: v[1] for v in comum.UF.values()}
def linha_p(lin, rot, us, nivel):
    vals = [rot, len(us), sum(u["partosPortaria"] for u in us), float(round(sum(u["valor"] for u in us), 2)), sum(u["nv2025"] for u in us),
            sum(1 for u in us if u["tipoRegra"] == MIS)]
    fundo = PatternFill("solid", fgColor=CLARO) if nivel == 0 else PatternFill("solid", fgColor=CINZA) if nivel == 1 else None
    for j, v in enumerate(vals, 1):
        c = ws.cell(lin, j, v); c.border = BORDA; c.font = Font(bold=nivel < 2, color=INDIGO if nivel < 2 else "000000")
        if j == 1: c.alignment = Alignment(indent=2 if nivel == 2 else 0)
        else: c.number_format = "#,##0.00" if j == 4 else "#,##0"; c.alignment = Alignment(horizontal="right")
        if fundo: c.fill = fundo
    return lin + 1
TODOS_P = list(PERFIL.values())
lin = linha_p(5, "Brasil", TODOS_P, 0)
for r in REGIOES:
    us = [u for u in TODOS_P if REG_DA_UF[u["uf"]] == r]
    if not us: continue
    lin = linha_p(lin, r, us, 1)
    for uf in sorted({u["uf"] for u in us}, key=lambda x: NOME_DA_UF[x]): lin = linha_p(lin, NOME_DA_UF[uf], [u for u in us if u["uf"] == uf], 2)
for j, w in enumerate([30, 16, 16, 20, 16, 18], 1): ws.column_dimensions[get_column_letter(j)].width = w
ws.freeze_panes = "B5"
lin += 1
sfl25 = [e for e in E["2025"] if e["sfl"]]
notas = [
    f"Os 893 estabelecimentos do Anexo estão em 895 linhas (dois têm gestão dupla da produção). Nesta planilha, {sum(1 for u in TODOS_P if u['tipoRegra'] == MIS)} deles têm leito obstétrico SUS no CNES em 2025, "
    f"{sum(1 for u in TODOS_P if u['tipoRegra'] == PRIV)} não têm e {sum(1 for u in TODOS_P if not u['nv2025'])} não têm nascido vivo no SINASC de 2025 com o mesmo código CNES.",
    "A quantidade de partos do Anexo é o número de AIH com procedimento principal de parto processadas nas competências de janeiro a dezembro de 2025. A leitura dos arquivos do SIH/SUS "
    "reproduz a quantidade dos 893 estabelecimentos, uma a uma.",
    f"Critério desta planilha (aba Resumo Brasil): privados sem fins lucrativos com nascidos vivos e leito obstétrico SUS em 2025: {sum(1 for e in sfl25 if e['sus'])} estabelecimentos, "
    f"dos quais {sum(1 for e in sfl25 if e['sus'] and e['cnes'] in NO_ANEXO)} estão no Anexo. Os demais não tiveram AIH de parto nas competências de 2025 ou não entraram na lista do Ministério.",
    f"Aba Fora do Anexo: {len(FORA)} estabelecimentos com natureza jurídica do grupo sem fins lucrativos no CNES de setembro de 2026 e AIH de parto nas competências de 2025 que não estão no Anexo "
    f"({sum(f['partos'] for f in FORA):,} partos).".replace(",", ".") + f" Destes, {sum(1 for f in FORA if LT['2025'].get(f['cnes'], {}).get('natjur', '3')[:1] != '3')} tinham outra natureza jurídica nos arquivos de leitos de 2025; para os demais, os arquivos não mostram o motivo.",
]
for i, tx in enumerate(notas):
    c = ws.cell(lin + i, 1, tx); c.alignment = Alignment(wrap_text=True, vertical="top"); c.font = Font(size=10)
    ws.merge_cells(start_row=lin + i, start_column=1, end_row=lin + i, end_column=6); ws.row_dimensions[lin + i].height = 44

# ---------------- 4b. Fora do Anexo ----------------
ws = wb.create_sheet("Fora do Anexo", 1)
ws["A1"] = "Natureza jurídica do grupo sem fins lucrativos no CNES e AIH de parto nas competências de 2025, fora do Anexo da Portaria nº 12.515/2026"; ws["A1"].font = Font(bold=True, size=13, color=INDIGO)
ws["A2"] = "Natureza jurídica: cadastro do CNES de setembro de 2026 e arquivos de leitos de 2025. Partos: AIH com procedimento principal de parto das competências de janeiro a dezembro de 2025."
ws["A2"].font = Font(size=10, color="4E6A5C")
cabf = ["UF", "Município", "CNES", "Estabelecimento", "Natureza jurídica no CNES de 09/2026", "Natureza jurídica nos leitos de 2025", "AIH de parto nas competências de 2025", "Nascidos vivos em 2025 (SINASC)"]
for j, h in enumerate(cabf, 1):
    c = ws.cell(4, j, h); c.font = Font(bold=True, color="FFFFFF", size=10); c.fill = PatternFill("solid", fgColor=VERDE)
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); c.border = BORDA
ws.row_dimensions[4].height = 44
for i, f in enumerate(sorted(FORA, key=lambda f: -f["partos"]), 5):
    nj25 = LT["2025"].get(f["cnes"], {}).get("natjur", "")
    for j, v in enumerate([f["uf"], MUN.get(f["mun"], f["mun"]), f["cnes"], f["nome"], f["natjur"] + " " + nat_txt(f["natjur"]), nj25, f["partos"], f["nv"]], 1):
        c = ws.cell(i, j, v); c.border = BORDA
        if j >= 7: c.number_format = "#,##0"; c.alignment = Alignment(horizontal="right")
for j, w in enumerate([6, 26, 10, 52, 30, 16, 16, 16], 1): ws.column_dimensions[get_column_letter(j)].width = w
ws.freeze_panes = "A5"

# ---------------- 5. Como foi feito ----------------
ws = wb.create_sheet("Como foi feito"); ws.column_dimensions["A"].width = 150
txt = [
    "Como foi feito",
    "1. Universo: estabelecimentos com nascidos vivos no período, pelo SINASC (campo CODESTAB). Os nascidos vivos são todos os do estabelecimento, pagos ou não pelo SUS; o SINASC não informa quem pagou o parto.",
    "2. Privado sem fins lucrativos: natureza jurídica do grupo 3 (entidades sem fins lucrativos) no CNES: associação privada (3999), fundação privada (3069), serviço social autônomo (3077), organização social (3301) e outras do grupo. Entidade empresarial: grupo 2, exceto empresa pública (2011), que é contada como pública.",
    "3. Presta serviços ao SUS: pelo menos um leito obstétrico SUS (códigos 10 e 43) cadastrado no CNES em algum mês do período. É a mesma regra dos estabelecimentos mistos da classificação em públicos, mistos e privados (coordenação, 13/09/2026).",
    "4. Internações por parto pagas pelo SUS: AIH do SIH/SUS cujo procedimento principal é parto (parto normal, parto normal em gestação de alto risco, parto normal em centro de parto normal, parto cesariano, parto cesariano em gestação de alto risco e parto cesariano com laqueadura tubária), contadas no ano da data de internação. O Anexo da Portaria nº 12.515/2026 conta as mesmas AIH pelas competências de janeiro a dezembro de 2025; por isso o número de cada estabelecimento pode diferir um pouco do desta planilha.",
    "5. A natureza jurídica e os leitos vêm dos arquivos de leitos do CNES de cada ano. Estabelecimento sem leitos cadastrados no ano usa a natureza jurídica do ano mais próximo; se não aparece em nenhum ano, a do cadastro atual do CNES. Um estabelecimento (Hospital São José de Carlópolis, PR) não está nos arquivos de leitos de 2025 e 2026; os leitos obstétricos SUS dele vieram da consulta ao cadastro do CNES feita em setembro de 2026.",
    "5a. Em alguns estabelecimentos as internações por parto pagas pelo SUS superam os nascidos vivos: o SIH e o SINASC nem sempre registram o mesmo código CNES para o mesmo serviço.",
    "6. Alguns estabelecimentos privados sem leito obstétrico SUS saíram do cadastro do CNES e só têm a natureza registrada na tabela antiga (códigos de dois dígitos), ou são de pessoa física. Não é possível dizer por esses códigos se são sem fins lucrativos; ficam em linha própria na aba Resumo Brasil e fora das demais abas.",
    "7. O critério do financiamento pode ser outro (por exemplo, certificação de entidade beneficente ou contrato com o gestor do SUS). Esta tabulação usa só a natureza jurídica e os leitos do CNES e a produção do SIH.",
    f"8. A aba Lista {ANO_LISTA} traz todos os privados sem fins lucrativos com nascidos vivos em {ANO_LISTA}, com e sem leito obstétrico SUS, para conferência.",
]
for i, t in enumerate(txt, 1):
    c = ws.cell(i, 1, t); c.alignment = Alignment(wrap_text=True, vertical="top"); c.font = Font(bold=i == 1, size=12 if i == 1 else 10, color=INDIGO if i == 1 else "000000")

os.makedirs(comum.SAIDA, exist_ok=True)
dst = os.path.join(comum.SAIDA, "Maternidades_privadas_sem_fins_lucrativos_SUS.xlsx")
wb.save(dst)
print("gravado", dst)
for p in PER:
    print(f"{rotulo(p)}: sem fins lucrativos com leito obstétrico SUS {conta(p, SFL_SUS)} | com parto SUS no SIH {conta(p, lambda e: SFL_SUS(e) and e['partos'] > 0)} | "
          f"sem leito obstétrico SUS {conta(p, lambda e: e['sfl'] and not e['sus'])} | empresariais com leito {conta(p, lambda e: e['emp'] and e['sus'])} "
          f"| empresariais sem leito {conta(p, lambda e: e['emp'] and not e['sus'])} | tabela antiga ou pessoa física {conta(p, lambda e: not e['sfl'] and not e['emp'])}")
print("naturezas do grupo 3 em 2025:", sorted({e["natjur"] for e in E["2025"] if e["sfl"]}), "| lista:", len(lista), "| sem nome:", sum(1 for e in lista if not nome(e["cnes"])))
por_reg = {r: conta("2025", lambda e, r=r: SFL_SUS(e) and comum.REGIAO[cod_uf[e["uf"]][0]] == r) for r in REGIOES}
print("2025 por região:", por_reg)
