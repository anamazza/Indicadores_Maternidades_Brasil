# -*- coding: utf-8 -*-
"""Passo 05 - Planilha: percentual de nascidos vivos com menos de 37 semanas de idade gestacional sobre o total de
nascidos vivos, por tipo de estabelecimento (públicos, mistos e privados, em tabelas separadas), por região e UF, com
os números absolutos e o percentual (pedido da coordenação de 01/12/2026). Traz também a tabela por volume de
nascimentos do estabelecimento e o resumo do Brasil.

Lê base/nv_brasil_por_tipo.json (passo 03). Uso: py -3.12 05_planilha_prematuridade.py
Saída: saida/Nascidos_vivos_menos_de_37_semanas_por_tipo_de_estabelecimento.xlsx
"""
import json, os, sys
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import comum
from comum import PUB, MIS, PRIV, NAOID, FORA, REGIOES, rotulo
comum.utf8()

B = json.load(open(os.path.join(comum.BASE, "nv_brasil_por_tipo.json"), encoding="utf-8"))
PER = B["periodos"]
PREM = ["Menos 22", "22 a 27", "28 a 31", "32 a 36"]
UFS_DA_REGIAO = {r: sorted((v[1], v[0]) for k, v in comum.UF.items() if comum.REGIAO[k[0]] == r) for r in REGIOES}
VERDE, INDIGO, CLARO, CINZA = "279261", "0A213D", "EAF5EE", "F4F7F5"
fina = Side(style="thin", color="C9D9CF"); BORDA = Border(left=fina, right=fina, top=fina, bottom=fina)
PERIODO_TXT = f"{rotulo(PER[0])} a {rotulo(PER[-2])} e {rotulo(PER[-1]).replace('sem.', 'semestre de')}" if PER[-1].endswith("S1") else f"{PER[0]} a {PER[-1]}"
FONTE = ("Fonte: SINASC (microdados), nascimentos por estabelecimento de ocorrência; CNES (leitos e natureza jurídica). "
         "2026: nascidos de janeiro a junho, dados preliminares. Tabulação de 01/12/2026.")

def conta(per, ufs=None, tipos=None, faixas=None):
    """(nascidos <37 semanas, total de nascidos vivos, idade gestacional não informada, estabelecimentos)"""
    n = tot = ign = est = 0
    for k, v in B["agregado"][per].items():
        u, t, f = k.split("|")
        if ufs is not None and u not in ufs: continue
        if tipos is not None and t not in tipos: continue
        if faixas is not None and f not in faixas: continue
        g = v["gestacao"]
        n += sum(g.get(x, 0) for x in PREM); tot += v["total"]; ign += g.get("N Inf", 0); est += v["estab"]
    return n, tot, ign, est

def cabecalho(ws, lin, primeira):
    c = ws.cell(lin, 1, primeira); ws.merge_cells(start_row=lin, start_column=1, end_row=lin + 1, end_column=1)
    for j, p in enumerate(PER):
        col = 2 + 3 * j
        ws.cell(lin, col, rotulo(p)); ws.merge_cells(start_row=lin, start_column=col, end_row=lin, end_column=col + 2)
        for k, h in enumerate(("Menos de 37 semanas (nº)", "Nascidos vivos (nº)", "%")):
            ws.cell(lin + 1, col + k, h)
    for r in (lin, lin + 1):
        for col in range(1, 2 + 3 * len(PER)):
            c = ws.cell(r, col); c.font = Font(bold=True, color="FFFFFF", size=9 if r > lin else 11)
            c.fill = PatternFill("solid", fgColor=VERDE if r == lin else "1E7550")
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); c.border = BORDA
    ws.row_dimensions[lin + 1].height = 30
    return lin + 2

def linha(ws, lin, rot, sel, nivel):
    """nivel 0 = Brasil ou total, 1 = região, 2 = UF ou categoria"""
    c = ws.cell(lin, 1, rot); c.border = BORDA
    c.alignment = Alignment(indent=1 if nivel == 2 else 0)
    fonte = Font(bold=nivel < 2, color=INDIGO if nivel < 2 else "000000")
    fundo = PatternFill("solid", fgColor=CLARO) if nivel == 0 else PatternFill("solid", fgColor=CINZA) if nivel == 1 else None
    c.font = fonte
    if fundo: c.fill = fundo
    for j, p in enumerate(PER):
        n, tot, _, _ = conta(p, **sel)
        for k, (v, fmt) in enumerate(((n, "#,##0"), (tot, "#,##0"), (None if not tot else 100 * n / tot, "0.0"))):
            x = ws.cell(lin, 2 + 3 * j + k, v); x.number_format = fmt; x.border = BORDA; x.alignment = Alignment(horizontal="right")
            x.font = Font(bold=(nivel < 2) or k == 2, color=INDIGO if nivel < 2 else "000000")
            if fundo: x.fill = fundo
    return lin + 1

