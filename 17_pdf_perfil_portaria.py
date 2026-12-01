# -*- coding: utf-8 -*-
"""Passo 17 - PDF e planilha com o perfil no CNES das maternidades do Anexo da Portaria GM/MS nº 12.515/2026 (entidades
privadas sem fins lucrativos com partos no SUS em 2025): onde ficam, natureza jurídica, tipo, gestão, leitos,
habilitações, partos e valor do Anexo e nascidos vivos de 2025.

Lê base/perfil_portaria_12515.json (passo 16). Monta uma página HTML com a identidade visual dos painéis e a imprime em
PDF com o Chrome (sem cabeçalho do navegador). Uso: py -3.12 17_pdf_perfil_portaria.py
Saídas (fora do repositório, trazem a lista dos estabelecimentos):
  saida/Perfil_CNES_maternidades_Portaria_12515.pdf  e  .html
  saida/Perfil_CNES_maternidades_Portaria_12515.xlsx
"""
import base64, html, json, os, subprocess, sys
from collections import Counter, defaultdict
from datetime import date
import comum
comum.utf8()
P = json.load(open(os.path.join(comum.BASE, "perfil_portaria_12515.json"), encoding="utf-8"))
U = P["unidades"]; FAM = P["familias"]; COMP = P["competenciaCnes"]
COMP_TXT = {"01": "janeiro", "02": "fevereiro", "03": "março", "04": "abril", "05": "maio", "06": "junho", "07": "julho", "08": "agosto",
            "09": "setembro", "10": "outubro", "11": "novembro", "12": "dezembro"}[COMP[5:]] + " de " + COMP[:4]
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
NOME_UF = {v[0]: v[1] for v in comum.UF.values()}; REG_UF = {v[0]: comum.REGIAO[k[0]] for k, v in comum.UF.items()}
ROT_FAM = {"hgpar": "Alto risco (HGPAR)", "utin": "UTI neonatal", "ucinco": "UCINCo", "ucinca": "Canguru (UCINCa)", "utiped": "UTI pediátrica",
           "utia": "UTI adulto", "hac": "Amigo da Criança", "casa": "Casa da Gestante", "cpn": "Centro de Parto Normal", "triagem": "Triagem neonatal",
           "laq": "Laqueadura", "vas": "Vasectomia"}
PORTES = [("2.000 ou mais partos", 2000, 10**9), ("1.000 a 1.999 partos", 1000, 1999), ("750 a 999 partos", 750, 999), ("500 a 749 partos", 500, 749),
          ("Menos de 500 partos", 0, 499)]
e = html.escape
n = lambda v: f"{v:,}".replace(",", ".")
rs = lambda v: "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
def titulo_nome(s):
    """Nome do cadastro vem em maiúsculas sem acento; fica como está (não se inventa a grafia)."""
    return s
b64 = lambda nome: base64.b64encode(open(os.path.join(comum.PROJ, nome), "rb").read()).decode("ascii")

import unicodedata
sem_acento = lambda s: unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
lista = sorted(U.items(), key=lambda kv: (comum.REGIOES.index(REG_UF[kv[1]["uf"]]), sem_acento(NOME_UF[kv[1]["uf"]]), sem_acento(kv[1]["municipio"]), kv[1]["nome"]))
TOT = lambda f, us=None: sum(f(u) for u in (us if us is not None else U.values()))
def resumo(us):
    return {"n": len(us), "partos": TOT(lambda u: u["partosPortaria"], us), "valor": TOT(lambda u: u["valor"], us), "nv": TOT(lambda u: u["nv2025"], us),
            "obstSus": TOT(lambda u: u["leitosObst"][1], us), "utin": sum(1 for u in us if u["utiNeo"][0] > 0), "utinSus": TOT(lambda u: u["utiNeo"][1], us),
            "hgpar": sum(1 for u in us if "hgpar" in u["familias"])}
G = resumo(list(U.values()))

# ------------------------------------------------------------------ tabelas de resumo
def linha_resumo(rot, r, classe=""):
    return (f'<tr class="{classe}"><td>{e(rot)}</td><td>{n(r["n"])}</td><td>{n(r["partos"])}</td><td>{rs(r["valor"])}</td><td>{n(r["nv"])}</td>'
            f'<td>{n(r["obstSus"])}</td><td>{n(r["utin"])}</td><td>{n(r["utinSus"])}</td><td>{n(r["hgpar"])}</td></tr>')
