# -*- coding: utf-8 -*-
"""Passo 18 - Documento (PDF) que descreve, uma a uma, as maternidades do Anexo da Portaria GM/MS nº 12.515/2026: o que é
a unidade e onde fica, a trajetória nos registros oficiais (nascidos vivos de 2016 a 2026, partos pagos pelo SUS, leitos
obstétricos SUS, datas das habilitações), a estrutura atual (leitos e habilitações no CNES) e o que o Anexo destina.

Pedido de 01/12/2026: um documento em texto, unidade por unidade, e não uma tabela. Todo o texto é montado a partir dos
registros (CNES, SINASC, SIH/SUS e Anexo da Portaria); a história institucional das entidades não está nessas bases e não
entra aqui.

Lê base/perfil_portaria_12515.json (passo 16). Monta uma página HTML e a imprime em PDF com o Chrome, em duas passadas
(a segunda põe no sumário a página de cada estado). Uso: py -3.12 18_documento_perfil_portaria.py
Saída (fora do repositório): saida/Maternidades_Portaria_12515_descricao_das_unidades.pdf  e  .html
"""
import base64, html, json, os, re, subprocess, sys, unicodedata
from datetime import date
import comum
comum.utf8()
P = json.load(open(os.path.join(comum.BASE, "perfil_portaria_12515.json"), encoding="utf-8"))
U = P["unidades"]; FAM = P["familias"]; COMP = P["competenciaCnes"]; CAT = P["leitosCatalogo"]; DS_HAB = P["habilitacoes"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
COMP_TXT = MESES[int(COMP[5:]) - 1] + " de " + COMP[:4]
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
NOME_UF = {v[0]: v[1] for v in comum.UF.values()}; REG_UF = {v[0]: comum.REGIAO[k[0]] for k, v in comum.UF.items()}
ANOS = [str(a) for a in range(2016, 2026)]
e = html.escape
n = lambda v: f"{v:,}".replace(",", ".")
rs = lambda v: "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
pl = lambda q, s, p: f"{n(q)} {s if q == 1 else p}"
mes_ano = lambda c: f"{c[4:6]}/{c[:4]}" if len(c) >= 6 and c[:6].isdigit() else ""
mes_extenso = lambda c: f"{MESES[int(c[4:6]) - 1]} de {c[:4]}" if len(c) >= 6 and c[:6].isdigit() and 1 <= int(c[4:6]) <= 12 else mes_ano(c)
sem_acento = lambda s: unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
b64 = lambda nome: base64.b64encode(open(os.path.join(comum.PROJ, nome), "rb").read()).decode("ascii")
def lista_txt(xs):
    xs = [x for x in xs if x]
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " e " + xs[-1] if xs else ""

TIPO_TXT = {"HOSPITAL GERAL": "Hospital geral", "HOSPITAL ESPECIALIZADO": "Hospital especializado", "HOSPITAL/DIA - ISOLADO": "Hospital-dia"}
NAT_TXT = {"3999": "associação privada", "3069": "fundação privada", "3301": "organização social", "3077": "serviço social autônomo", "3131": "entidade sindical"}
CATEG = {"ESPEC - CIRURGICO": "cirúrgicos", "ESPEC - CLINICO": "clínicos", "OBSTETRICO": "obstétricos", "PEDIATRICO": "pediátricos",
         "COMPLEMENTAR": "complementares (UTI e cuidados intermediários)", "OUTRAS ESPECIALIDADES": "de outras especialidades", "HOSPITAL DIA": "de hospital-dia"}
CATEG_ORDEM = list(CATEG)
CATEG_COD = {"80": "COMPLEMENTAR", "74": "COMPLEMENTAR", "77": "COMPLEMENTAR", "88": "ESPEC - CIRURGICO", "89": "ESPEC - CIRURGICO"}
# habilitações cuja data entra no texto da trajetória (as demais aparecem na lista)
FAM_TXT = [("hgpar", "referência à gestação de alto risco (HGPAR)"), ("utin", "UTI neonatal"), ("ucinco", "cuidados intermediários neonatais convencionais (UCINCo)"),
           ("ucinca", "cuidados intermediários neonatais canguru (UCINCa)"), ("hac", "Hospital Amigo da Criança"), ("casa", "Casa da Gestante, Bebê e Puérpera"),
           ("cpn", "Centro de Parto Normal")]
COD_FAM = {f["id"]: set(f["codigos"]) for f in FAM}
COD_MI = set().union(*COD_FAM.values())

def par(v, rot_s, rot_p):
    """'25 leitos obstétricos (20 SUS)'"""
    return f"{pl(v[0], rot_s, rot_p)} ({n(v[1])} SUS)"

def texto_unidade(c, u):
    # ---------- 1. o que é e a estrutura atual
    tipo = TIPO_TXT.get(u["tipoEstab"], u["tipoEstab"].capitalize() or "Estabelecimento")
    nat = NAT_TXT.get(u["natjur"], (u["natureza"] or "entidade sem fins lucrativos").lower())
    p1 = f"{tipo} de {nat}, entidade sem fins lucrativos, com gestão {u['gestaoCnes'].lower()} no CNES. "
    p1 += f"Em {COMP_TXT} tinha {pl(u['leitosTot'][0], 'leito', 'leitos')}, {'dos quais ' + n(u['leitosTot'][1]) + ' SUS' if u['leitosTot'][1] != u['leitosTot'][0] else 'todos SUS'}. "
    mi = []
    if u["leitosObst"][0]: mi.append(par(u["leitosObst"], "leito obstétrico", "leitos obstétricos"))
    if u["utiNeo"][0]: mi.append(par(u["utiNeo"], "de UTI neonatal", "de UTI neonatal"))
    if u["uciNeo"][0]: mi.append(par(u["uciNeo"], "de cuidados intermediários neonatais", "de cuidados intermediários neonatais"))
    if mi: p1 += "Na atenção obstétrica e neonatal, tinha " + lista_txt(mi) + ". "
    else: p1 += "Não tinha leitos obstétricos nem neonatais no CNES. "
    faltam = [r for v, r in ((u["leitosObst"][0], "leitos obstétricos"), (u["utiNeo"][0], "UTI neonatal"), (u["uciNeo"][0], "leitos de cuidados intermediários neonatais")) if not v]
    if mi and faltam: p1 += "Não tinha " + (lista_txt(faltam) if len(faltam) < 2 else faltam[0] + " nem " + faltam[1]) + ". "
    outros = []
    if u["utiAdulto"][0]: outros.append(par(u["utiAdulto"], "leito de UTI adulto", "leitos de UTI adulto"))
    if u["utiPed"][0]: outros.append(par(u["utiPed"], "de UTI pediátrica", "de UTI pediátrica"))
    if outros: p1 += "Tinha ainda " + lista_txt(outros) + "."

    # ---------- 2. trajetória nos registros
    s = u["nvSerie"]; vals = [(a, s.get(a, 0)) for a in ANOS]; com = [(a, v) for a, v in vals if v]
    if not com:
        p2 = "Não tem nascidos vivos registrados no SINASC de 2016 a 2025 com este código CNES. "
    elif len(com) == 10:
        a0, v0 = vals[0]; a1, v1 = vals[-1]
        p2 = f"Teve nascidos vivos registrados no SINASC em todos os anos de 2016 a 2025: {n(v0)} em 2016 e {n(v1)} em 2025"
        if v0 >= 20 and v1 != v0: p2 += f" ({'aumento' if v1 > v0 else 'queda'} de {abs(100 * (v1 - v0) / v0):.0f}%)"
        am, vm = max(vals, key=lambda x: x[1])
        if am not in ("2016", "2025"): p2 += f"; o maior número foi {n(vm)}, em {am}"
        p2 += ". "
    else:
        (a0, v0), (a1, v1) = com[0], com[-1]
        p2 = f"Tem nascidos vivos registrados no SINASC em {len(com)} dos dez anos de 2016 a 2025"
        p2 += f": {pl(v0, 'nascido', 'nascidos')} em {a0}. " if len(com) == 1 else f"; o primeiro registro é de {a0} ({n(v0)}) e o mais recente, de {a1} ({n(v1)}). "
    if s.get("2026S1"): p2 += f"De janeiro a junho de 2026 foram {n(s['2026S1'])}. "
    pc = u["partosComp"]
    p2 += (f"No SIH/SUS, teve {pl(pc['2023'], 'parto pago', 'partos pagos')} pelo SUS nas competências de 2023, {n(pc['2024'])} nas de 2024 e {n(pc['2025'])} nas de 2025. ")
    ob = [(a, u["obstSusSerie"][a]) for a in ANOS if a in u["obstSusSerie"]]
    if ob:
        (a0, v0), (a1, v1) = ob[0], ob[-1]
        if a0 == a1: p2 += (f"Tinha {pl(v0, 'leito obstétrico SUS', 'leitos obstétricos SUS')} em {a0}, único ano da série em que aparece nos arquivos de leitos." if v0 else
                            f"Não tinha leito obstétrico SUS em {a0}, único ano da série em que aparece nos arquivos de leitos.") + " "
        elif len({v for _, v in ob}) == 1: p2 += f"Manteve {pl(v0, 'leito obstétrico SUS', 'leitos obstétricos SUS')} de {a0} a {a1}. " if v0 else f"Não teve leito obstétrico SUS no CNES de {a0} a {a1}. "
        elif v0 == v1: p2 += f"Os leitos obstétricos SUS eram {n(v0)} em {a0}, variaram no período e voltaram a {n(v1)} em {a1}. "
        else: p2 += f"Os leitos obstétricos SUS eram {n(v0)} em {a0} e {n(v1)} em {a1}. "
    desde = []
    for fid, rot in FAM_TXT:
        ini = [h[1] for h in u["habilitacoes"] if h[0] in COD_FAM[fid]]
        if ini: desde.append(f"{rot}, desde {mes_extenso(min(ini))}")
    if desde: p2 += "Habilitações de interesse materno e infantil: " + "; ".join(desde) + "."
    else: p2 += "Não tem habilitação de alto risco, UTI neonatal, cuidados intermediários neonatais, Hospital Amigo da Criança, Casa da Gestante ou Centro de Parto Normal."

    # ---------- 3. Portaria
    g = [x.lower() for x in u["gestaoProducao"]]
    p3 = (f"O Anexo da Portaria considera {pl(u['partosPortaria'], 'parto', 'partos')} no SUS em 2025 e destina {rs(u['valor'])} ao estabelecimento, com repasse "
          + (f"pela gestão {g[0]}." if len(g) == 1 else f"pelas gestões {g[0]} e {g[1]}."))

    # ---------- blocos de dados
    cat = {}
    for k, v in u["leitos"].items():
        ch = CAT.get(k, ["", ""])[1] or CATEG_COD.get(k, "OUTRAS ESPECIALIDADES")
        x = cat.setdefault(ch, [0, 0]); x[0] += v[0]; x[1] += v[1]
    leitos = "; ".join(f"{CATEG[k]} {n(cat[k][1])} / {n(cat[k][0])}" for k in CATEG_ORDEM if k in cat)
    hs = sorted({h[0]: h for h in sorted(u["habilitacoes"], key=lambda h: h[1])}.values(), key=lambda h: (h[0] not in COD_MI, h[0]))
    habs = "; ".join(f"{e(DS_HAB.get(h[0], '') or 'código ' + h[0])} ({mes_ano(h[1])})" for h in hs)
    cep = u["cep"]; cep = f"{cep[:5]}-{cep[5:]}" if len(cep) == 8 else ""
    incl = u.get("inclusaoCnes", ""); incl = f"{incl[4:6]}/{incl[:4]}" if len(incl) == 8 else ""
    ident = " · ".join(x for x in (f"CNES {c}", f"{e(u['municipio'])} ({u['uf']})", "Região de saúde: " + e(u["regiaoSaude"].rsplit(" - ", 1)[0]) if u["regiaoSaude"] else "",
                                   "Macrorregião de saúde: " + e(u["macro"]) if u["macro"] else "", "CEP " + cep if cep else "") if x)
    ident2 = " · ".join(x for x in ("Razão social: " + e(u["razao"]) if u["razao"] else "", "No CNES desde " + incl if incl else "") if x)
    return (f'<article class="un"><h3>{e(u["nome"])}</h3><p class="ident">{ident}</p><p class="ident">{ident2}</p>'
            f'<p><b>Perfil.</b> {p1.strip()}</p><p><b>Trajetória.</b> {p2.strip()}</p><p><b>Portaria.</b> {p3}</p>'
            f'<p class="dados"><b>Leitos por tipo (SUS / existentes):</b> {leitos or "sem leitos no CNES"}.</p>'
            + (f'<p class="dados"><b>Habilitações vigentes no CNES ({len(hs)}), com a competência inicial:</b> {habs}.</p>' if hs else
               '<p class="dados"><b>Habilitações vigentes no CNES:</b> nenhuma.</p>') + "</article>")

lista = sorted(U.items(), key=lambda kv: (comum.REGIOES.index(REG_UF[kv[1]["uf"]]), sem_acento(NOME_UF[kv[1]["uf"]]), sem_acento(kv[1]["municipio"]), kv[1]["nome"]))
ufs = []
for reg in comum.REGIOES:
    for uf in sorted({u["uf"] for u in U.values() if REG_UF[u["uf"]] == reg}, key=lambda x: sem_acento(NOME_UF[x])):
        us = [(c, u) for c, u in lista if u["uf"] == uf]
        ufs.append({"uf": uf, "reg": reg, "us": us, "n": len(us), "partos": sum(u["partosPortaria"] for _, u in us), "valor": sum(u["valor"] for _, u in us),
                    "nv": sum(u["nv2025"] for _, u in us)})
G = {"n": len(U), "partos": sum(u["partosPortaria"] for u in U.values()), "valor": sum(u["valor"] for u in U.values()), "nv": sum(u["nv2025"] for u in U.values())}
marca = lambda x: f"{NOME_UF[x['uf']]}: {pl(x['n'], 'estabelecimento', 'estabelecimentos')}"

def monta(paginas):
    """paginas: {uf: nº da página} para o sumário (vazio na primeira passada)."""
    sumario = "".join(
        (f'<tr class="reg"><td colspan="5">Região {e(x["reg"])}</td></tr>' if i == 0 or ufs[i - 1]["reg"] != x["reg"] else "") +
        f'<tr><td>{e(NOME_UF[x["uf"]])}</td><td>{n(x["n"])}</td><td>{n(x["partos"])}</td><td>{n(x["nv"])}</td><td>{paginas.get(x["uf"], "000")}</td></tr>'
        for i, x in enumerate(ufs))
    corpo = "".join(
        f'<section class="uf"><p class="eyebrow">Região {e(x["reg"])}</p><h2>{e(NOME_UF[x["uf"]])}</h2>'
        f'<p class="sub">{e(marca(x))}, {n(x["partos"])} partos no SUS em 2025, {rs(x["valor"])} e {n(x["nv"])} nascidos vivos em 2025.</p>'
        + "".join(texto_unidade(c, u) for c, u in x["us"]) + "</section>" for x in ufs)
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"/>
<title>Maternidades de entidades privadas sem fins lucrativos com partos no SUS: descrição das unidades</title>
<style>
:root{{--verde-lima:#7CB342; --verde-fiocruz:#279261; --verde-esmeralda:#1B5F51; --indigo:#0A213D; --mint:#EDF6EF; --mint-card:#F6FBF7;
  --texto:#1D3229; --texto-suave:#4E6A5C; --borda:#D8E8DC}}
@page{{size:A4 portrait; margin:15mm 16mm 15mm 16mm;
  @top-left{{content:"Maternidades de entidades privadas sem fins lucrativos com partos no SUS"; font:7.5pt "Segoe UI",Arial,sans-serif; color:#4E6A5C}}
  @top-right{{content:"Portaria GM/MS nº 12.515/2026"; font:7.5pt "Segoe UI",Arial,sans-serif; color:#4E6A5C}}
  @bottom-center{{content:counter(page); font:8pt "Segoe UI",Arial,sans-serif; color:#4E6A5C}}}}
@page :first{{margin:0; @top-left{{content:none}} @top-right{{content:none}} @bottom-center{{content:none}}}}
*{{box-sizing:border-box; -webkit-print-color-adjust:exact; print-color-adjust:exact}}
body{{margin:0; color:var(--texto); font-family:"Segoe UI",Roboto,Arial,sans-serif; font-size:9.2pt; line-height:1.43}}
h1,h2,h3{{margin:0; line-height:1.16; letter-spacing:-.015em}}
p{{margin:0 0 2mm}}
.eyebrow{{font-size:7.2pt; font-weight:800; letter-spacing:.13em; text-transform:uppercase; color:var(--verde-fiocruz); margin:0}}
.capa{{height:297mm; display:flex; flex-direction:column; break-after:page}}
.hero{{flex:1; color:#F2F8F4; padding:30mm 20mm 20mm; display:flex; flex-direction:column; justify-content:center;
  background:linear-gradient(160deg, rgba(7,24,48,.97) 0%, rgba(10,33,61,.90) 48%, rgba(21,74,75,.38) 100%), url('data:image/jpeg;base64,{b64("foto_hero.jpg")}') 72% 50% / cover}}
.hero .coord{{font-size:9.5pt; font-weight:600; letter-spacing:.4px; text-transform:uppercase; line-height:1.5; max-width:115mm; color:rgba(255,255,255,.92)}}
.hero img{{width:100mm; height:auto; margin:8mm 0 26mm}}
.hero .eyebrow{{color:var(--verde-lima); font-size:8.5pt}}
.hero h1{{font-size:29pt; font-weight:800; margin-top:4mm}}
.hero p.sub{{margin-top:6mm; max-width:150mm; color:#C9DCD0; font-size:12pt}}
.capa .pe{{padding:9mm 20mm 12mm; font-size:8.6pt; color:var(--texto-suave)}}
.capa .pe b{{color:var(--indigo)}}
section{{break-before:page}}
section h2{{font-size:19pt; font-weight:800; color:var(--indigo); display:flex; align-items:center; gap:4mm; margin-top:.6mm}}
section h2::after{{content:""; flex:1; height:.9mm; border-radius:1mm; background:linear-gradient(90deg, var(--verde-fiocruz), rgba(39,146,97,.08))}}
section .sub{{font-size:9.2pt; color:var(--texto-suave); margin:1.2mm 0 5mm}}
h4{{font-size:10.5pt; color:var(--indigo); margin:5mm 0 1.5mm}}
article.un{{margin:0 0 6mm; padding-left:4mm; border-left:1mm solid var(--verde-fiocruz)}}
article.un h3{{font-size:11pt; font-weight:800; color:var(--indigo); break-after:avoid}}
article.un .ident{{font-size:7.7pt; color:var(--texto-suave); margin:0 0 .4mm; break-after:avoid; text-align:left}}
article.un p{{orphans:3; widows:3}}
article.un p b{{color:var(--indigo)}}
article.un .ident + p:not(.ident){{margin-top:1.6mm}}
article.un p{{text-align:justify; hyphens:auto; margin-bottom:1.5mm}}
article.un .dados{{font-size:7.3pt; line-height:1.34; color:#33473E; text-align:left; margin-bottom:1.2mm}}
article.un .dados b{{color:var(--indigo)}}
table{{border-collapse:collapse; width:100%; font-size:9pt}}
th{{background:var(--verde-fiocruz); color:#FFF; font-size:7.2pt; font-weight:800; text-transform:uppercase; letter-spacing:.04em; padding:1.6mm 2mm; text-align:right}}
th:first-child{{text-align:left; border-radius:2mm 0 0 0}} th:last-child{{border-radius:0 2mm 0 0}}
td{{padding:1.15mm 2mm; border-bottom:.2mm solid var(--borda); text-align:right; font-variant-numeric:tabular-nums}}
td:first-child{{text-align:left; padding-left:5mm}}
tr.reg td{{background:var(--mint); font-weight:800; color:var(--indigo); padding-left:2mm; text-align:left}}
tr.tot td{{background:#DDEEE2; font-weight:800; color:var(--indigo); padding-left:2mm}}
.texto p{{text-align:justify; margin-bottom:2.6mm}}
.texto b{{color:var(--indigo)}}
</style></head><body>

<div class="capa">
  <div class="hero">
    <div class="coord">Coordenação de Ações Nacionais e de Cooperação em Saúde da Mulher, da Criança e do Adolescente</div>
    <img src="data:image/png;base64,{b64("logos_institucionais.png")}" alt="IFF · Fiocruz · SUS · Ministério da Saúde"/>
    <p class="eyebrow">Portaria GM/MS nº 12.515, de 19 de novembro de 2026</p>
    <h1>Maternidades de Entidades Privadas sem Fins Lucrativos com Partos no SUS</h1>
    <p class="sub">Descrição das {n(G["n"])} unidades do Anexo da Portaria: o que são, onde ficam, trajetória nos registros oficiais, leitos e habilitações.</p>
  </div>
  <div class="pe"><b>{n(G["n"])}</b> estabelecimentos · <b>{n(G["partos"])}</b> partos no SUS em 2025 · <b>{rs(G["valor"])}</b> · <b>{n(G["nv"])}</b> nascidos vivos em 2025<br>
  Fontes: Anexo da Portaria (Diário Oficial da União de 23/11/2026), CNES de {COMP_TXT}, SINASC de 2016 a 2026 e SIH/SUS de 2023 a 2025. Elaborado em {date.today().strftime('%d/%m/%Y')}.</div>
</div>

<section style="break-before:auto" class="texto">
  <p class="eyebrow">Apresentação</p><h2>Como ler este documento</h2>
  <p style="margin-top:4mm">A Portaria GM/MS nº 12.515/2026 distribui {rs(G["valor"])} a {n(G["n"])} maternidades de entidades privadas sem fins lucrativos que realizaram partos no SUS em 2025. Este documento descreve cada uma delas, por região e estado, em ordem alfabética de município.</p>
  <p><b>O que cada descrição traz.</b> O primeiro parágrafo (Perfil) diz o que é a unidade e qual a estrutura registrada no CNES em {COMP_TXT}. O segundo, a trajetória nos registros oficiais: nascidos vivos de 2016 a 2026 (SINASC), partos pagos pelo SUS de 2023 a 2025 (SIH/SUS), leitos obstétricos SUS de 2016 a 2025 e as habilitações de interesse materno e infantil, com a data da competência inicial do registro vigente. O terceiro (Portaria) informa os partos e o valor do Anexo. Ao final vêm os leitos por tipo e todas as habilitações vigentes.</p>
  <p><b>Limite.</b> A trajetória é a que os sistemas de informação registram. A história institucional de cada entidade, como a data de fundação, não consta dessas bases e não foi incluída.</p>
  <p><b>Nomes.</b> O nome do estabelecimento, a razão social e as habilitações aparecem como estão no cadastro do CNES. O município tem o nome do IBGE; a região e a macrorregião de saúde são as da base territorial do DATASUS de junho de 2026.</p>
  <p><b>Nascidos vivos.</b> São todos os nascimentos ocorridos no estabelecimento, pagos ou não pelo SUS; 2025 e 2026 são dados preliminares e 2026 vai de janeiro a junho.</p>
  <p><b>Partos pagos pelo SUS.</b> AIH com procedimento principal de parto, contadas pela competência de processamento. Para 2025, é a quantidade do Anexo: a leitura dos arquivos do SIH/SUS reproduz a quantidade dos {n(G["n"])} estabelecimentos.</p>
  <p><b>Leitos.</b> Leitos existentes e SUS no CNES. UTI neonatal reúne os tipos I, II e III; cuidados intermediários neonatais reúnem a unidade intermediária neonatal, a UCINCo e a UCINCa. Na série de 2016 a 2025, vale o maior número de leitos obstétricos SUS de cada ano.</p>
  <p><b>Gestão dupla no Anexo.</b> Dois estabelecimentos aparecem em duas linhas do Anexo, uma por gestor da produção; aqui cada um tem uma descrição, com os partos e os valores somados.</p>
  <h4>Estabelecimentos por estado</h4>
  <table><thead><tr><th>Estado</th><th>Estabelecimentos</th><th>Partos no SUS em 2025</th><th>Nascidos vivos em 2025</th><th>Página</th></tr></thead>
  <tbody>{sumario}<tr class="tot"><td>Brasil</td><td>{n(G["n"])}</td><td>{n(G["partos"])}</td><td>{n(G["nv"])}</td><td></td></tr></tbody></table>
</section>

{corpo}
</body></html>"""

os.makedirs(comum.SAIDA, exist_ok=True)
BASE_NOME = os.path.join(comum.SAIDA, "Maternidades_Portaria_12515_descricao_das_unidades")
def imprime(paginas):
    open(BASE_NOME + ".html", "w", encoding="utf-8", newline="\n").write(monta(paginas))
    r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--disable-pdf-tagging", "--print-to-pdf=" + BASE_NOME + ".pdf",
                        "file:///" + (BASE_NOME + ".html").replace("\\", "/")], capture_output=True, text=True, timeout=1200)
    assert r.returncode == 0 and os.path.exists(BASE_NOME + ".pdf"), r.stderr[-400:]
import pymupdf
def paginas_das_ufs():
    d = pymupdf.open(BASE_NOME + ".pdf"); achadas = {}
    textos = [re.sub(r"\s+", " ", pg.get_text()) for pg in d]
    for x in ufs:
        ps = [i + 1 for i, t in enumerate(textos) if marca(x) + "," in t]
        assert len(ps) == 1, (x["uf"], ps)
        achadas[x["uf"]] = ps[0]
    return achadas, len(d)

imprime({})
pag, total = paginas_das_ufs()
imprime(pag)                                               # segunda passada: sumário com a página de cada estado
pag2, total2 = paginas_das_ufs()
assert pag2 == pag and total2 == total, "a segunda passada mudou a paginação"
d = pymupdf.open(BASE_NOME + ".pdf")
d.set_toc([[1, "Como ler este documento", 2]] + [[1, NOME_UF[x["uf"]], pag[x["uf"]]] for x in ufs])
d.save(BASE_NOME + "_c.pdf", garbage=4, deflate=True, clean=True); d.close()
os.replace(BASE_NOME + "_c.pdf", BASE_NOME + ".pdf")
print("gravado", BASE_NOME + ".pdf", os.path.getsize(BASE_NOME + ".pdf") // 1024, "KB |", total, "páginas | unidades:", len(lista))