def larguras(ws, primeira=34):
    ws.column_dimensions["A"].width = primeira
    for col in range(2, 2 + 3 * len(PER)):
        ws.column_dimensions[get_column_letter(col)].width = 12.5 if (col - 2) % 3 < 2 else 7

def titulo(ws, texto, sub=FONTE):
    ws["A1"] = texto; ws["A1"].font = Font(bold=True, size=13, color=INDIGO)
    ws["A2"] = "Percentual: nascidos vivos com menos de 37 semanas de idade gestacional dividido pelo total de nascidos vivos."
    ws["A2"].font = Font(size=9, color="333333")
    ws["A3"] = sub; ws["A3"].font = Font(size=9, color="555555")

def folha_regiao_uf(wb, nome, quem, tipos):
    ws = wb.create_sheet(nome)
    titulo(ws, f"Nascidos vivos com menos de 37 semanas de idade gestacional nos estabelecimentos {quem}, por região e UF, {PERIODO_TXT}")
    lin = cabecalho(ws, 5, "Região e UF")
    lin = linha(ws, lin, "Brasil", {"tipos": tipos}, 0)
    for r in REGIOES:
        lin = linha(ws, lin, r, {"tipos": tipos, "ufs": [s for _, s in UFS_DA_REGIAO[r]]}, 1)
        for nome_uf, sigla in UFS_DA_REGIAO[r]:
            lin = linha(ws, lin, nome_uf, {"tipos": tipos, "ufs": [sigla]}, 2)
    larguras(ws); ws.freeze_panes = "B7"
    return ws

def tabela_estab(ws, lin, linhas, primeira):
    ws.cell(lin, 1, "Estabelecimentos com nascidos vivos no período (nº)").font = Font(bold=True, color=INDIGO, size=11)
    lin += 1
    for j, h in enumerate([primeira] + [rotulo(p) for p in PER], 1):
        c = ws.cell(lin, j, h); c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor=VERDE)
        c.alignment = Alignment(horizontal="center" if j > 1 else "left"); c.border = BORDA
    for rot, sel, nivel in linhas:
        lin += 1
        c = ws.cell(lin, 1, rot); c.border = BORDA; c.font = Font(bold=nivel == 0, color=INDIGO if nivel == 0 else "000000")
        for j, p in enumerate(PER, 2):
            x = ws.cell(lin, j, conta(p, **sel)[3]); x.number_format = "#,##0"; x.border = BORDA
            x.font = Font(bold=nivel == 0, color=INDIGO if nivel == 0 else "000000")
    return lin + 2

SUS = [PUB, MIS]
wb = Workbook(); wb.remove(wb.active)
folha_regiao_uf(wb, "Públicos", "públicos", [PUB])
folha_regiao_uf(wb, "Mistos", "mistos", [MIS])
folha_regiao_uf(wb, "Privados", "privados", [PRIV])
folha_regiao_uf(wb, "SUS (públicos e mistos)", "SUS (públicos e mistos)", SUS)

ws = wb.create_sheet("Brasil por tipo")
titulo(ws, f"Nascidos vivos com menos de 37 semanas de idade gestacional por tipo de estabelecimento, Brasil, {PERIODO_TXT}")
RESUMO = [("Públicos", {"tipos": [PUB]}, 2), ("Mistos", {"tipos": [MIS]}, 2), ("SUS (públicos e mistos)", {"tipos": SUS}, 1),
          ("Privados", {"tipos": [PRIV]}, 2), ("Tipo não identificado", {"tipos": [NAOID]}, 2),
          ("Fora de estabelecimento de saúde", {"tipos": [FORA]}, 2), ("Total de nascidos vivos", {}, 0)]
lin = cabecalho(ws, 5, "Tipo de estabelecimento")
for rot, sel, nivel in RESUMO: lin = linha(ws, lin, rot, sel, nivel)
lin = tabela_estab(ws, lin + 1, [(("Total de estabelecimentos" if r[2] == 0 else r[0]), r[1], r[2]) for r in RESUMO
                                 if r[0] != "Fora de estabelecimento de saúde"], "Tipo de estabelecimento")
ws.cell(lin, 1, "Nascidos vivos com idade gestacional não informada (nº), incluídos no total").font = Font(bold=True, color=INDIGO, size=11)
lin += 1
for j, h in enumerate(["Tipo de estabelecimento"] + [rotulo(p) for p in PER], 1):
    c = ws.cell(lin, j, h); c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor=VERDE); c.border = BORDA
for rot, sel, nivel in RESUMO:
    lin += 1
    ws.cell(lin, 1, rot).border = BORDA
    for j, p in enumerate(PER, 2):
        x = ws.cell(lin, j, conta(p, **sel)[2]); x.number_format = "#,##0"; x.border = BORDA
larguras(ws, 40); ws.freeze_panes = "B7"