CAB_RES = ("<thead><tr><th>{0}</th><th>Estabelecimentos</th><th>Partos no SUS em 2025 (Anexo)</th><th>Valor (Anexo)</th><th>Nascidos vivos em 2025 (SINASC)</th>"
           "<th>Leitos obstétricos SUS</th><th>Com UTI neonatal</th><th>Leitos de UTI neonatal SUS</th><th>Com habilitação de alto risco (HGPAR)</th></tr></thead>")
t_uf = '<table class="res">' + CAB_RES.format("Região e UF") + "<tbody>" + linha_resumo("Brasil", G, "br")
for reg in comum.REGIOES:
    us = [u for u in U.values() if REG_UF[u["uf"]] == reg]
    if not us: continue
    t_uf += linha_resumo(reg, resumo(us), "reg")
    for uf in sorted({u["uf"] for u in us}, key=lambda x: NOME_UF[x]):
        t_uf += linha_resumo(NOME_UF[uf], resumo([u for u in us if u["uf"] == uf]), "uf")
t_uf += "</tbody></table>"
t_porte = '<table class="res">' + CAB_RES.format("Partos no SUS em 2025 (faixas da Portaria)") + "<tbody>"
for rot, a, b in PORTES:
    t_porte += linha_resumo(rot, resumo([u for u in U.values() if a <= u["partosPortaria"] <= b]))
t_porte += linha_resumo("Total", G, "br") + "</tbody></table>"

def t_contagem(titulo, cont, col="Estabelecimentos"):
    return (f'<table class="res peq"><thead><tr><th>{e(titulo)}</th><th>{col}</th><th>%</th></tr></thead><tbody>' +
            "".join(f"<tr><td>{e(k)}</td><td>{n(v)}</td><td>{100 * v / len(U):.1f}".replace(".", ",") + "</td></tr>" for k, v in cont) + "</tbody></table>")
t_nat = t_contagem("Natureza jurídica (CNES)", Counter(u["natureza"] or "Não informada" for u in U.values()).most_common())
t_tipo = t_contagem("Tipo de estabelecimento (CNES)", Counter(u["tipoEstab"].capitalize() or "Não informado" for u in U.values()).most_common())
t_gest = t_contagem("Gestão no CNES", Counter(u["gestaoCnes"] or "Não informada" for u in U.values()).most_common())
t_fam = t_contagem("Habilitações de interesse materno e infantil", [(ROT_FAM[f["id"]], sum(1 for u in U.values() if f["id"] in u["familias"])) for f in FAM],
                   "Estabelecimentos com a habilitação")
leit = [("Leitos existentes", TOT(lambda u: u["leitosTot"][0]), TOT(lambda u: u["leitosTot"][1])),
        ("Leitos obstétricos", TOT(lambda u: u["leitosObst"][0]), TOT(lambda u: u["leitosObst"][1])),
        ("UTI neonatal", TOT(lambda u: u["utiNeo"][0]), TOT(lambda u: u["utiNeo"][1])),
        ("Cuidados intermediários neonatais", TOT(lambda u: u["uciNeo"][0]), TOT(lambda u: u["uciNeo"][1])),
        ("UTI adulto", TOT(lambda u: u["utiAdulto"][0]), TOT(lambda u: u["utiAdulto"][1])),
        ("UTI pediátrica", TOT(lambda u: u["utiPed"][0]), TOT(lambda u: u["utiPed"][1]))]
t_leit = ('<table class="res peq"><thead><tr><th>Leitos nos 893 estabelecimentos</th><th>Existentes</th><th>SUS</th></tr></thead><tbody>' +
          "".join(f"<tr><td>{e(a)}</td><td>{n(b)}</td><td>{n(c)}</td></tr>" for a, b, c in leit) + "</tbody></table>")

# ------------------------------------------------------------------ catálogo por UF
par = lambda v: f'{n(v[1])}<small> / {n(v[0])}</small>' if v[0] or v[1] else "–"
def linha_unid(c, u):
    tags = "".join(f'<span class="tag t-{f}">{e(ROT_FAM[f])}</span>' for f in u["familias"])
    nh = len({h[0] for h in u["habilitacoes"]})
    hab = (tags or '<span class="suave">nenhuma das doze</span>') + (f'<div class="nh">{nh} habilitaç{"ão" if nh == 1 else "ões"} no CNES</div>' if nh else
           '<div class="nh">nenhuma habilitação no CNES</div>')
    ident = (f'<b>{e(u["nome"])}</b><div class="id">CNES {c} · {e(u["natureza"])} · {e(u["tipoEstab"].capitalize())} · gestão {e(u["gestaoCnes"].lower())}</div>'
             f'<div class="end">{e(u["razao"])}{" · CEP " + u["cep"][:5] + "-" + u["cep"][5:] if len(u["cep"]) == 8 else ""}</div>')
    terr = f'<b>{e(u["municipio"])}</b><div class="id">{e(u["regiaoSaude"].rsplit(" - ", 1)[0])}</div>'
    return (f'<tr><td class="mun">{terr}</td><td class="est">{ident}</td><td>{par(u["leitosTot"])}</td><td>{par(u["leitosObst"])}</td><td>{par(u["utiNeo"])}</td>'
            f'<td>{par(u["uciNeo"])}</td><td>{par(u["utiAdulto"])}</td><td class="hab">{hab}</td><td class="num">{n(u["partosPortaria"])}</td>'
            f'<td class="num">{n(u["nv2025"]) if u["nv2025"] else "–"}</td><td class="num">{rs(u["valor"])}</td></tr>')
CAB_CAT = ("<thead><tr><th>Município e região de saúde</th><th>Estabelecimento</th><th>Leitos<br><small>SUS / existentes</small></th>"
           "<th>Obstétricos<br><small>SUS / exist.</small></th><th>UTI neonatal<br><small>SUS / exist.</small></th><th>Cuid. interm. neonatais<br><small>SUS / exist.</small></th>"
           "<th>UTI adulto<br><small>SUS / exist.</small></th><th>Habilitações de interesse materno e infantil</th><th>Partos no SUS em 2025<br><small>Anexo</small></th>"
           "<th>Nascidos vivos em 2025<br><small>SINASC</small></th><th>Valor<br><small>Anexo</small></th></tr></thead>")
COLS = "<colgroup>" + "".join(f'<col class="c{i}"/>' for i in range(1, 12)) + "</colgroup>"
catalogo = ""; primeira = True
for reg in comum.REGIOES:
    for uf in sorted({u["uf"] for u in U.values() if REG_UF[u["uf"]] == reg}, key=lambda x: NOME_UF[x]):
        us = [(c, u) for c, u in lista if u["uf"] == uf]; r = resumo([u for _, u in us])
        classe = "uf primeira" if primeira else "uf"; primeira = False
        catalogo += (f'<section class="{classe}"><div class="sec-head"><p class="eyebrow">Região {e(reg)}</p><h2>{e(NOME_UF[uf])}</h2>'
                     f'<p class="sub">{n(r["n"])} estabelecimento{"s" if r["n"] > 1 else ""} · {n(r["partos"])} partos no SUS em 2025 · {rs(r["valor"])} · '
                     f'{n(r["nv"])} nascidos vivos em 2025</p></div><table class="cat">' + COLS + CAB_CAT + "<tbody>" +
                     "".join(linha_unid(c, u) for c, u in us) + "</tbody></table></section>")

# ------------------------------------------------------------------ achados para a página de fontes
sem_nv = sorted((u["uf"], u["municipio"], u["nome"], c, u["partosPortaria"]) for c, u in U.items() if not u["nv2025"])
sem_obst = sorted((u["uf"], u["municipio"], u["nome"], c) for c, u in U.items() if not u["leitosObst"][1])
duplas = sorted((u["uf"], u["municipio"], u["nome"], c) for c, u in U.items() if len(u["gestaoProducao"]) > 1)
li = lambda xs: "; ".join(f"{e(x[2])} ({e(x[1])}, {x[0]})" for x in xs)
stats = [(n(G["n"]), "Estabelecimentos no Anexo"), (n(G["partos"]), "Partos no SUS em 2025 (Anexo)"), (rs(G["valor"]).replace("R$ ", "R$ "), "Valor distribuído"),
         (n(G["nv"]), "Nascidos vivos em 2025 (SINASC)"), (n(G["obstSus"]), "Leitos obstétricos SUS"), (n(G["utin"]), "Com UTI neonatal")]