ws = wb.create_sheet("Por volume de nascimentos")
titulo(ws, f"Nascidos vivos com menos de 37 semanas de idade gestacional por volume de nascimentos do estabelecimento, Brasil, {PERIODO_TXT}",
       FONTE + " Volume: nascidos vivos do estabelecimento no ano (em 2026, o número de janeiro a junho multiplicado por dois).")
lin = 5
for quem, tipos in (("Públicos", [PUB]), ("Mistos", [MIS]), ("Privados", [PRIV])):
    ws.cell(lin, 1, quem).font = Font(bold=True, size=12, color=INDIGO)
    lin = cabecalho(ws, lin + 1, "Nascidos vivos do estabelecimento no ano")
    linhas = [(f, {"tipos": tipos, "faixas": [f]}, 2) for f in B["faixas"]] + [("Todos", {"tipos": tipos}, 0)]
    for rot, sel, nivel in linhas: lin = linha(ws, lin, rot, sel, nivel)
    lin = tabela_estab(ws, lin + 1, linhas, "Nascidos vivos do estabelecimento no ano") + 1
larguras(ws, 40)

ws = wb.create_sheet("Como foi feito")
texto = [
    "Como foi feito",
    "",
    "1. Nascidos vivos: microdados do SINASC, lidos por estabelecimento de ocorrência (campo CODESTAB). Em 2026 entram os nascidos de janeiro a junho.",
    "2. Menos de 37 semanas: idade gestacional nas faixas menos de 22, 22 a 27, 28 a 31 e 32 a 36 semanas (campo GESTACAO).",
    "3. Percentual: nascidos vivos com menos de 37 semanas dividido pelo total de nascidos vivos. Os nascidos com idade gestacional não informada ficam no total; a quantidade deles está na aba Brasil por tipo.",
    "4. Tipo de estabelecimento: regra da coordenação de 13/09/2026, aplicada a cada ano.",
    "   Público: natureza jurídica de administração pública, e também empresa pública (hospitais HU Brasil).",
    "   Misto: entidade empresarial ou sem fins lucrativos com pelo menos um leito obstétrico SUS em algum mês do ano.",
    "   Privado: entidade empresarial ou sem fins lucrativos sem leito obstétrico SUS no ano.",
    "5. A natureza jurídica e os leitos vêm dos arquivos de leitos do CNES de cada ano. Um estabelecimento pode mudar de tipo de um ano para outro.",
    "6. Estabelecimento sem leitos cadastrados no ano: usa-se a natureza jurídica do ano mais próximo em que ele aparece nos arquivos de leitos; se não aparece em nenhum, a do cadastro atual do CNES. Sem leito obstétrico SUS no ano, fica como privado, se não for público.",
    "7. Região e UF: as do município onde ocorreram os nascimentos do estabelecimento.",
    "8. Volume: número de nascidos vivos do estabelecimento no ano. Em 2026, o número de janeiro a junho multiplicado por dois.",
    "9. Nascimentos sem código de estabelecimento (domicílio, via pública e outros) e de estabelecimentos sem natureza jurídica identificada aparecem em linhas próprias na aba Brasil por tipo e não entram nas tabelas de públicos, mistos e privados.",
    "10. Conferência: para as unidades acompanhadas pela coordenação, os números desta tabulação são iguais aos da base do painel de Nascimentos em todos os anos de 2019 a 2026; a classificação de 2025 é igual à da planilha de 13/09/2026, exceto em 3 estabelecimentos que somam 10 nascidos vivos.",
]
for i, t in enumerate(texto, 1):
    c = ws.cell(i, 1, t); c.alignment = Alignment(wrap_text=True, vertical="top")
    if i == 1: c.font = Font(bold=True, size=13, color=INDIGO)
ws.column_dimensions["A"].width = 135

os.makedirs(comum.SAIDA, exist_ok=True)
dst = os.path.join(comum.SAIDA, "Nascidos_vivos_menos_de_37_semanas_por_tipo_de_estabelecimento.xlsx")
wb.save(dst)
print("gravado", dst)
p1 = lambda t: f"{100 * t[0] / t[1]:.1f}" if t[1] else "-"
print("\n% com menos de 37 semanas sobre o total de nascidos vivos, Brasil:")
for rot, sel, _ in RESUMO:
    print(f"  {rot:<34}", " | ".join(f"{rotulo(p)}: {p1(conta(p, **sel))}" for p in PER))
print("SUS (públicos e mistos) por região:")
for r in REGIOES:
    print(f"  {r:<34}", " | ".join(f"{rotulo(p)}: {p1(conta(p, tipos=SUS, ufs=[s for _, s in UFS_DA_REGIAO[r]]))}" for p in PER))
u = PER[-2] if PER[-1].endswith("S1") else PER[-1]
print(f"Números de {u}, Brasil:", {rot: conta(u, **sel)[:3] for rot, sel, _ in RESUMO})