PAGINA = f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"/>
<title>Perfil no CNES das maternidades da Portaria GM/MS nº 12.515/2026</title>
<style>
:root{{--verde-lima:#7CB342; --verde-fiocruz:#279261; --verde-esmeralda:#1B5F51; --indigo:#0A213D; --indigo-escuro:#071830; --mint:#EDF6EF;
  --mint-card:#F6FBF7; --texto:#1D3229; --texto-suave:#4E6A5C; --borda:#D8E8DC}}
@page{{size:A4 landscape; margin:11mm 9mm 13mm 9mm;
  @bottom-left{{content:"Maternidades de entidades privadas sem fins lucrativos com partos no SUS · Portaria GM/MS nº 12.515/2026 · CNES de {COMP_TXT}"; font:7.5pt "Segoe UI",Arial,sans-serif; color:#4E6A5C}}
  @bottom-right{{content:"Página " counter(page) " de " counter(pages); font:7.5pt "Segoe UI",Arial,sans-serif; color:#4E6A5C}}}}
@page :first{{margin:0; @bottom-left{{content:none}} @bottom-right{{content:none}}}}
*{{box-sizing:border-box; -webkit-print-color-adjust:exact; print-color-adjust:exact}}
body{{margin:0; color:var(--texto); font-family:"Segoe UI",Roboto,Arial,sans-serif; font-size:8.6pt; line-height:1.38}}
h1,h2,h3{{margin:0; line-height:1.14; letter-spacing:-.02em}}
p{{margin:0}}
.eyebrow{{font-size:7pt; font-weight:800; letter-spacing:.13em; text-transform:uppercase; color:var(--verde-fiocruz)}}
.suave{{color:var(--texto-suave)}}
/* capa */
.capa{{height:210mm; display:flex; flex-direction:column; break-after:page}}
.hero{{flex:1; color:#F2F8F4; padding:24mm 20mm 16mm; display:flex; flex-direction:column; justify-content:center;
  background:linear-gradient(100deg, rgba(7,24,48,.96) 0%, rgba(10,33,61,.90) 42%, rgba(21,74,75,.30) 100%), url('data:image/jpeg;base64,{b64("foto_hero.jpg")}') center 54% / cover}}
.hero-topo{{display:flex; align-items:center; gap:14mm; margin-bottom:14mm}}
.hero-topo .coord{{font-size:9.5pt; font-weight:600; letter-spacing:.4px; text-transform:uppercase; line-height:1.5; max-width:112mm; color:rgba(255,255,255,.92)}}
.hero-topo img{{width:96mm; height:auto}}
.hero .eyebrow{{color:var(--verde-lima); font-size:8.5pt}}
.hero h1{{font-size:30pt; font-weight:800; margin-top:3mm; max-width:215mm}}
.hero p.sub{{margin-top:5mm; max-width:200mm; color:#C9DCD0; font-size:11.5pt}}
.faixa{{display:flex; gap:3.5mm; padding:0 20mm; margin-top:-9mm; position:relative}}
.stat{{background:#FFF; border-radius:3mm; padding:3mm 4mm; box-shadow:0 10px 28px rgba(10,33,61,.18); flex:1 1 auto}}
.stat .num{{font-size:13pt; white-space:nowrap; font-weight:800; color:var(--verde-esmeralda); letter-spacing:-.02em}}
.stat .rot{{font-size:6.6pt; font-weight:700; letter-spacing:.09em; text-transform:uppercase; color:var(--texto-suave)}}
.capa .pe{{padding:8mm 20mm 10mm; font-size:8pt; color:var(--texto-suave)}}
/* seções */
.sec-head{{margin:0 0 3mm; break-after:avoid}}
.sec-head h2{{font-size:15pt; font-weight:800; display:flex; align-items:center; gap:4mm}}
.sec-head h2::after{{content:""; flex:1; height:.9mm; border-radius:1mm; background:linear-gradient(90deg, var(--verde-fiocruz), rgba(39,146,97,.08))}}
.sec-head .sub{{font-size:8.6pt; color:var(--texto-suave); margin-top:.8mm}}
section{{break-before:page}}
section.uf{{break-before:auto; margin-top:7mm}} section.uf.primeira{{break-before:page; margin-top:0}}
section.uf .sec-head{{break-inside:avoid}}
h3{{font-size:10pt; color:var(--indigo); margin:5mm 0 1.6mm}}
/* tabelas */
table{{border-collapse:collapse; width:100%}}
thead{{display:table-header-group}}
tr{{break-inside:avoid}}
th{{background:var(--verde-fiocruz); color:#FFF; font-size:6.6pt; font-weight:800; text-transform:uppercase; letter-spacing:.04em; padding:1.4mm 1.5mm; text-align:right; vertical-align:bottom; line-height:1.2}}
th small{{font-weight:600; text-transform:none; letter-spacing:0; opacity:.92}}
th:first-child{{border-radius:2mm 0 0 0; text-align:left}} th:last-child{{border-radius:0 2mm 0 0}}
td{{padding:1.1mm 1.5mm; border-bottom:.2mm solid var(--borda); text-align:right; vertical-align:top}}
td:first-child{{text-align:left}}
tbody tr:nth-child(odd) td{{background:var(--mint-card)}}
table.res td{{font-size:8.2pt; font-variant-numeric:tabular-nums}}
table.res td:nth-child(n+2){{white-space:nowrap}}
table.res tr.br td{{background:#DDEEE2; font-weight:800; color:var(--indigo)}}
table.res tr.reg td{{background:var(--mint); font-weight:700; color:var(--indigo)}}
table.res tr.uf td:first-child{{padding-left:5mm}}
.grade{{display:grid; grid-template-columns:1fr 1fr 1fr; gap:5mm 6mm; align-items:start}}
table.peq th:nth-child(n+2), table.peq td:nth-child(n+2){{width:22mm}}
table.cat{{font-size:7.4pt; table-layout:fixed}}
table.cat col.c1{{width:27mm}} table.cat col.c2{{width:74mm}} table.cat col.c3{{width:16mm}} table.cat col.c4{{width:17mm}} table.cat col.c5{{width:16mm}}
table.cat col.c6{{width:18mm}} table.cat col.c7{{width:15mm}} table.cat col.c8{{width:43mm}} table.cat col.c9{{width:15mm}} table.cat col.c10{{width:15mm}} table.cat col.c11{{width:23mm}}
table.cat td:nth-child(n+3):nth-child(-n+7){{white-space:nowrap}}
table.cat th:nth-child(2), table.cat th:nth-child(8){{text-align:left}}
table.cat th{{font-size:6.1pt; letter-spacing:.01em}}
table.cat td{{font-variant-numeric:tabular-nums}}
table.cat td.est{{text-align:left}} table.cat td.hab{{text-align:left}}
table.cat td small{{color:var(--texto-suave); font-size:6.4pt}}
table.cat td b{{font-weight:800; color:var(--indigo)}}
table.cat .id{{font-size:6.5pt; color:var(--texto-suave)}}
table.cat .end{{font-size:6.3pt; color:var(--texto-suave)}}
table.cat td.num{{font-weight:700; white-space:nowrap}}
.tag{{display:inline-block; font-size:6.1pt; font-weight:700; border-radius:3mm; padding:.15mm 1.5mm; margin:0 .6mm .5mm 0; background:var(--mint); color:var(--verde-esmeralda); border:.2mm solid var(--borda)}}
.tag.t-hgpar,.tag.t-utin{{background:var(--indigo); color:#FFF; border-color:var(--indigo)}}
.tag.t-ucinco,.tag.t-ucinca,.tag.t-hac,.tag.t-casa,.tag.t-cpn{{background:var(--verde-fiocruz); color:#FFF; border-color:var(--verde-fiocruz)}}
.tag.t-laq,.tag.t-vas{{background:#FFF; color:var(--texto-suave)}}
.nh{{font-size:6.3pt; color:var(--texto-suave)}}
.fontes{{font-size:8.6pt; columns:2; column-gap:9mm}}
.fontes p{{margin:0 0 2.2mm; break-inside:avoid}}
.fontes b{{color:var(--indigo)}}
.rodape-logos{{margin-top:6mm; padding:5mm; background:var(--indigo); border-radius:3mm; text-align:center}}
.rodape-logos img{{width:90mm; height:auto}}
</style></head><body>

<div class="capa">
  <div class="hero">
    <div class="hero-topo">
      <div class="coord">Coordenação de Ações Nacionais e de Cooperação em Saúde da Mulher, da Criança e do Adolescente</div>
      <img src="data:image/png;base64,{b64("logos_institucionais.png")}" alt="IFF · Fiocruz · SUS · Ministério da Saúde"/>
    </div>
    <p class="eyebrow">Portaria GM/MS nº 12.515, de 19 de novembro de 2026 · CNES de {COMP_TXT}</p>
    <h1>Perfil das Maternidades de Entidades Privadas sem Fins Lucrativos com Partos no SUS</h1>
    <p class="sub">Os 893 estabelecimentos do Anexo da Portaria: onde ficam, natureza jurídica, leitos, habilitações, partos no SUS e nascidos vivos em 2025.</p>
  </div>
  <div class="faixa">{"".join(f'<div class="stat"><div class="num">{a}</div><div class="rot">{e(b)}</div></div>' for a, b in stats)}</div>
  <div class="pe">Fontes: Diário Oficial da União de 23/11/2026 (Anexo da Portaria GM/MS nº 12.515/2026), CNES (cadastro, leitos e habilitações de {COMP_TXT}) e SINASC (nascidos vivos de 2025, dados preliminares). Elaborado em {date.today().strftime('%d/%m/%Y')}.</div>
</div>

<section style="break-before:auto">
  <div class="sec-head"><p class="eyebrow">Resumo</p><h2>Região e UF</h2></div>
  {t_uf}
</section>

<section>
  <div class="sec-head"><p class="eyebrow">Resumo</p><h2>Porte, natureza, leitos e habilitações</h2></div>
  {t_porte}
  <div class="grade" style="margin-top:6mm">
    <div>{t_nat}<div style="height:5mm"></div>{t_gest}</div>
    <div>{t_tipo}<div style="height:5mm"></div>{t_leit}</div>
    <div>{t_fam}</div>
  </div>
</section>

{catalogo}

<section>
  <div class="sec-head"><p class="eyebrow">Fontes e critérios</p><h2>Como ler este documento</h2></div>
  <div class="fontes">
    <p><b>Estabelecimentos, partos e valor.</b> São os do Anexo da Portaria GM/MS nº 12.515/2026: 893 estabelecimentos em 895 linhas, com {n(G["partos"])} partos e {rs(G["valor"])}. Pela Portaria, são elegíveis os estabelecimentos com natureza jurídica do grupo "Entidades sem Fins Lucrativos" no CNES e produção de partos no SIH/SUS de 1º de janeiro a 31 de dezembro de 2025.</p>
    <p><b>Quantidade de partos.</b> A quantidade do Anexo corresponde às AIH com procedimento principal de parto processadas nas competências de janeiro a dezembro de 2025; a leitura dos arquivos do SIH/SUS reproduz a quantidade dos 893 estabelecimentos.</p>
    <p><b>Gestão dupla no Anexo.</b> {len(duplas)} estabelecimentos aparecem em duas linhas, uma por gestor da produção; aqui estão em uma linha, com os partos e os valores somados: {li(duplas)}.</p>
    <p><b>Cadastro, natureza, tipo e gestão.</b> CNES, competência de {COMP_TXT}: arquivo de estabelecimentos e cadastro geral do DATASUS. Os nomes e a razão social aparecem como estão no cadastro; os arquivos públicos não trazem o logradouro, por isso a localização vai até o município e o CEP. A região de saúde é a do município, pela base territorial do DATASUS de junho de 2026.</p>
    <p><b>Leitos.</b> CNES, mesma competência; cada célula mostra os leitos SUS e os existentes. Obstétricos: obstetrícia cirúrgica e clínica. UTI neonatal: tipos I, II e III. Cuidados intermediários neonatais: unidade intermediária neonatal, UCINCo e UCINCa. UTI adulto: tipos I, II e III.</p>
    <p><b>Habilitações.</b> Habilitações vigentes no CNES na mesma competência. As etiquetas mostram doze grupos de interesse materno e infantil, os mesmos do Painel de Perfil e Estrutura: alto risco (HGPAR), UTI neonatal, UCINCo, UCINCa (Canguru), UTI pediátrica, UTI adulto, Hospital Amigo da Criança, Casa da Gestante, Bebê e Puérpera, Centro de Parto Normal, triagem neonatal, laqueadura e vasectomia. A lista completa de habilitações e de leitos de cada estabelecimento está na planilha que acompanha este documento.</p>
    <p><b>Nascidos vivos.</b> SINASC de 2025 (dados preliminares), por estabelecimento de ocorrência; são todos os nascimentos do estabelecimento, pagos ou não pelo SUS. {len(sem_nv)} estabelecimentos do Anexo não têm nascido vivo registrado no SINASC de 2025 com o mesmo código CNES: {li(sem_nv)}.</p>
    <p><b>Leitos obstétricos SUS.</b> {len(sem_obst)} estabelecimentos do Anexo não têm leito obstétrico SUS no CNES de {COMP_TXT}: {li(sem_obst)}.</p>
  </div>
  <div class="rodape-logos"><img src="data:image/png;base64,{b64("logos_institucionais.png")}" alt="IFF · Fiocruz · SUS · Ministério da Saúde"/></div>
</section>
</body></html>"""

os.makedirs(comum.SAIDA, exist_ok=True)
BASE_NOME = os.path.join(comum.SAIDA, "Perfil_CNES_maternidades_Portaria_12515")
open(BASE_NOME + ".html", "w", encoding="utf-8", newline="\n").write(PAGINA)
r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--disable-pdf-tagging", "--print-to-pdf=" + BASE_NOME + ".pdf",
                    "file:///" + (BASE_NOME + ".html").replace("\\", "/")], capture_output=True, text=True, timeout=600)
print("Chrome:", r.returncode, (r.stderr or "").strip()[-200:])
# o Chrome grava o PDF sem compactar os fluxos: regrava compactado
import pymupdf
_d = pymupdf.open(BASE_NOME + ".pdf"); _n = len(_d); _d.save(BASE_NOME + "_c.pdf", garbage=4, deflate=True, clean=True); _d.close()
os.replace(BASE_NOME + "_c.pdf", BASE_NOME + ".pdf")
print("gravado", BASE_NOME + ".pdf", os.path.getsize(BASE_NOME + ".pdf") // 1024, "KB |", _n, "páginas")

# ------------------------------------------------------------------ planilha que acompanha o PDF
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
VERDE, INDIGO = "279261", "0A213D"
fina = Side(style="thin", color="C9D9CF"); BORDA = Border(left=fina, right=fina, top=fina, bottom=fina)
FONTE_TXT = (f"Fontes: Anexo da Portaria GM/MS nº 12.515/2026 (DOU de 23/11/2026); CNES, competência de {COMP_TXT} (cadastro, leitos e habilitações); "
             f"SINASC de 2025, dados preliminares. Elaborado em {date.today().strftime('%d/%m/%Y')}.")
def aba(wb, nome, titulo, cab, linhas, larguras, numericas=()):
    ws = wb.create_sheet(nome)
    ws["A1"] = titulo; ws["A1"].font = Font(bold=True, size=13, color=INDIGO)
    ws["A2"] = FONTE_TXT; ws["A2"].font = Font(size=9, italic=True, color="4E6A5C")
    for j, h in enumerate(cab, 1):
        c = ws.cell(4, j, h); c.font = Font(bold=True, color="FFFFFF", size=10); c.fill = PatternFill("solid", fgColor=VERDE)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); c.border = BORDA
    ws.row_dimensions[4].height = 46
    for i, l in enumerate(linhas, 5):
        for j, v in enumerate(l, 1):
            c = ws.cell(i, j, v); c.border = BORDA
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                c.number_format = "#,##0.00" if isinstance(v, float) else "#,##0"; c.alignment = Alignment(horizontal="right")
    for j, w in enumerate(larguras, 1): ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = "A5"; ws.auto_filter.ref = f"A4:{get_column_letter(len(cab))}{4 + len(linhas)}"
    return ws

wb = Workbook(); wb.remove(wb.active)
cab = ["Região", "UF", "Município", "Região de saúde", "Macrorregião de saúde", "CNES", "Estabelecimento", "Razão social", "CEP", "Natureza jurídica (código)",
       "Natureza jurídica", "Tipo de estabelecimento", "Gestão no CNES", "Gestão da produção (Anexo)", "Partos no SUS em 2025 (Anexo)", "Valor (Anexo), R$",
       "Nascidos vivos em 2025 (SINASC)", "Leitos existentes", "Leitos SUS", "Obstétricos existentes", "Obstétricos SUS", "UTI neonatal existentes",
       "UTI neonatal SUS", "Cuidados intermediários neonatais existentes", "Cuidados intermediários neonatais SUS", "UTI adulto existentes", "UTI adulto SUS",
       "UTI pediátrica existentes", "UTI pediátrica SUS", "Habilitações no CNES (nº)"] + [ROT_FAM[f["id"]] for f in FAM]
linhas = []
for c, u in lista:
    linhas.append([REG_UF[u["uf"]], u["uf"], u["municipio"], u["regiaoSaude"], u["macro"], c, u["nome"], u["razao"], u["cep"], u["natjur"], u["natureza"],
                   u["tipoEstab"].capitalize(), u["gestaoCnes"], " e ".join(g.capitalize() for g in u["gestaoProducao"]), u["partosPortaria"], float(u["valor"]),
                   u["nv2025"], u["leitosTot"][0], u["leitosTot"][1], u["leitosObst"][0], u["leitosObst"][1], u["utiNeo"][0], u["utiNeo"][1], u["uciNeo"][0],
                   u["uciNeo"][1], u["utiAdulto"][0], u["utiAdulto"][1], u["utiPed"][0], u["utiPed"][1], len({h[0] for h in u["habilitacoes"]})] +
                  ["Sim" if f["id"] in u["familias"] else "" for f in FAM])
aba(wb, "Estabelecimentos", "Maternidades do Anexo da Portaria GM/MS nº 12.515/2026: perfil no CNES", cab, linhas,
    [13, 5, 26, 30, 30, 9, 50, 50, 10, 10, 24, 22, 11, 14, 12, 15, 12] + [11] * 13 + [12] * len(FAM))
cat = P["leitosCatalogo"]
lin_l = [[u["uf"], u["municipio"], c, u["nome"], k, cat[k][0].capitalize(), cat[k][1].capitalize(), v[0], v[1]] for c, u in lista for k, v in u["leitos"].items()]
aba(wb, "Leitos", "Leitos por especialidade (CNES)", ["UF", "Município", "CNES", "Estabelecimento", "Código", "Especialidade do leito", "Categoria", "Existentes", "SUS"],
    lin_l, [5, 26, 9, 50, 8, 52, 24, 11, 11])
comp = lambda x: "vigente" if x == "999999" else (x[4:] + "/" + x[:4] if len(x) == 6 else x)
lin_h = [[u["uf"], u["municipio"], c, u["nome"], h[0], P["habilitacoes"].get(h[0], ""), comp(h[1]), comp(h[2]), h[3] or None]
         for c, u in lista for h in u["habilitacoes"]]
aba(wb, "Habilitações", "Habilitações vigentes (CNES)", ["UF", "Município", "CNES", "Estabelecimento", "Código", "Habilitação", "Competência inicial",
    "Competência final", "Leitos da habilitação"], lin_h, [5, 26, 9, 50, 8, 80, 13, 13, 12])
lin_r = []
def lr(rot, us):
    r = resumo(us); lin_r.append([rot, r["n"], r["partos"], float(round(r["valor"], 2)), r["nv"], r["obstSus"], r["utin"], r["utinSus"], r["hgpar"]])
lr("Brasil", list(U.values()))
for reg in comum.REGIOES:
    us = [u for u in U.values() if REG_UF[u["uf"]] == reg]
    if not us: continue
    lr(reg, us)
    for uf in sorted({u["uf"] for u in us}, key=lambda x: NOME_UF[x]): lr("   " + NOME_UF[uf], [u for u in us if u["uf"] == uf])
aba(wb, "Resumo por UF", "Resumo por região e UF", ["Região e UF", "Estabelecimentos", "Partos no SUS em 2025 (Anexo)", "Valor (Anexo), R$",
    "Nascidos vivos em 2025 (SINASC)", "Leitos obstétricos SUS", "Estabelecimentos com UTI neonatal", "Leitos de UTI neonatal SUS",
    "Com habilitação de alto risco (HGPAR)"], lin_r, [28, 16, 16, 18, 16, 14, 16, 14, 16])
wb.move_sheet("Resumo por UF", -(len(wb.sheetnames) - 1))
wb.save(BASE_NOME + ".xlsx")
print("gravado", BASE_NOME + ".xlsx | estabelecimentos", len(linhas), "| linhas de leitos", len(lin_l), "| linhas de habilitações", len(lin_h))

print("sem nascidos vivos:", sem_nv); print("sem leito obstétrico SUS:", sem_obst); print("gestão dupla:", duplas)
